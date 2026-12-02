# ATLAS accuracy report

**Labels are model-generated (Claude), not human-verified.** They were written by reading each
description before the system code was opened, but they are still one model's judgement and need
human spot checks (suggest re-labelling at least 30 rows, prioritising the disagreement tables below)
before any number here is quoted as ground truth.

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
| explicit_no | 23 | 19 | 15 | 0.79 | 0.65 |
| citizenship_required | 35 | 25 | 25 | 1.00 | 0.71 |
| explicit_yes | 4 | 3 | 3 | 1.00 | 0.75 |
| conflicting | 0 | 0 | 0 | n/a | n/a |
| opt_welcome | 0 | 0 | 0 | n/a | n/a |
| none | 98 | 113 | 98 | 0.87 | 1.00 |

Exact 6-class accuracy: **0.88** (n=160)

Confusion (label -> system), non-zero cells: citizenship_required->citizenship_required: 25, citizenship_required->explicit_no: 4, citizenship_required->none: 6, explicit_no->explicit_no: 15, explicit_no->none: 8, explicit_yes->explicit_yes: 3, explicit_yes->none: 1, none->none: 98

### Restriction gate (explicit_no OR citizenship_required)

label positives 58, system positives 44, TP 44, FP 0, FN 14: **precision 1.00, recall 0.76**

## Experience (atlas.eligibility.experience.extract)

- required_years exact match (null==null counts): **145/160 = 0.91**
- on postings where the label states years: 86/100 = 0.86
- on postings where the label says not stated: system also null 59/60
- preferred_years exact match: 153/160 = 0.96
- 'passes 0-2 year gate' accuracy: **0.99** (label-pass 23, system-pass 21, precision 1.00, recall 0.91)
  - ground truth = label required_years known and <= 2 and not a senior title; system = experience.passes_gate
- senior_title vs system seniority=='senior': 0.94

## Relevance (atlas.eligibility.taxonomy.classify)

label relevant 81, system relevant 147: **precision 0.52, recall 0.95**, accuracy 0.54


## Every disagreement

Quotes are the labeller's evidence (<=25 words) unless marked `sys:` (system excerpt).

### Sponsorship

| id | title | label | system | quote |
|---|---|---|---|---|
| 8f72a9a6 | Marketing Data Analyst | explicit_no | none | not considering applicants for this position that require any type of immigration sponsorship... F1-OPT, F1-CPT, H-1B |
| e089792c | Data Scientist | citizenship_required | none | Must be able to obtain and maintain a Public Trust clearance. Must have lived in the United States for 3 out of the past 5 years. |
| a01905bd | Associate Consultant — Workplace Advisory | explicit_no | none | this position is not eligible for employment visa sponsorship |
| b1b77fbd | Senior Analytics Engineer | explicit_no | none | Seeq does not sponsor US F1 or H-1B work visas |
| c12a37ec | Senior Technical Business Systems Analyst | explicit_no | none | CapTech cannot transfer nor sponsor a work visa for this position. |
| c0a20f0d | Senior Technical Business Systems Analyst | explicit_no | none | CapTech cannot transfer nor sponsor a work visa for this position. |
| d7072758 | Leadership Development Program 2027 | explicit_yes | none | We are able to host J-1 Exchange Visitors through a designated sponsor organization. |
| 67c47b4e | Senior Machine Learning Engineer | citizenship_required | none | you will need to be eligible for UK Security Clearance (SC) |
| cca34d08 | AI/ML Data Engineer | citizenship_required | none | Clearance Level: TS/SCI, Must Have Clearance to Start |
| 44348408 | Staff Operations Analyst, Mission Engineering, Air Dominance | citizenship_required | none | Currently possesses and is able to maintain an active U.S. Secret security clearance |
| b82e3197 | Associate Machine Learning Engineer | citizenship_required | explicit_no | offer may be conditioned on authorization to receive... controlled technology... without sponsorship for an export license |
| e5123107 | Risk & Compliance Analyst II - Third-Party Risk Management | explicit_no | none | Visa Sponsorship No |
| ecac4a21 | Operations Analyst | citizenship_required | explicit_no | SECRET Security Clearance Required |
| a0ea39af | Business Intelligence Analyst | citizenship_required | explicit_no | SECRET Security Clearance Required |
| ea85209f | Data Quality Analyst | citizenship_required | explicit_no | SECRET Security Clearance Required |
| 0486282e | Financial Analyst - Provider Reimbursement | explicit_no | none | not considering applicants for this position that require any type of immigration sponsorship... F1-OPT, F1-CPT, H-1B |
| 17da9351 | Lead Machine Learning Engineer | citizenship_required | none | you will need to be eligible for UK Security Clearance (SC) |
| 2dceda48 | Senior Technical Business Systems Analyst | explicit_no | none | CapTech cannot transfer nor sponsor a work visa for this position. |
| 3c3fcdea | Exploitation Specialist / Data Scientist (Senior) | citizenship_required | none | TS/SCI with CI Poly Eligibility |

