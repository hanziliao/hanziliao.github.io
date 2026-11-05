"""Do long state history, traditional values or strong religiosity predict a steeper fall in
fertility between 2004 and 2024?

Reads dataset.csv (one row per country with >= 1 million people; see SOURCES.md) and writes
results.csv (every regression) and ../data.js (the numbers behind the web page).

Outcome:  dln = ln(TFR 2024 / TFR 2004), the proportional change; reported x100 (log points ~ %).
Measures: standardised to mean 0, SD 1 within each estimation sample; signed so that higher =
          more history / more traditional / more religious. b < 0 means a steeper fall.
Controls: ln TFR 2004 (room to fall), ln GDP per capita PPP 2004, average GDP per capita growth
          2004-23; optionally World Bank region fixed effects. OLS with HC1 robust standard errors.

Run:  python3 culture_analysis.py      (needs pandas, numpy, statsmodels)
"""
import json
import os

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = os.path.dirname(os.path.abspath(__file__))
d0 = pd.read_csv(os.path.join(HERE, "dataset.csv"), index_col="iso3")
d0["dln"] = 100 * np.log(d0.tfr2024 / d0.tfr2004)
d0["ln_tfr04"] = np.log(d0.tfr2004)
d0["ln_tfr24"] = np.log(d0.tfr2024)
d0["ln_y04"] = np.log(d0.gdppc_ppp2004)
d0["ln_y23"] = np.log(d0.gdppc_ppp2023)
d0["g"] = d0.gdppc_growth_pct
d0["low"] = (d0.tfr2004 < 2.5).astype(int)

# key: (column, sign, label, short label, units for the raw axis, role)
MEASURES = {
    "history": ("statehist", 1, "State history index, Putterman–Weil v3 (0–1)", "Long state history", "index, 0–1", "main"),
    "tradition": ("trad_secular_2004", -1, "Traditional values, WVS/EVS survey nearest 2004 (sign flipped)", "Traditional values", "score, higher = more traditional", "main"),
    "religion": ("gallup_relig_important_2009", 1, "Religion important in daily life, % (Gallup 2006–09)", "Religiosity", "% saying religion is important", "main"),
    "lto": ("hofstede_lto", 1, "Long-term orientation, Hofstede (0–100)", "Long-term orientation", "Hofstede score, 0–100", "explore"),
    "history_adj": ("statehist_adj", 1, "State history, ancestry-adjusted (Putterman–Weil)", "State history, ancestry-adjusted", "", "alt"),
    "agri": ("agyears_k", 1, "Thousand years since the Neolithic transition", "Years since agriculture", "", "alt"),
    "tradition_latest": ("trad_secular_latest", -1, "Traditional values, latest survey 2017–22 (sign flipped)", "Traditional values, latest", "", "alt"),
    "gender": ("men_job_priority_2004_pct", 1, "Men should have more right to jobs, % agree (nearest 2004)", "Traditional gender roles", "", "alt"),
    "religion_ivs": ("ivs_relig_very_important_earliest_pct", 1, "Religion very important, % (WVS/EVS, earliest)", "Religion very important (WVS/EVS)", "", "alt"),
    "god": ("wvs_god_importance_earliest", 1, "Importance of God, 1–10 (WVS/EVS, earliest)", "Importance of God", "", "alt"),
    "affiliated": ("pew_unaffiliated_2010_pct", -1, "Religiously unaffiliated, % (Pew 2010, sign flipped)", "Religious affiliation", "", "alt"),
}
CTRL = "ln_tfr04 + ln_y04 + g"
SPECS = [  # key, label, formula, subsample
    ("raw", "No controls", "dln ~ X", None),
    ("ctrl", "Starting fertility, income, growth", f"dln ~ X + {CTRL}", None),
    ("region", "… plus region", f"dln ~ X + {CTRL} + C(region)", None),
    ("ctrl_low", "Controls, TFR < 2.5 in 2004", f"dln ~ X + {CTRL}", "low == 1"),
    ("ctrl_high", "Controls, TFR ≥ 2.5 in 2004", f"dln ~ X + {CTRL}", "low == 0"),
    ("level", "TFR 2024 given income", "ln_tfr24 ~ X + ln_y23", None),
    ("level_region", "TFR 2024 given income, plus region", "ln_tfr24 ~ X + ln_y23 + C(region)", None),
]


