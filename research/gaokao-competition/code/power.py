"""Minimum detectable effects (MDE) for the population-ITT design.

Competition varies only at the province x cohort level, so power is governed
by four things:
  * the number of cells G = P x T;
  * the number of respondents per cell, n;
  * the share of outcome variance due to province-cohort shocks (the ICC)
    and their serial correlation;
  * the serial correlation of the identifying variation in competition.

The simulation works directly on cell means. Competition is the
instrument-driven component (a strong first stage is assumed). Its residual
after province FE, cohort FE and province trends is rescaled to unit standard
deviation. So the MDE is expressed in outcome-SD units per 1 SD of
identifying variation in competition. Divide by the residual SD of instrumented
competition, which the first stage will reveal, to get the MDE per unit of
C = -log(admission rate).

Two estimands:
  tercile  - the effect within one tercile (n/3 respondents per cell); the
             province-cohort shock stays in the error.
  contrast - favorites minus underdogs within the cell (paper, equation 8);
             the province-cohort shock differences out.

Inference: province-clustered CR1 standard errors, t(P-1) critical values,
5% two-sided test, 80% power.

    python3 code/power.py --out paper/figures
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t as tdist

T = 26  # exam cohorts 1990-2015


def annihilator(P: int) -> np.ndarray:
    """Residual-maker for province FE, cohort FE and province linear trends."""
    prov = np.repeat(np.arange(P), T)
    coh = np.tile(np.arange(T), P)
    D = [np.eye(P)[prov], np.eye(T)[coh][:, 1:]]
    trend = (coh - coh.mean())[:, None] * np.eye(P)[prov]
    D.append(trend[:, 1:])
    D = np.hstack(D)
    return np.eye(P * T) - D @ np.linalg.pinv(D), D.shape[1]


def ar1(P: int, R: int, rho: float, rng) -> np.ndarray:
    """Stationary AR(1) series of unit variance, shape (P*T, R)."""
    x = np.empty((P, T, R))
    x[:, 0] = rng.normal(size=(P, R))
    for t in range(1, T):
        x[:, t] = rho * x[:, t - 1] + np.sqrt(1 - rho**2) * rng.normal(size=(P, R))
    return x.reshape(P * T, R)


def simulate(P, n, icc, rho, estimand, R, rng, M, K):
    C = M @ ar1(P, R, rho, rng)
    C /= C.std(axis=0, ddof=0)
    if estimand == "tercile":
        noise = np.sqrt(icc) * ar1(P, R, rho, rng) + rng.normal(
            0, np.sqrt((1 - icc) / (n / 3)), (P * T, R)
        )
    else:  # contrast: shock cancels, two independent tercile means
        noise = rng.normal(0, np.sqrt(2 * (1 - icc) / (n / 3)), (P * T, R))
    y = M @ noise
    sxx = (C**2).sum(axis=0)
    err = (C * y).sum(axis=0) / sxx
    u = y - err * C
    scores = (C * u).reshape(P, T, R).sum(axis=1)
    N = P * T
    adj = P / (P - 1) * (N - 1) / (N - K)
    se = np.sqrt(adj * (scores**2).sum(axis=0)) / sxx
    return err, se


def mde(err, se, P, power=0.8, alpha=0.05):
    crit = tdist.ppf(1 - alpha / 2, P - 1)
    grid = np.linspace(0, 1.0, 4001)
    pw = np.array([np.mean(np.abs(b + err) / se > crit) for b in grid])
    size = pw[0]
    hit = np.nonzero(pw >= power)[0]
    return (grid[hit[0]] if hit.size else np.nan), size


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("paper/figures"))
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)

    Ps, ns = (25, 31), (10, 20, 40, 80, 160, 400)
    iccs, rhos = (0.005, 0.01, 0.02), (0.0, 0.5, 0.8)
    rows = []
    for P in Ps:
        M, K = annihilator(P)
        for n, icc, rho, est in itertools.product(ns, iccs, rhos, ("tercile", "contrast")):
            err, se = simulate(P, n, icc, rho, est, args.reps, rng, M, K)
            m, size = mde(err, se, P)
            rows.append(dict(P=P, n_per_cell=n, icc=icc, rho=rho, estimand=est, mde=m, size=size))
    res = pd.DataFrame(rows)
    res.to_csv(args.out / "power_mde.csv", index=False)

    plt.rcParams.update({"font.size": 10, "font.family": "serif"})
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.3), sharey=True)
    styles = {0.005: ":", 0.01: "-", 0.02: "--"}
    for ax, est, title in zip(
        axes, ("tercile", "contrast"), ("Effect within a tercile", "Favorites minus underdogs")
    ):
        for icc, ls in styles.items():
            sub = res.query("P == 25 and rho == 0.5 and estimand == @est and icc == @icc")
            ax.plot(sub.n_per_cell, sub.mde, ls, color="black", marker="o", ms=3,
                    label=f"ICC = {icc}")
        ax.set_xscale("log")
        ax.set_xticks(ns)
        ax.set_xticklabels([str(v) for v in ns])
        ax.set_xlabel("Respondents per province-cohort cell")
        ax.set_title(title)
    axes[0].set_ylabel("MDE (outcome SD per SD of $C_\\perp$)")
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(args.out / "fig_power.pdf")
    plt.close(fig)

    base = res.query("P == 25 and rho == 0.5 and icc == 0.01")
    summary = {
        "max_abs_size_distortion": float((res["size"] - 0.05).abs().max()),
        "baseline_P25_rho0.5_icc0.01": {
            est: dict(zip(g.n_per_cell.astype(str), g.mde.round(3)))
            for est, g in base.groupby("estimand")
        },
    }
    (args.out / "power_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(res.pivot_table(index=["estimand", "icc", "rho"], columns=["P", "n_per_cell"], values="mde").round(3).to_string())


if __name__ == "__main__":
    main()
