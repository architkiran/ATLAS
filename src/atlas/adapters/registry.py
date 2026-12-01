from atlas.adapters.ats import Ashby, Greenhouse, Lever, Recruitee, SmartRecruiters, Workable
from atlas.adapters.base import Adapter
from atlas.adapters.workday import Workday

ADAPTERS: dict[str, type[Adapter]] = {c.platform: c for c in (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee, Workday)}