def sample(key):
    col, sign = MEASURES[key][0], MEASURES[key][1]
    d = d0.dropna(subset=[col]).copy()
    d["Xraw"] = sign * d[col]
    return d


def zscore(d):
    d = d.copy()
    d["X"] = (d.Xraw - d.Xraw.mean()) / d.Xraw.std()
    return d


rows = []
for key, (col, sign, label, short, units, role) in MEASURES.items():
    base = sample(key)
    for sk, slab, f, q in SPECS:
        d = zscore(base.query(q) if q else base)
        m = smf.ols(f, data=d).fit(cov_type="HC1")
        scale = 100 if sk.startswith("level") else 1  # level specs: log TFR -> log points
        rows.append(dict(measure=key, role=role, label=label, spec=sk, spec_label=slab,
                         b=m.params["X"] * scale, se=m.bse["X"] * scale, p=m.pvalues["X"],
                         n=int(m.nobs), r2=m.rsquared))
res = pd.DataFrame(rows)
res.to_csv(os.path.join(HERE, "results.csv"), index=False, float_format="%.4f")

# ---- numbers for the page -------------------------------------------------------------------
LABEL = {"KOR", "CHN", "JPN", "ISR", "NGA", "IND", "IRN", "ITA", "USA", "PHL", "ETH", "EGY", "DEU", "BRA", "RUS", "SAU", "TUR", "COL", "VNM", "THA", "NER", "ARG", "KAZ", "FRA", "SWE", "PAK", "IDN"}
page = {"measures": [], "specs": [{"key": k, "label": l} for k, l, _, _ in SPECS]}
for key, (col, sign, label, short, units, role) in MEASURES.items():
    r = res[res.measure == key].set_index("spec")
    entry = {"key": key, "role": role, "label": label, "short": short, "units": units,
             "coef": {sk: {"b": round(r.loc[sk, "b"], 3), "se": round(r.loc[sk, "se"], 3),
                           "p": round(r.loc[sk, "p"], 4), "n": int(r.loc[sk, "n"])} for sk, *_ in SPECS}}
    if role in ("main", "explore"):
        d = sample(key)
        # Frisch-Waugh: residualise outcome and measure on the controls; the slope equals the "ctrl" coefficient
        ry = smf.ols(f"dln ~ {CTRL}", data=d).fit().resid
        rx = smf.ols(f"Xraw ~ {CTRL}", data=d).fit().resid
        raw_fit = smf.ols("dln ~ Xraw", data=d).fit()
        adj_fit = smf.ols("ry ~ rx", data=pd.DataFrame({"ry": ry, "rx": rx})).fit()
        entry["points"] = [{"iso": i, "name": d.loc[i, "name"], "x": round(float(d.loc[i, "Xraw"]), 4),
                            "y": round(float(d.loc[i, "dln"]), 2), "xr": round(float(rx[i]), 4), "yr": round(float(ry[i]), 2),
                            "t0": round(float(d.loc[i, "tfr2004"]), 2), "t1": round(float(d.loc[i, "tfr2024"]), 2),
                            "low": int(d.loc[i, "low"]), "lab": int(i in LABEL)} for i in d.index]
        entry["fit"] = {"raw": [round(raw_fit.params["Intercept"], 3), round(raw_fit.params["Xraw"], 4)],
                        "adj": [round(adj_fit.params["Intercept"], 3), round(adj_fit.params["rx"], 4)]}
        entry["sign"] = sign
    page["measures"].append(entry)

with open(os.path.join(HERE, "..", "data.js"), "w", encoding="utf-8") as fh:
    fh.write("/* Generated by analysis/culture_analysis.py from analysis/dataset.csv. Do not edit by hand. */\n")
    fh.write("window.CULTURE = " + json.dumps(page, ensure_ascii=False, separators=(",", ":")) + ";\n")

pd.set_option("display.width", 200)
t = res.assign(cell=lambda x: x.b.map("{:+.1f}".format) + x.p.map(lambda p: "***" if p < .01 else "**" if p < .05 else "*" if p < .1 else "") + " (" + x.n.astype(str) + ")")
print(t.pivot(index="measure", columns="spec", values="cell").loc[list(MEASURES), [s[0] for s in SPECS]].to_string())
