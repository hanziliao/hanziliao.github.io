"""Generate SYNTHETIC raw files with a known treatment effect, for testing code.

Nothing produced here is data about China. The files share the schemas in
data/README.md, so the full pipeline can be run end to end and checked against
a known truth before real data arrive:

    python3 code/make_synthetic.py --out data/synthetic
    python3 code/build_competition.py --data-dir data/synthetic
    python3 code/estimate_itt.py --data-dir data/synthetic --out data/synthetic/results

Design of the fake world
  * Cohort-size shocks (births) are i.i.d., hence valid instruments.
  * University capacity follows lumpy random-walk expansions, so the
    shift-share instrument has variation beyond province trends.
  * A province-year "quota politics" shock nu raises seats (lowers competition)
    and also raises effort directly, so OLS is biased and IV is not.
  * The effect of competition on effort is beta_i = -0.4 + 0.8 * Phi(s_i),
    where s_i is the predictable part of ability: negative for likely
    underdogs, positive for likely favorites (paper, Proposition 1). It is zero
    for people who never reach senior high. Exploration responds with the
    opposite sign (Corollary 1).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

YEARS = np.arange(1990, 2016)
N_PROV, N_UNI, N_CITY, N_PER_CELL = 31, 80, 62, 120


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("data/synthetic"))
    ap.add_argument("--seed", type=int, default=20261105)
    ap.add_argument(
        "--direct-cohort-effect",
        type=float,
        default=0.0,
        help="effect of log cohort size on everyone's effort, i.e. a violation "
        "of the cohort-size exclusion restriction (default 0: valid instrument)",
    )
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    raw = args.out / "raw"
    raw.mkdir(parents=True, exist_ok=True)

    provs = [f"P{k:02d}" for k in range(1, N_PROV + 1)]
    w = rng.lognormal(0, 0.6, N_PROV)
    w /= w.sum()

    # Births and exam takers.
    births = []
    for i, p in enumerate(provs):
        for b in YEARS - 18:
            births.append((p, b, 3.1e7 * w[i] * np.exp(-0.01 * (b - 1972) + rng.normal(0, 0.12))))
    births = pd.DataFrame(births, columns=["province", "birth_year", "births"])
    births.to_csv(raw / "births.csv", index=False)
    bmap = births.set_index(["province", "birth_year"])["births"]

    # Universities, home bias, growth, 1999 expansion.
    home_p = rng.choice(N_PROV, N_UNI, p=w**1.5 / (w**1.5).sum())
    home_p[:12] = rng.choice(3, 12)  # three "municipalities" host many universities
    cap0 = rng.lognormal(8, 0.5, N_UNI)
    g = rng.normal(0.04, 0.03, N_UNI)
    alloc = 0.6 * np.tile(w, (N_UNI, 1))
    alloc[np.arange(N_UNI), home_p] += 0.4
    nu = rng.normal(0, 1, (N_PROV, len(YEARS)))  # endogenous province-year shock

    # Lumpy, university-specific expansions (random-walk growth shocks) give
    # the shift-share instrument variation beyond smooth trends.
    xi = np.cumsum(rng.normal(0, 0.08, (N_UNI, len(YEARS))), axis=1)
    plans = []
    for u in range(N_UNI):
        for ti, t in enumerate(YEARS):
            cap = cap0[u] * np.exp(g[u] * (t - 1990) + xi[u, ti]) * (1.45 if t >= 1999 else 1.0)
            for i, p in enumerate(provs):
                plans.append((f"U{u:03d}", p, t, cap * alloc[u, i] * np.exp(0.08 * nu[i, ti])))
    plans = pd.DataFrame(plans, columns=["university", "province", "year", "seats"])
    elite = set(pd.Series(cap0, index=[f"U{u:03d}" for u in range(N_UNI)]).nlargest(20).index)

    exam = []
    for i, p in enumerate(provs):
        for ti, t in enumerate(YEARS):
            takers = bmap[(p, t - 18)] * min(0.15 + 0.02 * (t - 1990), 0.7) * np.exp(rng.normal(0, 0.02))
            sub = plans[(plans.province == p) & (plans.year == t)]
            exam.append((p, t, takers, sub.seats.sum(), sub[sub.university.isin(elite)].seats.sum()))
    exam = pd.DataFrame(exam, columns=["province", "exam_year", "takers", "bachelor_admits", "elite_admits"])
    rate = exam.bachelor_admits / exam.takers
    scale = min(0.30 / rate.median(), 0.85 / rate.max())
    exam[["bachelor_admits", "elite_admits"]] *= scale
    plans["seats"] *= scale
    exam.to_csv(raw / "provincial_exam.csv", index=False)
    plans.to_csv(raw / "university_province_plans.csv", index=False)

    # Individuals.
    C = -np.log(exam.bachelor_admits / exam.takers).to_numpy().reshape(N_PROV, len(YEARS))
    prov_fe = rng.normal(0, 0.5, N_PROV)
    prov_fe2 = rng.normal(0, 0.5, N_PROV)
    n = N_PROV * len(YEARS) * N_PER_CELL
    pi = np.repeat(np.arange(N_PROV), len(YEARS) * N_PER_CELL)
    ti = np.tile(np.repeat(np.arange(len(YEARS)), N_PER_CELL), N_PROV)
    parent_edu = rng.choice(5, n, p=[0.3, 0.3, 0.2, 0.12, 0.08])
    urban = rng.binomial(1, 0.3, n)
    birth_order = rng.choice([1, 2, 3], n, p=[0.5, 0.35, 0.15])
    female = rng.binomial(1, 0.5, n)
    s = 0.45 * parent_edu + 0.6 * urban - 0.15 * (birth_order - 1)
    a = s + rng.normal(0, 1, n)
    senior_high = (a + rng.normal(0, 1, n) > -0.3).astype(int)
    Cit = C[pi, ti]
    cell = pi * len(YEARS) + ti
    lat = a + rng.normal(0, 0.5, n)
    admit_rate = np.exp(-Cit)
    rank_in_cell = pd.Series(lat).groupby(cell).rank(pct=True).to_numpy()
    college = (senior_high == 1) & (rank_in_cell > 1 - admit_rate)

    beta = (-0.4 + 0.8 * norm.cdf((s - s.mean()) / s.std())) * senior_high
    nu_it = nu[pi, ti]
    trend = 0.02 * (YEARS[ti] - 1990)
    logB = np.log(births["births"].to_numpy()).reshape(N_PROV, len(YEARS))
    direct = args.direct_cohort_effect * (logB[pi, ti] - logB.mean())
    effort = beta * Cit + prov_fe[pi] + trend + 0.5 * nu_it + direct + 0.3 * a + rng.normal(0, 1, n)
    explore = -beta * Cit + prov_fe2[pi] - 0.5 * nu_it + rng.normal(0, 1, n)

    own_city = 2 * pi + rng.binomial(1, 0.5, n)
    city = np.where(rng.random(n) < 0.6, own_city, rng.integers(0, N_CITY, n))
    ind = pd.DataFrame(
        dict(
            pid=np.arange(n),
            survey="SYNTHETIC",
            survey_year=rng.choice([2014, 2016, 2018, 2020, 2022], n),
            birth_year=YEARS[ti] - 18,
            origin_province=np.array(provs)[pi],
            current_city=[f"C{c:02d}" for c in city],
            parent_edu=parent_edu,
            urban_child=urban,
            birth_order=birth_order,
            female=female,
            senior_high=senior_high,
            college=college.astype(int),
            edu_level=senior_high + college.astype(int),
            hours=44 + 3 * effort + rng.normal(0, 2, n),
            conscientiousness=effort + rng.normal(0, 1, n),
            log_earnings=10 + 0.1 * effort + 0.3 * college + rng.normal(0, 0.4, n),
            openness=explore + rng.normal(0, 1, n),
            self_employed=(explore + rng.normal(0, 1, n) > 1.2).astype(int),
            private_sector=(explore + rng.normal(0, 1, n) > 0).astype(int),
            risk_tolerance=explore + rng.normal(0, 1.5, n),
            job_mobility=(explore + rng.normal(0, 1, n) > 0.8).astype(int),
        )
    )
    ind.to_csv(raw / "individuals.csv", index=False)
    # Truth for checking: d hours / d C = 3 * beta_i.
    pd.DataFrame(dict(pid=ind.pid, true_dhours_dC=3 * beta)).to_csv(
        args.out / "truth.csv", index=False
    )
    print(f"wrote synthetic data for {n} individuals to {raw}")


if __name__ == "__main__":
    main()
