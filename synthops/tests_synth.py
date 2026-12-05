import os, tempfile
import numpy as np, pandas as pd
from panel import *
from tracker import Tracker
import qa

def test_quotas_and_constraints():
    df = generate_panel(1)
    assert len(df) == 28 and df.agent_id.is_unique
    assert df.role.value_counts().to_dict() == ROLE_QUOTAS
    assert df.tier.value_counts().to_dict() == {t[0]: t[3] for t in TIERS}
    assert (df.age - df.years_experience >= 18).all()
    assert df.years_experience.between(2, 30).all() and df.synthetic.all()

def test_gender_by_role():
    g = pd.concat([generate_panel(s) for s in range(60)])
    share = g.groupby("role").gender.apply(lambda x: (x == "woman").mean())
    for r, p in WOMEN_SHARE.items():
        assert abs(share[r] - p) < 0.06, (r, share[r])

def test_determinism_and_variation():
    assert panel_hash(generate_panel(5)) == panel_hash(generate_panel(5))
    assert panel_hash(generate_panel(5)) != panel_hash(generate_panel(6))

def test_trait_correlations():
    Z = sample_traits(np.random.default_rng(0), 40000)
    C = np.corrcoef(Z.T); i, j = VARS.index("experience"), VARS.index("tacit")
    assert abs(C[i, j] - 0.5) < 0.02
    assert abs(C[VARS.index("trust_prop"), VARS.index("need_autonomy")] + 0.3) < 0.02

def test_counterbalance():
    for seed in range(5):
        o, s = counterbalance(28, seed)
        c = pd.Series(["-".join(x) for x in o]).value_counts()
        assert sorted(c.values) == [4, 4, 5, 5, 5, 5] and len(c) == 6
        cell = pd.Series([(r, st) for ordr, sp in zip(o, s) for r, st in zip(ordr, sp)]).value_counts()
        assert cell.max() - cell.min() <= 4 and len(cell) == 9        # each regime meets each set
        pos = pd.Series([ordr.index("C") for ordr in o]).value_counts()
        assert pos.min() >= 7                                         # C appears in every position

def test_tracker():
    p = generate_panel(2).iloc[0]
    t = Tracker(p.to_dict()); prev = 0
    for _ in range(7):
        s = t.step(4, 0, False); assert s.fatigue >= prev; prev = s.fatigue
    peak = t.s.fatigue; t.step(4, 0, False)                            # epoch 8
    t.step(4, 0, False); assert t.s.fatigue < peak                    # new day rests
    a = Tracker(p.to_dict()); b = Tracker(p.to_dict())
    a.step(2, 0, False, True); b.step(2, 0, False, False)
    assert b.s.trust < a.s.trust
    assert t.noise_multiplier() > 1 and not any(ch.isdigit() for ch in t.describe())

def test_qa():
    rng = np.random.default_rng(0)
    rounded = (rng.integers(0, 21, 500) * 5); free = rng.integers(0, 101, 500)
    assert qa.heaping_index(rounded) > 4 and qa.heaping_index(free) < 1.5
    wide = 10 ** rng.uniform(0, 4, 5000)
    assert qa.benford_first_digit(wide) > 0.01 and qa.benford_first_digit(rng.uniform(40, 90, 500)) is None
    df = pd.DataFrame({"g": [1, 1, 2, 2], "a": [3, 3, 4, 5], "b": [3, 3, 4, 5]})
    assert qa.straightlining(df, ["a", "b"], "g")
    pan = generate_panel(3); beh = pd.DataFrame({"agent_id": pan.agent_id, "hit": pan.d_floor + rng.normal(0, .05, 28)})
    assert qa.trait_fidelity(pan, beh, [("d_floor", "hit", 1)]).ok.all()

def test_io_roundtrip():
    df = generate_panel(4)
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "panel.csv"); write_panel(df, f, {"seed": 4})
        assert open(f).readline().startswith("# {") and "SYNTHETIC" in open(f).read(400)
        back = read_panel(f); assert back.synthetic.all() and len(back) == 28

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
