# Sources for `dataset.csv`

One row per country with at least 1 million people in 2024 and World Bank data on fertility and GDP per capita (151 countries). Measures are merged by ISO 3166-1 alpha-3 code. Data was retrieved in November 2026. The World Bank, Wikipedia, WVS and other original hosts were not reachable from the build environment, so each series comes from a public GitHub copy, checked against a second copy where one exists.

| Columns | Measure | Original source | Copy used (repository @ commit, path) | Check |
|---|---|---|---|---|
| `tfr2004`, `tfr2024`, `pop2024`, `gdppc_ppp2004`, `gdppc_ppp2023`, `gdppc_growth_pct` | Total fertility rate (`SP.DYN.TFRT.IN`), population (`SP.POP.TOTL`), GDP per capita PPP, constant 2021 $ (`NY.GDP.PCAP.PP.KD`); growth = average annual log growth 2004–23 (nearest year within ±2 if missing) | World Bank, World Development Indicators | `open-numbers/ddf--open_numbers--world_development_indicators` (master, built 2026-10-18), `datapoints/` | Spot checks against published WDI values (e.g. Korea 0.75 and Japan 1.15 in 2024) |
| `statehist` | State Antiquity Index v3, 5% discounting, normalised (`statehistn05v3`) | Bockstette, Chanda & Putterman (2002); Putterman v3 | `ksreyes/twopoints` @ f983eb7f, `datasets/roots/2013_longterm.dta` (Spolaore & Wacziarg long-term data) | Correlation 0.90 with the 2002 appendix table (v1, 104 countries) |
| `statehist_adj` | State history adjusted for population ancestry | Putterman & Weil (2010) | same file (`adjstatehist`) | USA 0.64, AUS 0.71, CAN 0.72, as expected |
| `agyears_k` | Thousand years since the Neolithic transition | Putterman (2006) | same file; matches Ashraf & Galor (2013) `yst` exactly (`barwein/NC_for_IV` @ afe03056) | Exact match on 159 countries |
| `trad_secular_2004`, `trad_secular_2004_year`, `trad_secular_latest`, `trad_secular_latest_year` | Inglehart–Welzel traditional (−) vs secular-rational (+) score. `_2004` uses the survey year closest to 2004 within 1994–2012; `_latest` uses the latest survey | WVS/EVS cultural map files `CulturalMapFinalEVSWVS_2023.xlsx` and `Cultural_Map_scores_2022.xls` | `Bartor/iw-map` @ 2cf1a2f8, `data/inglehart_welzel.json` | Correlation 0.99999 with The Economist's reproduction (`TheEconomist/cultural_map_python` @ 2cea5635), 407 country-years |
| `men_job_priority_2004_pct`, `men_job_priority_2004_year` | % agreeing "When jobs are scarce, men should have more right to a job than women" (WVS/EVS 3-point item), survey closest to 2004 | WVS/EVS, aggregated with survey weights | `fsolt/dcpo_gender_roles` @ 2a3627dc, `data/dcpo_input_raw.csv`; only rows drawn purely from WVS/EVS were kept | Matches independent wave-5 tables (`statecs/KTH` @ cc86abe4) to within 1.7 points |
| `gallup_relig_important_2009` | % saying religion is an important part of daily life | Gallup World Poll 2006–09 (Crabtree 2010), as tabulated on Wikipedia "Importance of religion by country" (revision 1182449604) | Saved page in `md97331/-Document-Search-Application` @ ea88cbed | Correlation 0.88 with WVS/EVS "very important"; China is not covered |
| `ivs_relig_very_important_earliest_pct` | % saying religion is "very important", earliest wave | Integrated Values Surveys v4 (WVS + EVS) | `owid/owid-grapher-svgs` @ 4edf9917, `variables/1076319.data.json` | Matches `JasonDD/dynamics-web-replication` @ ab4aff94 on all 400 rows |
| `wvs_god_importance_earliest` | Importance of God in your life, 1–10, earliest survey | WVS/EVS via Quality of Government Standard time series (Jan 2025), `wvs_godimp` | `braydeck/USMultiPartySystem` @ cd1d3000, `polarization/data/raw/qog_std_ts_jan25.csv` | Matches two other copies of the QoG cross-section file |
| `pew_unaffiliated_2010_pct` | % religiously unaffiliated, 2010 | Pew Research Center, Global Religious Composition 2010–2020 (2025 release) | `owid/owid-grapher-svgs` @ 4edf9917, variable 1119763 | Religious shares sum to 100 for every country |
| `hofstede_lto` | Long-term orientation (0–100) | Hofstede, `6-dimensions-for-website-2015-08-16.csv` | `Scarelette/CulturePark` @ a5dc627e; byte-identical to `plotly/datasets` @ 0c447c47 | Identical files |

Region is the World Bank six-region grouping as recorded by Gapminder (`ddf--entities--geo--country.csv` in the WDI mirror).

## Known gaps

- Taiwan is not in the World Bank data, and China is missing from the Gallup table.
- Survey measures cover 85–104 countries; the state history index covers 136. It is missing for several Gulf states, Iraq and Tanzania.
- Survey years differ by country (see the `_year` columns).
