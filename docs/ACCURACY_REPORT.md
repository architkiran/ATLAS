# ATLAS accuracy report

**Labels are model-generated (Claude), not human-verified.** They were written by reading each
description before the system code was opened, but they are still one model's judgement and need
human spot checks (suggest re-labelling at least 30 rows, prioritising the disagreement tables below)
before any number here is quoted as ground truth.

> **Measured after fixes (2026-12-01):** restriction gate precision 1.00 / recall 1.00 (was 1.00 / 0.76); sponsorship
> 6-class accuracy 0.99 (was 0.88); 0-2 year gate precision 1.00 / recall 0.96 (was 0.91); relevance precision 0.70
> under the labeller's definition (was 0.52) and 0.93 under the spec's definition, which includes ML engineers and
> analytics business analysts. Every audit failure case is now a regression test (tests/unit/test_accuracy_regressions.py).
> Same 160 model-made labels: the next step is a human spot check of at least 30 rows.

- Sample: 160 real public postings with non-empty descriptions (descriptions truncated at 8000 chars in the export).
- Stratified: authorized 12, citizen 14, clearance 10, itar 6, masters 8, opt 6, plus 6, preferred 6, random 50, sponsor 16, visa 10, yoe 16 (keyword strata are hard-case oversamples,
  so the metrics are NOT population estimates).
- Label sponsorship distribution: citizenship_required 35, explicit_no 23, explicit_yes 4, none 98.
  No `opt_welcome` or `conflicting` cases occurred in the sample, so those classes are unmeasured.
- Label revisions: 3 rows (CapTech Senior DE Columbus, Anthropic TLM Claude Code DS, Anthropic DS GTM) had a years
  sentence missed in the first labelling pass; they were corrected after the first measurement run and are marked
  `label_revision` in labels.jsonl. All other labels are as written before the system code was read.
- Reproduce: `cd /home/claude/atlas && python3 scripts/measure_accuracy.py`

### Labelling conventions (differences in definition, not necessarily system bugs)
- `citizenship_required` includes ITAR/EAR US-person rules and any required clearance (US Secret/TS, Public Trust,
  UK SC). Soft wording ("you *may* need to be eligible for SC") was labelled `none`.
- "Must be authorized to work" with no sponsorship wording was labelled `none`.
- `required_years` = the *minimum* mandatory years across alternative paths (e.g. "6+ with BS, 3+ with MS, 1+ with PhD" -> 1;
  "4+ or 3+ with healthcare" -> 3). The system takes the *maximum* number found in requirement sentences, so these differ by design.
- `relevant` = data analytics, BI, data engineering, data science or data-heavy analyst work. ML engineering,
  FP&A/financial analyst, IT/business-systems BA and software engineering were labelled not relevant; the system's
  taxonomy deliberately includes ML engineers and (with signals) financial/systems analysts.

## Sponsorship signal (atlas.sponsorship.text.analyze)

| class | label n | system n | TP | precision | recall |
|---|---|---|---|---|---|
| explicit_no | 23 | 23 | 23 | 1.00 | 1.00 |
| citizenship_required | 35 | 35 | 35 | 1.00 | 1.00 |
| explicit_yes | 4 | 3 | 3 | 1.00 | 0.75 |
| conflicting | 0 | 0 | 0 | n/a | n/a |
| opt_welcome | 0 | 0 | 0 | n/a | n/a |
| none | 98 | 99 | 98 | 0.99 | 1.00 |

Exact 6-class accuracy: **0.99** (n=160)

Confusion (label -> system), non-zero cells: citizenship_required->citizenship_required: 35, explicit_no->explicit_no: 23, explicit_yes->explicit_yes: 3, explicit_yes->none: 1, none->none: 98

### Restriction gate (explicit_no OR citizenship_required)

label positives 58, system positives 58, TP 58, FP 0, FN 0: **precision 1.00, recall 1.00**

## Experience (atlas.eligibility.experience.extract)

- required_years exact match (null==null counts): **148/160 = 0.93**
- on postings where the label states years: 88/100 = 0.88
- on postings where the label says not stated: system also null 60/60
- preferred_years exact match: 152/160 = 0.95
- 'passes 0-2 year gate' accuracy: **0.99** (label-pass 23, system-pass 22, precision 1.00, recall 0.96)
  - ground truth = label required_years known and <= 2 and not a senior title; system = experience.passes_gate
- senior_title vs system seniority=='senior': 0.93

## Relevance (atlas.eligibility.taxonomy.classify)

label relevant 81, system relevant 108: **precision 0.70, recall 0.94**, accuracy 0.77


## Every disagreement

Quotes are the labeller's evidence (<=25 words) unless marked `sys:` (system excerpt).

### Sponsorship

| id | title | label | system | quote |
|---|---|---|---|---|
| d7072758 | Leadership Development Program 2027 | explicit_yes | none | We are able to host J-1 Exchange Visitors through a designated sponsor organization. |

### Required years

