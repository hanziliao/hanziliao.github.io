"""Smoke test: compare IV and OLS estimates with the known synthetic truth.

Run after make_synthetic.py, build_competition.py and estimate_itt.py on
data/synthetic. Checks the hours effect: the IV estimate in each tercile, and
the within-cell contrast of favorites minus underdogs (IV and OLS).

Exits non-zero if an estimate is more than 2.5 standard errors from the
truth. With --expect-invalid-instrument (data generated with
--direct-cohort-effect), only the contrast is required to pass, since the
tercile-by-tercile IV is then expected to be biased.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import pyfixest as pf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estimate_itt import crossfit_probability, province_trends  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=Path("data/synthetic"))
    ap.add_argument("--expect-invalid-instrument", action="store_true")
    args = ap.parse_args()
    d = args.data_dir

    ind = pd.read_csv(d / "raw" / "individuals.csv").merge(pd.read_csv(d / "truth.csv"), on="pid")
    panel = pd.read_csv(d / "derived" / "competition_panel.csv")
    ind["exam_year"] = ind["birth_year"] + 18
    df = ind.merge(panel.rename(columns={"province": "origin_province"}), on=["origin_province", "exam_year"])
    df["p_hat"] = crossfit_probability(df, "college")
    df["tercile"] = pd.qcut(df["p_hat"].rank(method="first"), 3, labels=[1, 2, 3]).astype(int)
    trends = " + ".join(province_trends(df))

    iv = pd.read_csv(d / "results" / "itt_iv_C_B.csv", index_col=0)
    iv = iv[iv["outcome"] == "hours"]
    rows, ok = [], True
    for k in (1, 2, 3):
        sub = df[df["tercile"] == k]
        ols = pf.feols(
            f"hours ~ C_B + {trends} | origin_province + exam_year + current_city^survey_year",
            data=sub,
            vcov={"CRV1": "origin_province"},
        ).coef()["C_B"]
        est = iv.loc[f"C_B x T{k}", "Estimate"]
        se = iv.loc[f"C_B x T{k}", "Std. Error"]
        truth = sub["true_dhours_dC"].mean()
        z = (est - truth) / se
        ok &= abs(z) < 2.5
        rows.append(dict(tercile=k, truth=truth, iv=est, iv_se=se, z=z, ols=ols))
    out = pd.DataFrame(rows).set_index("tercile")
    ok &= out["iv"].iloc[0] < out["iv"].iloc[2]
    print("Hours effect by tercile")
    print(out.round(3).to_string())

    ct = pd.read_csv(d / "results" / "contrast_T3_T1_C_B.csv", index_col=0)
    ct = ct[ct["outcome"] == "hours"]
    truth_diff = out.loc[3, "truth"] - out.loc[1, "truth"]
    ok_ct = True
    print(f"\nContrast T3 - T1 (truth {truth_diff:.3f})")
    for label, r in ct.iterrows():
        z = (r["Estimate"] - truth_diff) / r["Std. Error"]
        ok_ct &= abs(z) < 2.5
        print(f"  {label:28s} est {r['Estimate']:7.3f}  se {r['Std. Error']:.3f}  z {z:6.2f}")

    passed = ok_ct if args.expect_invalid_instrument else (ok and ok_ct)
    print("PASS" if passed else "FAIL")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
