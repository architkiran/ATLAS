from atlas.budget.manager import BudgetManager, Mode


def mk(used):
    b = BudgetManager(); b.add("actions_min", 2000, "min", used); return b
def test_modes():
    assert mk(0).mode() == Mode.NORMAL and mk(1500).mode() == Mode.CONSERVE
    assert mk(1800).mode() == Mode.CRITICAL and mk(2000).mode() == Mode.HALT
def test_degradation_order():
    b = mk(1500)
    assert b.allows("core") and b.allows("refresh") and not b.allows("expansion")
    assert not mk(1800).allows("refresh") and mk(1800).allows("core")
    assert not mk(2000).allows("core")
def test_estimate_respects_reserve():
    b = mk(1700); assert not b.allows("refresh", {"actions_min": 200}) 
