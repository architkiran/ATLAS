from atlas.adapters.ats import Ashby, Greenhouse, Lever, Recruitee, SmartRecruiters, Workable
from atlas.adapters.base import Adapter
from atlas.adapters.feeds import Personio, Remotive, Teamtailor, WeWorkRemotely
from atlas.adapters.jsonld import JsonLdPage
from atlas.adapters.successfactors import SuccessFactors
from atlas.adapters.workday import Workday

ADAPTERS: dict[str, type[Adapter]] = {c.platform: c for c in (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Workday,
                                                                 Teamtailor, Personio, WeWorkRemotely, Remotive, JsonLdPage,
                                                                 SuccessFactors)}
# Boards are registered directly (they are known, not discovered). Remotive terms: <=4 requests/day, attribution required.
BOARD_SEEDS = [("weworkremotely", "remote-programming-jobs"), ("remotive", "data")]