### Required years

| id | title | label | system | quote |
|---|---|---|---|---|
| ef61c300 | Programmer Analyst - (entry-level data analyst/data scientis | 0 | null | Work experience a plus |
| a01905bd | Associate Consultant — Workplace Advisory | 1 | null | At least one year of experience in paid professional work |
| 481ab0f8 | Sr. Software Engineer (AI Data Engineering) | 5 | null | 5+ years of experience in software engineering with a focus on automation tools |
| e5123107 | Risk & Compliance Analyst II - Third-Party Risk Management | 4 | null | Minimum four (4) years of experience in Internal Audit |
| 0486282e | Financial Analyst - Provider Reimbursement | 3 | 4 | 4+ years of financial analytical experience; OR 3+ years of financial analytical experience with 1+ year of health care |
| 08cb79e5 | Sr. Machine Learning Engineer, Recommendation Systems | 5 | null | 5+ years of industry experience in implementing recommender systems |
| 05c60bfb | Lead Machine Learning Engineer, AI | null | 5 | sys: Due to this restriction we can currently only recruit candidates who have the right to work in the UK without sponsorship and who have lived in the UK for the l |
| 52347c24 | Sr Business Systems Analyst (SuccessFactors) | 5 | 3 | 5+ years of delivering high-quality HR/IT solutions |
| e045bb65 | Business Analyst | 7 | null | Minimum seven (7) years’ work experience, preferably within IT |
| b630e6d4 | Principal Data Engineer, Global Security | 4 | 8 | 8+ years of related experience for a bachelor's degree, 6+ years for a master's degree, or 4+ years for a doctoral degree |
| 2e1a6cb1 | Associate Director, Marketing Insights and Business Intellig | 8 | 10 | Minimum of 10 years of relevant experience (or 8 years if have PhD or Masters) |
| 94e2c7a1 | Business Analyst (Banking domain) | 5 | null | Minimum 5 years of Business Analysis experience in Banking |
| 901bb29d | Member of Technical Staff (Machine Learning Engineer, Search | 5 | null | Minimum of 5 years of working on search or recsys-related projects |
| 3ec484cb | Senior, ML Engineer - Tracking | 1 | 6 | 6+ years... or a Master’s degree with 3+ years... or a PhD with 1+ year of relevant industry experience |
| 60f9139d | Senior, ML Engineer - VLM | 3 | 6 | Master’s Degree in a related technical field plus competences typically acquired through 3+ years of experience |

### 0-2 year gate

| id | title | label pass | system pass | label years / senior | system years / seniority |
|---|---|---|---|---|---|
| ef61c300 | Programmer Analyst - (entry-level data analyst/data scientis | True | False | 0 / False | null / entry |
| a01905bd | Associate Consultant — Workplace Advisory | True | False | 1 / False | null / entry |

### Relevance

| id | title | label | system (family) |
|---|---|---|---|
| 6e40a84b | Machine Learning Engineer, AI (SFIA 3) | False | True (technical_data) |
| 69e104a4 | ML Engineer Specialist - Freelance AI Trainer Project | False | True (technical_data) |
| 80abd241 | IT Systems Analyst I | False | True (specialized_analyst) |
| cab49924 | Machine Learning Engineer | False | True (technical_data) |
| 3fb1d686 | Economic Research Analyst / Junior Data Scientist - 1089 | True | False (specialized_analyst) |
| c12a37ec | Senior Technical Business Systems Analyst | False | True (specialized_analyst) |
| 96641efa | Business Operations Analyst | True | False (specialized_analyst) |
| eeb56046 | Graduate Risk Analyst | True | False (specialized_analyst) |
| c0a20f0d | Senior Technical Business Systems Analyst | False | True (specialized_analyst) |
| 34486074 | Senior Financial Analyst, Central Finance | False | True (specialized_analyst) |
| 696fa48b | New Graduate Engineer, Electrical - Satellites (Starlink) | False | True (graduate_programs) |
| c6a78a2b | Sr Machine Learning Engineer II | False | True (technical_data) |
| d7072758 | Leadership Development Program 2027 | False | True (graduate_programs) |
| c7c7d9b0 | Lifecycle Electrical Engineer (Prism) - New Grad | False | True (graduate_programs) |
| ac1153b6 | Machine Learning Engineer | False | True (technical_data) |
| d279edbe | New Graduate Engineer, Propulsion (Starship) | False | True (graduate_programs) |
| d10fb22b | Senior Financial Analyst, Central Finance | False | True (specialized_analyst) |
| f63b25cb | Senior Financial Analyst - FP&A | False | True (specialized_analyst) |
| 8e939005 | Senior Financial Analyst, Rocket Motor Systems | False | True (specialized_analyst) |
| 4d412717 | Program Financial Analyst, AD&S | False | True (specialized_analyst) |
| 67c47b4e | Senior Machine Learning Engineer | False | True (technical_data) |
| fe23f173 | Machine Learning Engineer | False | True (technical_data) |
| 44348408 | Staff Operations Analyst, Mission Engineering, Air Dominance & Strike, | False | True (specialized_analyst) |
| acc03fd7 | Financial Analyst II, Electromagnetic Warfare | False | True (specialized_analyst) |
| bbf708d5 | 2027 New Grad Optical Engineer | False | True (graduate_programs) |
| c4328b17 | Senior Machine Learning Engineer | False | True (technical_data) |
| d9bd5cd1 | New Graduate Engineer, Launch & Test (Starship) | False | True (graduate_programs) |
| b82e3197 | Associate Machine Learning Engineer | False | True (technical_data) |
| fe0e3f9b | New Graduate Engineer, Starship Components | False | True (graduate_programs) |
| 88375d3f | Financial Analyst II | False | True (specialized_analyst) |
| 52063485 | Financial Analyst II, AD&S | False | True (specialized_analyst) |
| 408c7b6c | Staff Backend Engineer, Data Platform | False | True (technical_data) |
| ea85209f | Data Quality Analyst | True | False (specialized_analyst) |
| 6fc39120 | Machine Learning Engineer | False | True (technical_data) |
| 0486282e | Financial Analyst - Provider Reimbursement | False | True (specialized_analyst) |
| 076d4b3d | Senior Machine Learning Engineer | False | True (technical_data) |
| 17da9351 | Lead Machine Learning Engineer | False | True (technical_data) |
| 8c188db8 | Senior Financial Analyst, Central Finance | False | True (specialized_analyst) |
| aa0f236e | New Graduate Engineer, Civil/Structural (Starship) | False | True (graduate_programs) |
| 08cb79e5 | Sr. Machine Learning Engineer, Recommendation Systems | False | True (technical_data) |
| b26fbd2c | Principal Technical Business Analyst- Retail Strategy | False | True (data_analytics_bi) |
| 085f8c57 | Technical VP - AI Data Platform | False | True (technical_data) |
| 7c86cf5f | Business Analyst  - Digital Assets | False | True (data_analytics_bi) |
| 05c60bfb | Lead Machine Learning Engineer, AI | False | True (technical_data) |
| 52347c24 | Sr Business Systems Analyst (SuccessFactors) | False | True (specialized_analyst) |
| b5b08e47 | Business Analyst | False | True (data_analytics_bi) |
| 2dceda48 | Senior Technical Business Systems Analyst | False | True (specialized_analyst) |
| e045bb65 | Business Analyst | False | True (data_analytics_bi) |
| 5b0dd643 | Sr Business Analyst - IT | False | True (data_analytics_bi) |
| d6b8d586 | Machine Learning Engineer III | False | True (technical_data) |
| 543e8987 | Additive Engineer (New Grad Summer 2027) | False | True (graduate_programs) |
| 9173287d | Business Analyst | False | True (data_analytics_bi) |
| a266798b | Machine Learning Engineer | Practice IA | False | True (technical_data) |
| ac689a7d | Machine Learning Engineer | False | True (technical_data) |
| ae6a762d | Business analyst(IT) | False | True (data_analytics_bi) |
| 94e2c7a1 | Business Analyst (Banking domain) | False | True (data_analytics_bi) |
| 901bb29d | Member of Technical Staff (Machine Learning Engineer, Search) | False | True (technical_data) |
| 175bc903 | ML Engineer (Full Stack) | False | True (technical_data) |
| f4b84709 | Business Analyst – Target Operating Model | False | True (data_analytics_bi) |
| 2862d8d4 | Founding Machine Learning Engineer | False | True (technical_data) |
| 3ec484cb | Senior, ML Engineer - Tracking | False | True (technical_data) |
| fc49ce55 | Machine Learning Engineering Manager II | False | True (technical_data) |
| f37df85a | FPGA Engineer (New Grad Summer 2027) | False | True (graduate_programs) |
| fb551203 | Senior Machine Learning Engineer, Energy Products | False | True (technical_data) |
| bd5da8ca | Business analyst immediately required. | False | True (data_analytics_bi) |
| 06e718d3 | Business Analyst  with Financial | False | True (data_analytics_bi) |
| 7b628146 | Business Analyst with Healthcare | False | True (data_analytics_bi) |
| ed454f15 | Senior Financial Analyst, Corporate Finance | False | True (specialized_analyst) |
| 717f8166 | Software Engineer, New Grad - Infrastructure | False | True (graduate_programs) |
| 09797f1f | HR Business Analyst | False | True (data_analytics_bi) |
| 60f9139d | Senior, ML Engineer - VLM | False | True (technical_data) |
| 26f0fa47 | Software Engineer, New Grad (Dec 2026) | False | True (graduate_programs) |
| bdaa50b5 | UKG Scheduling Systems Analyst | False | True (specialized_analyst) |
| 47620f72 | Software Engineer (New Grad Summer 2027) | False | True (graduate_programs) |