| id | title | label | system | quote |
|---|---|---|---|---|
| ef61c300 | Programmer Analyst - (entry-level data analyst/data scientis | 0 | null | Work experience a plus |
| b645fd9b | Senior Data Engineer (AWS, Azure, GCP) | 5 | null | 5+ years of experience delivering data engineering solutions on cloud platform |
| 659f1030 | Sr. Business Analyst (Starlink) | 5 | 3 | 5+ years of professional experience in reporting and analytics |
| 481ab0f8 | Sr. Software Engineer (AI Data Engineering) | 5 | 4 | 5+ years of experience in software engineering with a focus on automation tools |
| e5123107 | Risk & Compliance Analyst II - Third-Party Risk Management | 4 | null | Minimum four (4) years of experience in Internal Audit |
| 28321e7c | Senior Data Engineer (AWS, Azure, GCP) | 5 | null | 5+ years of experience delivering data engineering solutions on cloud platform |
| 0cfaaa90 | Senior Data Engineer (AWS, Azure, GCP) | 5 | null | 5+ years of experience delivering data engineering solutions on cloud platform |
| 0486282e | Financial Analyst - Provider Reimbursement | 3 | 4 | 4+ years of financial analytical experience; OR 3+ years of financial analytical experience with 1+ year of health care |
| 52347c24 | Sr Business Systems Analyst (SuccessFactors) | 5 | null | 5+ years of delivering high-quality HR/IT solutions |
| 2e1a6cb1 | Associate Director, Marketing Insights and Business Intellig | 8 | 10 | Minimum of 10 years of relevant experience (or 8 years if have PhD or Masters) |
| 901bb29d | Member of Technical Staff (Machine Learning Engineer, Search | 5 | null | Minimum of 5 years of working on search or recsys-related projects |
| 60f9139d | Senior, ML Engineer - VLM | 3 | 6 | Master’s Degree in a related technical field plus competences typically acquired through 3+ years of experience |

### 0-2 year gate

| id | title | label pass | system pass | label years / senior | system years / seniority |
|---|---|---|---|---|---|
| ef61c300 | Programmer Analyst - (entry-level data analyst/data scientis | True | False | 0 / False | null / entry |

### Relevance

| id | title | label | system (family) |
|---|---|---|---|
| 6e40a84b | Machine Learning Engineer, AI (SFIA 3) | False | True (technical_data) |
| 69e104a4 | ML Engineer Specialist - Freelance AI Trainer Project | False | True (technical_data) |
| cab49924 | Machine Learning Engineer | False | True (technical_data) |
| 3fb1d686 | Economic Research Analyst / Junior Data Scientist - 1089 | True | False (specialized_analyst) |
| 96641efa | Business Operations Analyst | True | False (specialized_analyst) |
| eeb56046 | Graduate Risk Analyst | True | False (specialized_analyst) |
| c6a78a2b | Sr Machine Learning Engineer II | False | True (technical_data) |
| ac1153b6 | Machine Learning Engineer | False | True (technical_data) |
| 67c47b4e | Senior Machine Learning Engineer | False | True (technical_data) |
| fe23f173 | Machine Learning Engineer | False | True (technical_data) |
| 44348408 | Staff Operations Analyst, Mission Engineering, Air Dominance & Strike, | False | True (specialized_analyst) |
| c4328b17 | Senior Machine Learning Engineer | False | True (technical_data) |
| b82e3197 | Associate Machine Learning Engineer | False | True (technical_data) |
| 408c7b6c | Staff Backend Engineer, Data Platform | False | True (technical_data) |
| ea85209f | Data Quality Analyst | True | False (specialized_analyst) |
| 6fc39120 | Machine Learning Engineer | False | True (technical_data) |
| 0486282e | Financial Analyst - Provider Reimbursement | False | True (specialized_analyst) |
| 076d4b3d | Senior Machine Learning Engineer | False | True (technical_data) |
| 17da9351 | Lead Machine Learning Engineer | False | True (technical_data) |
| 08cb79e5 | Sr. Machine Learning Engineer, Recommendation Systems | False | True (technical_data) |
| 085f8c57 | Technical VP - AI Data Platform | False | True (technical_data) |
| 05c60bfb | Lead Machine Learning Engineer, AI | False | True (technical_data) |
| 5b0dd643 | Sr Business Analyst - IT | False | True (data_analytics_bi) |
| d6b8d586 | Machine Learning Engineer III | False | True (technical_data) |
| a266798b | Machine Learning Engineer | Practice IA | False | True (technical_data) |
| ac689a7d | Machine Learning Engineer | False | True (technical_data) |
| ae6a762d | Business analyst(IT) | False | True (data_analytics_bi) |
| 901bb29d | Member of Technical Staff (Machine Learning Engineer, Search) | False | True (technical_data) |
| 175bc903 | ML Engineer (Full Stack) | False | True (technical_data) |
| 2862d8d4 | Founding Machine Learning Engineer | False | True (technical_data) |
| 3ec484cb | Senior, ML Engineer - Tracking | False | True (technical_data) |
| fc49ce55 | Machine Learning Engineering Manager II | False | True (technical_data) |
| fb551203 | Senior Machine Learning Engineer, Energy Products | False | True (technical_data) |
| 09797f1f | HR Business Analyst | False | True (data_analytics_bi) |
| 60f9139d | Senior, ML Engineer - VLM | False | True (technical_data) |
| bdaa50b5 | UKG Scheduling Systems Analyst | False | True (specialized_analyst) |
| d4d89a28 | Marketing Analyst | True | False (specialized_analyst) |
