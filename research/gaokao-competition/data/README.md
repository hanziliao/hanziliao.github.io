# Data: schemas and acquisition plan

Nothing in this folder is real data yet. The code reads four raw files from `data/raw/`. `code/make_synthetic.py` writes fake files with the same schemas to `data/synthetic/raw/` for testing.

Real survey microdata (CFPS, CHFS, CGSS, CLDS, CEPS) are licensed. **Do not commit them.** `data/raw/` is git-ignored for that reason.

## 1. `provincial_exam.csv`: one row per province × exam year

| column | type | definition |
|---|---|---|
| `province` | str | province code (use one coding throughout, e.g. GB/T 2260 two-digit) |
| `exam_year` | int | Gaokao year |
| `takers` | float | registered exam takers in the province |
| `bachelor_admits` | float | bachelor-level (本科) admissions of students domiciled in the province |
| `elite_admits` | float | admissions to 985/211 universities of students domiciled in the province |
| `takers_definition` | str | optional; e.g. `regular` or `all_inclusive` (see trap 1) |
| `admits_source` | str | optional; e.g. `exam_authority` or `sum_of_plans` (see trap 2) |

Sources to collect, for 1990–2015:
- provincial examination authority (省教育考试院 / 招生考试院) annual announcements: the most authoritative source for takers and for admissions of the province's own students
- Ministry of Education releases
- 《中国教育统计年鉴》 and 《中国教育年鉴》
- the data appendices of existing papers that use provincial quotas (e.g. Yang 2024 combines national administrative admission data with surveys). Ask the authors whether the province × year series can be shared.

**Two measurement traps (check every series before use):**

1. **Takers: one definition across years.** Many recent provincial "报名人数" figures are *all-inclusive* (全口径). They also count vocational single-track candidates (单招), upgrade candidates and others, so they are not comparable over time with regular Gaokao takers (普通高考统考). Record the definition in a `takers_definition` column and harmonize on regular takers. National totals give a sanity check: regular takers peaked at about 10.5 million in 2008, and were 9.12 million in 2013, 9.39 million in 2014 and 9.42 million in 2015 (People's Daily, via 浙江在线, 2016).
2. **Admissions: by student origin, not by university location.** Provincial "普通高校招生数" in yearbooks and statistical bulletins usually counts students enrolled at universities *located in* the province, whichever province the students come from. The competition measure needs admissions *of students from* the province. Quotas move across provinces (e.g. 生源计划调入/调出 under the cooperation plans), so the two series differ. Preferred construction:
   - from exam-authority releases on the province's own admitted students;
   - or bottom-up, as the sum over universities of each university's plan for the province (file 3). For elite admissions this is the default: sum each 985/211 university's provincial plan.

   Record which construction each province-year uses (`admits_source`).

## 2. `births.csv`: one row per province × birth year

| column | type | definition |
|---|---|---|
| `province` | str | as above |
| `birth_year` | int | calendar year |
| `births` | float | live births (birth rate × mid-year population if counts are unavailable) |

Sources: provincial statistical yearbooks, and 《中国人口统计年鉴》 for 1972–1997.

Optional extra instrument: province-year birth-control fines (Ebenstein 2010, *JHR*).

## 3. `university_province_plans.csv`: one row per university × province × year

| column | type | definition |
|---|---|---|
| `university` | str | university identifier |
| `province` | str | province of the students admitted |
| `year` | int | admission year |
| `seats` | float | planned (or actual) admissions of university to that province |

This file feeds the shift-share instrument (paper, equation 6). The base year defaults to 1998 (`--base-year`).

Sources: published national admission plans, and universities' archived 分省招生计划 / 录取统计. Coverage before the mid-2000s will be patchy. Plan to start with 985/211 universities.

## 4. `individuals.csv`: one row per person (harmonized across surveys)

| column | type | definition |
|---|---|---|
| `pid` | str/int | person id (prefix by survey) |
| `survey`, `survey_year` | str, int | source survey and wave |
| `birth_year` | int | year of birth (exam cohort = birth year + 18) |
| `origin_province` | str | **pre-determined** origin: residence or hukou province at age 12 if recorded, else birth province. Never the exam province |
| `current_city` | str | city of residence at the survey |
| `parent_edu`, `urban_child`, `birth_order`, `female` | int | pre-determined covariates used to predict admission |
| `senior_high`, `college`, `edu_level` | int | attainment (outcomes and mediators, not controls) |
| `hours` | float | usual weekly work hours |
| `conscientiousness`, `openness` | float | Big Five scales (where available) |
| `log_earnings` | float | log annual labor earnings |
| `self_employed`, `private_sector`, `job_mobility` | int | 0/1 indicators |
| `risk_tolerance` | float | risk-attitude measure (e.g. CHFS lottery question) |

Any outcome column may be missing for a survey. Indices are built from the columns that are present.

**Before harmonizing, check each survey's questionnaire.** Confirm which origin variables are recorded (birthplace, childhood residence, hukou type vs. hukou province) and in which waves the personality and risk modules exist. The paper currently describes these at a level that still needs this verification.

## Derived

`code/build_competition.py` writes `data/derived/competition_panel.csv` with:
- `C_B`, `C_E`: competition measures, −log admission rate
- `log_births_lag18`: cohort-size instrument
- `log_pred_seats`: shift-share instrument
- `admit_rate_B`, `admit_rate_E`
