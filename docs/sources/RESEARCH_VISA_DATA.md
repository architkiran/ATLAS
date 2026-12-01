# ATLAS Visa Evidence Datasets and Rules (as of 2026-12-01)

"UNVERIFIED" = not confirmed from a fetched official page this session. Legal text below is information for ranking signals, not legal advice.

## A. Datasets

### US DOL OFLC (LCA, PERM, PW, H-2A/B, CW-1)
Sources: https://www.dol.gov/agencies/eta/foreign-labor/performance ; https://catalog.data.gov/dataset/office-of-foreign-labor-certification-oflc-case-disclosure-data ; https://www.aila.org/library/oflc-releases-public-disclosure-data-and-selected-program-statistics-for-q3-of-fy26
- Cumulative quarterly and fiscal-year releases, organized by federal FY (Oct 1 - Sep 30), keyed by OFLC case number; data.gov lists format as Excel (.xls/.xlsx) with accrual R/P3M (quarterly). A Record Layout document defines each field.
- Latest seen: Q3 FY26 disclosure files (final determinations Oct 1 2025 - Jun 30 2026) released Aug 14 2026. FY2026 Q4 statistics PDFs exist (data as of Sep 30 2026): https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/FY26Q4/LCA_Selected_Statistics_FY2026_Q4.pdf . Whether Q4 xlsx disclosure files are posted: UNVERIFIED.
- Direct xlsx URLs: NOT retrievable via the fetch tool (page lists only state PDFs). UNVERIFIED pattern from memory: https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/LCA_Disclosure_Data_FY20XX_QX.xlsx / PERM_Disclosure_Data_FY20XX.xlsx. Scrape the performance page at runtime for links.
- Record layout PDF example (LCA Appendix A): https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/LCA_Appendix_A_Record_Layout_FY2026_Q2.pdf . Main-file field list (employer name, FEIN, SOC, wage, worksite, case status) not confirmed this session: UNVERIFIED; read the main LCA Record Layout at ingest time.
- LCA stats count employers by unique FEIN (one employer name may repeat).

### USCIS H-1B Employer Data Hub
Sources attempted: uscis.gov hub page and launch alert (both fetch errors). Secondary: https://careertools.binghamton.edu/resources/h-1b-employer-data-hub/ (not fetched in detail).
- Download format, fields, FY coverage: UNVERIFIED. Recall (not verified): query by employer/FY/NAICS/state with CSV export, FY2009 onward, columns for initial/continuing approvals and denials. Verify manually.

### E-Verify employer list
Source: https://www.e-verify.gov/e-verify-employer-search
- Search tool only; no bulk download mentioned. Fields: employer name, DBA, account status, enrollment date, termination date, workforce size (if >=5), hiring site count and states. Page says last updated March 31, 2024 and tool is being migrated for more timely updates. Treat as weak, optional signal; do not scrape without checking terms (UNVERIFIED).

### UK Register of Licensed Sponsors: Workers
Source: https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers
- CSV on assets.publishing.service.gov.uk, e.g. https://assets.publishing.service.gov.uk/media/6b0ea11c7d0626d474c31123/SP_-_Worker_and_Temporary_Worker_Web_Register_-_2026-12-01.csv . Media ID changes each release; filename ends with YYYY-MM-DD. Always resolve the current link from the publication page (or GOV.UK Content API).
- Page last updated 1 Dec 2026; update history shows updates on most weekdays (no formal schedule stated).
- Page says register includes worker category/route and sponsor rating. Column names not on the page; commonly Organisation Name, Town/City, County, Type & Rating, Route (UNVERIFIED, inspect header).

### Canada LMIA Positive Employers (ESDC)
Source: https://open.canada.ca/data/en/dataset/90fed587-1364-4f33-a9ee-208181dc0b97
- Quarterly updates; resources 2014 through 2026 Q2; licence Open Government Licence - Canada. 2014-2020 Q3 mostly CSV; 2020 Q4 onward XLSX/XLS; EN and FR files.
- Example: https://open.canada.ca/data/dataset/90fed587-1364-4f33-a9ee-208181dc0b97/resource/2b94f80d-fa27-4d2e-9b90-6f67fe69bf50/download/tfwp_2026q2_pos_en.xlsx
- Grouped by stream, NOC (2011 or 2021), business location. Column names not listed on page: UNVERIFIED. Note LMIA lists employers approved, not necessarily currently hiring.

