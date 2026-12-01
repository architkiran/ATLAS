# ADR 0002: Autonomous tenant discovery from open sources

Status: accepted (2026-12-01)

Decision: Discovery parses URLs from (a) public GitHub job lists (SimplifyJobs, speedyapply), (b) links found inside
vacancy descriptions, and later (c) official sponsor registers and user-submitted URLs. `discovery/detect.py` maps any URL
to (platform, tenant). Candidates enter the frontier; a source becomes `active` only after a real probe of the employer's
own public endpoint succeeds.

Constraints: the lists carry no license file. ATLAS therefore uses them only as a pointer to which employer uses which ATS
tenant (a fact). It does not store or republish their curated titles, notes or sponsorship labels. All job content comes
from the employer's own endpoint. Seed failures are logged, never fatal.

Measured on 2026-12-01: one seed file yielded 2,817 distinct tenants across 7 platforms.
