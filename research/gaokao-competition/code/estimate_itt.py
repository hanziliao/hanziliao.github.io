"""Population ITT estimates of equation (7) in the paper, plus the first stage.

Inputs under --data-dir:
  derived/competition_panel.csv   from build_competition.py
  raw/individuals.csv             harmonized survey extract (schema in data/README.md)

Steps
  1. Assign each person to origin province x exam cohort (birth year + 18).
  2. Predict the probability of college admission from pre-determined
     covariates with leave-one-province-out cross-fitting (no person's own
     province is used to fit her prediction), and split it into terciles.
  3. Build Anderson (2008) inverse-covariance-weighted indices.
  4. First stage at the province-year level.
  5. IV within each tercile: outcome on C, instrumented by (Z1, Z2), with
     province, cohort and current-city x survey-year fixed effects, province
     trends, and standard errors clustered by origin province.
  6. Within-cell contrast of favorites and underdogs (T3 - T1), with
     province x cohort fixed effects (paper, equation 8).
  7. Placebo: reduced form of outcomes on the cohort-size instrument among
     people predicted not to reach senior high.

Usage:
  python3 code/estimate_itt.py --data-dir data --treatment C_B --out results
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import pyfixest as pf

PREDETERMINED = ["parent_edu", "urban_child", "birth_order", "female"]
EFFORT = {"hours": 1, "conscientiousness": 1, "log_earn_net_edu": 1}
EXPLORATION = {
    "openness": 1,
    "self_employed": 1,
    "private_sector": 1,
    "risk_tolerance": 1,
    "job_mobility": 1,
}
INSTRUMENTS = ["log_births_lag18", "log_pred_seats"]


def design_matrix(df: pd.DataFrame) -> np.ndarray:
    X = pd.get_dummies(df[PREDETERMINED].astype("category"), drop_first=True)
    return np.column_stack([np.ones(len(df)), X.to_numpy(dtype=float)])


def crossfit_probability(df: pd.DataFrame, target: str) -> pd.Series:
    """Leave-one-province-out linear-probability predictions of `target`."""
    X = design_matrix(df)
    y = df[target].to_numpy(dtype=float)
    pred = np.full(len(df), np.nan)
    prov = df["origin_province"].to_numpy()
    for p in np.unique(prov):
        train = (prov != p) & ~np.isnan(y)
        beta, *_ = np.linalg.lstsq(X[train], y[train], rcond=None)
        pred[prov == p] = X[prov == p] @ beta
    return pd.Series(pred, index=df.index)


def anderson_index(df: pd.DataFrame, components: dict[str, int]) -> pd.Series:
    """Inverse-covariance-weighted mean of standardized, sign-oriented components."""
    cols = [c for c in components if c in df.columns]
    if not cols:
        return pd.Series(np.nan, index=df.index)
    Z = pd.DataFrame(
        {c: components[c] * (df[c] - df[c].mean()) / df[c].std() for c in cols}
    )
    cov = Z.dropna().cov().to_numpy()
    w = np.linalg.pinv(cov).sum(axis=1)
    W = pd.DataFrame(np.tile(w, (len(Z), 1)), index=Z.index, columns=cols)
    W = W.where(Z.notna())
    return (Z.fillna(0) * W).sum(axis=1) / W.sum(axis=1)


def net_of_education(df: pd.DataFrame) -> pd.Series:
    """Log earnings minus its education x survey-year cell mean."""
    cell = df.groupby(["edu_level", "survey_year"])["log_earnings"].transform("mean")
    return df["log_earnings"] - cell


def province_trends(df: pd.DataFrame) -> list[str]:
    t = df["exam_year"] - df["exam_year"].mean()
    names = []
    for p in sorted(df["origin_province"].unique())[1:]:
        name = f"trend_{p}"
        df[name] = (df["origin_province"] == p) * t
        names.append(name)
    return names


def first_stage(panel: pd.DataFrame, treatment: str) -> pd.DataFrame:
    panel = panel.rename(columns={"province": "origin_province"}).copy()
    trends = province_trends(panel)
    rhs = " + ".join(INSTRUMENTS + trends)
    fit = pf.feols(
        f"{treatment} ~ {rhs} | origin_province + exam_year",
        data=panel,
        vcov={"CRV1": "origin_province"},
    )
    names = list(fit.coef().index)
    idx = [names.index(z) for z in INSTRUMENTS]
    b = fit.coef().to_numpy()[idx]
    V = np.asarray(fit._vcov)[np.ix_(idx, idx)]
    wald_F = float(b @ np.linalg.solve(V, b) / len(b))
    tab = fit.tidy().loc[INSTRUMENTS, ["Estimate", "Std. Error", "Pr(>|t|)"]]
    tab.loc["cluster-robust Wald F", "Estimate"] = wald_F
    tab.loc["N province-years", "Estimate"] = fit._N
    return tab


def iv_by_tercile(df: pd.DataFrame, y: str, treatment: str, trends: list[str]):
    """IV estimated separately within each tercile of predicted admission.

    Equivalent to the pooled model with every fixed effect, trend and
    instrument interacted with tercile indicators (paper, equation 7).
    """
    rows = []
    exog = " + ".join(trends) if trends else "1"
    fml = (
        f"{y} ~ {exog} | origin_province + exam_year + current_city^survey_year"
        f" | {treatment} ~ {' + '.join(INSTRUMENTS)}"
    )
    for k in (1, 2, 3):
        fit = pf.feols(fml, data=df[df["tercile"] == k], vcov={"CRV1": "origin_province"})
        r = fit.tidy().loc[treatment, ["Estimate", "Std. Error", "Pr(>|t|)"]]
        rows.append(r.rename(f"{treatment} x T{k}"))
    return pd.DataFrame(rows).assign(outcome=y)


def contrast_favorites(df: pd.DataFrame, y: str, treatment: str, trends: list[str]):
    """Within-cell contrast of favorites (T3) and underdogs (T1).

    Province x cohort fixed effects absorb every shock common to a cohort,
    such as direct cohort-size effects on schools or labor markets. The
    contrast is identified from within-province changes in competition
    interacted with the favorite indicator. Tercile-specific province and
    cohort effects and tercile-specific province trends are included.
    Reports IV, with instruments x favorite, and OLS. OLS is consistent if
    the endogenous part of competition affects both groups equally.
    """
    sub = df[df["tercile"].isin([1, 3])].copy()
    hi = (sub["tercile"] == 3).astype(float)
    sub["C_x_fav"] = sub[treatment] * hi
    zs = []
    for z in INSTRUMENTS:
        sub[f"{z}_x_fav"] = sub[z] * hi
        zs.append(f"{z}_x_fav")
    trend_fav = []
    for t in trends:
        sub[f"{t}_x_fav"] = sub[t] * hi
        trend_fav.append(f"{t}_x_fav")
    exog = " + ".join(trend_fav) if trend_fav else "1"
    fe = "origin_province^exam_year + tercile^origin_province + tercile^exam_year + current_city^survey_year"
    out = []
    for label, fml in (
        ("IV", f"{y} ~ {exog} | {fe} | C_x_fav ~ {' + '.join(zs)}"),
        ("OLS", f"{y} ~ C_x_fav + {exog} | {fe}"),
    ):
        fit = pf.feols(fml, data=sub, vcov={"CRV1": "origin_province"})
        r = fit.tidy().loc["C_x_fav", ["Estimate", "Std. Error", "Pr(>|t|)"]]
        out.append(r.rename(f"{label}: {treatment} x (T3 - T1)"))
    return pd.DataFrame(out).assign(outcome=y)


def placebo(df: pd.DataFrame, y: str, trends: list[str], low_hs: pd.Series):
    sub = df[low_hs].copy()
    exog = " + ".join(INSTRUMENTS + trends)
    fit = pf.feols(
        f"{y} ~ {exog} | origin_province + exam_year + current_city^survey_year",
        data=sub,
        vcov={"CRV1": "origin_province"},
    )
    return fit.tidy().loc[["log_births_lag18"], ["Estimate", "Std. Error", "Pr(>|t|)"]].assign(
        outcome=y
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, default=Path("data"))
    ap.add_argument("--treatment", default="C_B", choices=["C_B", "C_E"])
    ap.add_argument("--out", type=Path, default=Path("results"))
    ap.add_argument("--no-trends", action="store_true")
    args = ap.parse_args()

    panel = pd.read_csv(args.data_dir / "derived" / "competition_panel.csv")
    ind = pd.read_csv(args.data_dir / "raw" / "individuals.csv")
    ind["exam_year"] = ind["birth_year"] + 18
    df = ind.merge(
        panel.rename(columns={"province": "origin_province"}),
        on=["origin_province", "exam_year"],
        how="inner",
    )
    print(f"{len(df)} individuals matched to {df['origin_province'].nunique()} provinces")

    df["p_hat"] = crossfit_probability(df, "college")
    df["tercile"] = pd.qcut(df["p_hat"].rank(method="first"), 3, labels=[1, 2, 3]).astype(int)

    if "log_earnings" in df and "edu_level" in df:
        df["log_earn_net_edu"] = net_of_education(df)
    df["effort_index"] = anderson_index(df, EFFORT)
    df["exploration_index"] = anderson_index(df, EXPLORATION)

    trends = [] if args.no_trends else province_trends(df)
    args.out.mkdir(parents=True, exist_ok=True)

    fs = first_stage(panel, args.treatment)
    fs.to_csv(args.out / f"first_stage_{args.treatment}.csv")
    print("\nFirst stage\n", fs.round(4).to_string())

    outcomes = ["effort_index", "exploration_index"] + [
        c for c in list(EFFORT) + list(EXPLORATION) if c in df.columns
    ]
    iv = pd.concat([iv_by_tercile(df, y, args.treatment, trends) for y in outcomes])
    iv.to_csv(args.out / f"itt_iv_{args.treatment}.csv")
    print("\nIV by tercile of predicted admission probability\n", iv.round(4).to_string())

    ct = pd.concat([contrast_favorites(df, y, args.treatment, trends) for y in outcomes])
    ct.to_csv(args.out / f"contrast_T3_T1_{args.treatment}.csv")
    print("\nWithin-cell contrast, favorites minus underdogs\n", ct.round(4).to_string())

    if "senior_high" in df.columns:
        df["p_hs"] = crossfit_probability(df, "senior_high")
        low_hs = df["p_hs"] <= df["p_hs"].quantile(0.2)
        pl = pd.concat(
            [placebo(df, y, trends, low_hs) for y in ["effort_index", "exploration_index"]]
        )
        pl.to_csv(args.out / "placebo_low_senior_high.csv")
        print("\nPlacebo (bottom quintile of predicted senior high)\n", pl.round(4).to_string())


if __name__ == "__main__":
    main()
