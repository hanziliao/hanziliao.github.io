"""Build the province x exam-cohort competition panel and its instruments.

Inputs (CSV, schemas in data/README.md), all under --data-dir/raw/:
  provincial_exam.csv           province, exam_year, takers, bachelor_admits, elite_admits
  births.csv                    province, birth_year, births
  university_province_plans.csv university, province, year, seats

Output: --data-dir/derived/competition_panel.csv with columns
  province, exam_year, C_B, C_E, log_births_lag18, log_pred_seats,
  admit_rate_B, admit_rate_E

Definitions (paper Section 5.2):
  C_B = -log(bachelor_admits / takers),  C_E = -log(elite_admits / takers)
  log_births_lag18 = log births in the province 18 years before exam_year
  log_pred_seats   = log sum_u s_{u,p,t0} * S_{u,t}^(-p), where s_{u,p,t0} is
                     university u's base-year share of seats going to p and
                     S_{u,t}^(-p) is u's seats in year t to provinces other than p.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def competition_measures(exam: pd.DataFrame) -> pd.DataFrame:
    out = exam[["province", "exam_year"]].copy()
    out["admit_rate_B"] = exam["bachelor_admits"] / exam["takers"]
    out["admit_rate_E"] = exam["elite_admits"] / exam["takers"]
    bad = (out[["admit_rate_B", "admit_rate_E"]] <= 0) | (
        out[["admit_rate_B", "admit_rate_E"]] > 1
    )
    if bad.any().any():
        raise ValueError(
            "admission rates outside (0, 1]; check takers/admits:\n"
            + out[bad.any(axis=1)].head().to_string()
        )
    out["C_B"] = -np.log(out["admit_rate_B"])
    out["C_E"] = -np.log(out["admit_rate_E"])
    return out


def cohort_size_instrument(births: pd.DataFrame) -> pd.DataFrame:
    z = births.assign(exam_year=births["birth_year"] + 18)
    z["log_births_lag18"] = np.log(z["births"])
    return z[["province", "exam_year", "log_births_lag18"]]


def shift_share_instrument(plans: pd.DataFrame, base_year: int) -> pd.DataFrame:
    """Leave-one-out shift-share predicted seats for each province-year."""
    base = plans[plans["year"] == base_year]
    if base.empty:
        raise ValueError(f"no admission plans for base year {base_year}")
    tot_base = base.groupby("university")["seats"].transform("sum")
    shares = base.assign(share=base["seats"] / tot_base)[
        ["university", "province", "share"]
    ]

    tot_t = plans.groupby(["university", "year"], as_index=False)["seats"].sum()
    tot_t = tot_t.rename(columns={"seats": "seats_total"})
    # S_{u,t}^(-p) = total seats of u in t minus seats of u to p in t.
    own = plans.rename(columns={"seats": "seats_own"})
    grid = shares.merge(tot_t, on="university").merge(
        own, on=["university", "province", "year"], how="left"
    )
    grid["seats_own"] = grid["seats_own"].fillna(0.0)
    grid["loo"] = grid["seats_total"] - grid["seats_own"]
    grid["contrib"] = grid["share"] * grid["loo"]
    pred = grid.groupby(["province", "year"], as_index=False)["contrib"].sum()
    pred = pred.rename(columns={"year": "exam_year"})
    pred["log_pred_seats"] = np.log(pred["contrib"])
    return pred[["province", "exam_year", "log_pred_seats"]]


def build(data_dir: Path, base_year: int) -> pd.DataFrame:
    raw = data_dir / "raw"
    exam = pd.read_csv(raw / "provincial_exam.csv")
    births = pd.read_csv(raw / "births.csv")
    plans = pd.read_csv(raw / "university_province_plans.csv")

    panel = (
        competition_measures(exam)
        .merge(cohort_size_instrument(births), on=["province", "exam_year"], how="left")
        .merge(
            shift_share_instrument(plans, base_year),
            on=["province", "exam_year"],
            how="left",
        )
    )
    missing = panel[["log_births_lag18", "log_pred_seats"]].isna().mean()
    if (missing > 0).any():
        print("warning: share of province-years missing an instrument:\n", missing)
    return panel.sort_values(["province", "exam_year"]).reset_index(drop=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", type=Path, default=Path("data"))
    ap.add_argument("--base-year", type=int, default=1998)
    args = ap.parse_args()

    panel = build(args.data_dir, args.base_year)
    out = args.data_dir / "derived"
    out.mkdir(parents=True, exist_ok=True)
    panel.to_csv(out / "competition_panel.csv", index=False)
    print(
        f"wrote {len(panel)} province-years, "
        f"{panel['province'].nunique()} provinces, "
        f"{panel['exam_year'].min()}-{panel['exam_year'].max()}"
    )


if __name__ == "__main__":
    main()