### Australia
- No public named list of approved sponsors found. Home Affairs Temporary Resident (Skilled) report publishes only aggregates (by sponsor industry, sector, salary; rounded, small counts masked): https://www.homeaffairs.gov.au/research-and-stats/files/temp-res-skilled-report-31-dec-2025.pdf
- A list of >1,000 accredited sponsors (agreements active as of 11 Jan 2024) was released via FOI (ref FA 24/01/00298) per a news report (https://www.legit.ng/people/1740522-australia-lists-1000-sponsors-approved-bring-foreign-workers-country/, secondary source, UNVERIFIED); also see https://righttoknow.org.au/request/list_of_all_accredited_australia . Stale; use as a weak seed only.
- Thresholds from 1 July 2026 (Baker McKenzie, https://www.bakermckenzie.com/en/insight/publications/2026/03/australia-skilled-visa-income-threshold-indexation-2026-27): Subclass 482 Skills in Demand, Core Skills (CSIT) AUD 79,499 (was 76,515); Specialist Skills (SSIT) AUD 146,717 (was 141,210); Subclass 494 AUD 79,499. TSMIT figure not confirmed (name superseded by CSIT/SSIT; UNVERIFIED).

## B. US rules relevant to F-1 OPT / H-1B (verify before relying)

1. $100,000 H-1B payment. Proclamation 10973 (Sept 2025); USCIS guidance applies to new petitions filed after Sept 21, 2025 for beneficiaries outside the US (or where in-US change/amend/extend is denied and consular processing is used). Approved in-US change of status, amendments, extensions (including change of employer) exempt (https://www.bu.edu/isso/2025/10/20/uscis-publishes-additional-guidance-regarding-100000-h-1b-fee/). Proof via pay.gov or national-interest exception.
   - D. Mass. (California v. Mullin) vacated implementing policies June 8, 2026; First Circuit denied stay July 24, 2026.
   - Proclamation 11069 (91 FR 60497, Sept 23, 2026) extends through Sept 21, 2027.
   - N.D. Cal. (Global Nurse Force v. Trump, No. 4:25-cv-08454-HSG) Sept 30, 2026 vacated implementing policies under both proclamations (APA; proclamations themselves not enjoined). Government appealed to Ninth Circuit Oct 9, 2026 and sought a stay; status after mid-Oct UNVERIFIED. Source: https://www.samperlaw.com/insights/immigration-updates/h1b-100000-fee-second-court-blocks-extension ; https://www.forbes.com/sites/stuartanderson/2026/10/01/judge-strikes-down-latest-version-of-100000-h-1b-immigration-fee/ . Other sources (SHRM, Klasko) not fetched.
   - Relevance to ATLAS: F-1 in-US change of status is generally exempt, so the fee mostly hits roles requiring consular processing; do not hard-filter employers by it.
2. Wage-weighted H-1B selection. Final rule published Dec 29, 2025 (90 FR, https://www.govinfo.gov/content/pkg/FR-2025-12-29/html/2025-23853.htm), effective Feb 27, 2026; applied to FY2027 cap registration (Mar 4-19, 2026). Entries by OEWS wage level: IV=4, III=3, II=2, I=1. Source: https://www.gtlaw.com/ar/insights/2026/2/uscis-finalizes-wage-weighted-h-1b-cap-selection-rule-effective-feb-27-2026 . Implication: entry-level (Level I) roles have the lowest odds; surface LCA wage level as a feature. Rules for FY2028 registration (spring 2027): UNVERIFIED.
3. F-1 duration of status replaced. Final rule 91 FR 44,976 (July 17, 2026), effective Sept 15, 2026: fixed admission up to program end date plus 30 days, max 4 years; extension via I-539. OPT/STEM OPT not eliminated, but OPT may require I-765 plus I-539 with work not starting until both approved; STEM OPT keeps 180-day automatic EAD extension; transition relief for students who file I-765 by March 18, 2027 (travel can end relief). Source: https://www.morganlewis.com/pubs/2026/07/new-f-1-rule-could-delay-opt-hiring-and-interrupt-employment ; https://www.federalregister.gov/documents/2026/07/17/2026-14439 . Single-law-firm summary; confirm with school DSO.
4. Not researched / UNVERIFIED: E-Verify requirement for STEM OPT employers, any 2026 proposal to cut or end OPT, H-1B prevailing wage rule changes, FY2028 registration dates.
