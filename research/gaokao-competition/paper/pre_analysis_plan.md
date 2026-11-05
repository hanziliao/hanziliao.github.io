# Pre-Analysis Plan (draft)

**Competing to Conform? College-Entrance Competition, Worker Traits, and Regional Growth in China**
Hanzi Liao, University of Macau. Draft of November 2026.

Equation and proposition numbers refer to `main.pdf`. The plan is structured to map onto a secondary-data preregistration form (e.g. OSF). Fields marked **[TO FILL]** can only be completed by the author and must be answered truthfully before registration.

Register **after** the competition panel and first stage are built, and **before** any outcome variable is merged with competition. The first stage uses no outcome data, so it can inform the plan without compromising it.

---

## 1. Hypotheses

### Confirmatory (primary)

Primary estimand: the within-cell contrast Δ = β₃ − β₁ (equation 8). Favorites are the top tercile of predicted admission probability; underdogs are the bottom tercile. Competition is instrumented.

- **H1 (effort).** Δ > 0 for the effort index (Proposition 1).
- **H2 (exploration).** Δ < 0 for the exploration index (Proposition 1, Corollary 1).

The contrast is primary because province × cohort fixed effects make it robust to direct cohort-size effects, which are the main threat to the cohort-size instrument.

### Confirmatory (secondary)

- **H3.** In the top tercile: β₃ > 0 for the effort index and β₃ < 0 for the exploration index (equation 7).
- **H4 (trade-off).** Across the three terciles, the estimated effects on the two indices have opposite signs (Corollary 1). Report the three pairs and the share with opposite signs; no single test.
- **H5 (entrepreneurship).** In the top tercile, competition lowers self-employment or firm founding conditional on the ability proxies. The effect is attenuated when the exploration index is included as a mediator, and it does not scale with the provincial state-sector wage premium (Remark 1).
- **H6 (industries).** In equation 10, φ < 0 if the graduate workforce's effort response is positive. The signs of φ and the effort response are opposite (Corollary 2).

### Exploratory (clearly labelled as such in the paper)

- Non-linearity in C (binned dose–response; implication E3).
- Individual index components.
- Heterogeneity by gender, childhood hukou type and historical *keju* intensity.
- Policy-event studies (2008 cooperation plan; targeted plans from 2012; post-2014 exam reforms).
- Graduate-level within university × major × cohort comparisons.
- Origin-province growth accounting.

## 2. Data

| Item | Plan |
|---|---|
| Competition panel | Provinces × exam years 1990–2015. Regular Gaokao takers; admissions by student origin (see `data/README.md`, traps 1–2) |
| Instruments | log births 18 years earlier; leave-one-out shift-share predicted seats with base year 1998 (equation 6) |
| Individuals | **[TO FILL: surveys and waves actually obtained, e.g. CFPS 2010–2022, CHFS 2011–2019]** |
| Sample | Birth cohorts 1972–1997, aged 25–55 at survey, with a pre-determined origin province recorded |
| Prior knowledge | **[TO FILL: which of these datasets the author has used before, which outcome variables have been seen, and in what form. Any analysis already run that relates any outcome to province or cohort must be disclosed.]** |

## 3. Variables

**Treatment.** C_B = −log(bachelor admissions / regular takers), for origin province × (birth year + 18). C_E (elite seats) is reported as a secondary treatment.

**Origin.** Province of residence or hukou at age 12 where recorded, else birth province. Never the exam province.

**Predicted admission probability P̂.**
- Linear probability model of college attendance on parental education, childhood hukou type, birth order and sex.
- Cross-fitted leave-one-province-out.
- Terciles are taken over the pooled analysis sample.

**Effort index** (higher = more effort):
- usual weekly hours;
- Big Five conscientiousness;
- log earnings net of education × survey-year means.

**Exploration index** (higher = less conventional):
- Big Five openness;
- self-employment or firm founding;
- private-sector (non-state) employment;
- risk tolerance;
- voluntary job change.

**Index construction** (Anderson 2008):
- Standardize each component within survey × wave.
- Orient signs as above.
- Weight by the row sums of the inverse covariance matrix.
- Compute the index if at least half of its components are non-missing.

## 4. Analysis

**First stage and go/no-go** (decided before outcomes are touched):
- Report the effective F (Montiel Olea–Pflueger) for each instrument separately and jointly, with province and cohort FE, with and without province trends.
- An instrument with effective F < 10 is dropped from the confirmatory analysis.
- If both are dropped, the confirmatory analysis is the OLS version of equation 8, justified by its cell fixed effects. The IV analyses become exploratory.

**Estimation:**
- Equation 7 is estimated by tercile. Equation 8 pools terciles 1 and 3.
- Both include current city × survey year FE.
- Province trends are included in the baseline specification.

**Inference:**
- Wild cluster bootstrap-t clustered by origin province: Webb weights, 9,999 draws.
- Shift-share exposure-robust standard errors (Adão–Kolesár–Morales) reported alongside.
- Two-sided tests at 5%.

**Multiple testing:**
- The primary family is H1 and H2: two tests. Report Anderson (2008) sharpened q-values.
- Components and secondary hypotheses form separate families, with q-values reported.

**Placebo:**
- Reduced form of both indices on log births among the bottom quintile of predicted senior-high completion.
- If the placebo rejects at 5%, the cohort-size instrument is treated as invalid for the tercile-level estimates (H3). Equation 8 remains primary.

**Robustness** (pre-specified, all reported):
- Drop the municipalities.
- Drop the destinations of exam-motivated migration: Hainan, Xinjiang, Tibet, Qinghai, Inner Mongolia, Ningxia.
- Without province trends.
- C_E instead of C_B.
- Each instrument alone.
- Leave one province out.
- Paper-type × year FE.
- Lee bounds for attrition / survey non-coverage.

**Missing data:** no imputation of treatment or origin. Outcome components are handled by the index rule above.

**Power** (Appendix C of the paper):
- With about 40 respondents per province–cohort cell and an ICC of 0.01, the MDE for Δ is about 0.045 outcome-SD per SD of identifying variation in C.
- **[TO FILL after the first stage: the residual SD of instrumented C, and hence the MDE per unit of C.]**

## 5. Deviations

Any deviation from this plan will be listed in the paper, with reasons and with results under both the registered and the revised specification.
