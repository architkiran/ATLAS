# Data accuracy rules

## Posting time
- Only a source field documented as original publication (Greenhouse `first_published`, SmartRecruiters `releasedDate`,
  Recruitee `published_at`) can place a job in the verified 24h feed.
- `updated_at`, Ashby `publishedAt` ("last published"), Lever `createdAt` and Workday relative strings are bounds or
  uncertain semantics. They appear only in the "New, posting time unverified" feed.
- First observation by ATLAS is never treated as a posting time.
- A later `updated_at` is an edit. A job is labelled reposted only when a vacancy that had closed everywhere reappears.
- Date-only values (Workable) cannot prove a 24h boundary.

## Sponsorship classes
| Class | Meaning | Evidence that can produce it |
|---|---|---|
| A | Confirmed for this role | Explicit sponsorship offer in the posting |
| B | Employer sponsors, role unconfirmed | Exact normalized name match on a current official register in the job's country (UK Skilled Worker register, USCIS H-1B approvals in the last 3 fiscal years) |
| C | Historical only | Older USCIS approvals |
| D | Insufficient evidence | Nothing found, or conflicting statements (also sent to review) |
| E | Unavailable | Posting says no sponsorship, or requires citizenship or clearance |

Explicit role restrictions always override employer history. Employer evidence never yields A. Name matches are not
legal-entity verification. Visa approval is never implied.

## Experience
Required and preferred years are separated using sentence wording and section headings. Ranges use the lower bound.
Master's substitution lowers the requirement only when stated. Unknown requirements and title/body conflicts go to review
and are not auto-published.

## Known limitations (measured, not estimated)
- No labelled accuracy dataset yet; precision/recall are not yet measured. Target: >=95% precision on verified sponsorship labels.
- Name-based register matching can miss subsidiaries and trading names, and can match unrelated firms with identical names.
