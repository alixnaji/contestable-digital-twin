"""
ccsim.experiment -- engine for the controlled human-participant experiment (P / M / C decision rights).

Design
  Within-subject, three blocks per participant (one per condition), order counterbalanced (6 permutations),
  scenario sets rotated independently of condition (3 matched seed sets). Each block is an interactive,
  compressed run of the validated simulator with a maintenance decision at every decision epoch and one
  pre-scheduled disruption.
  Information shown
     P: twin health estimate + twin directive + floor cue.   Participant can only CONFIRM the directive.
     C: same display.  Participant may ACCEPT or CONTEST (reason + twin re-evaluation + consequence preview) and confirms.
     M: floor cue + counters only (no twin output).          Participant decides alone.
  The hidden true health is logged for scoring and for estimating operator parameters; it is never displayed.
A web/Qualtrics/jsPsych front end only has to call view() / preview() / submit(); this module holds all logic.
"""
from __future__ import annotations
import itertools, math
from dataclasses import replace, asdict
from typing import Dict, List, Optional
import numpy as np, pandas as pd
from scipy import optimize, stats
from .model import LineSim, LineParams, TwinParams, OperatorParams, Disruption

CONDITIONS = ("P", "M", "C")
ORDERS = list(itertools.permutations(CONDITIONS))   # 6 orders


def assign(n_participants: int, seed: int = 11) -> pd.DataFrame:
    """Balanced condition order (6 permutations) x rotation of 3 matched scenario sets."""
    rng = np.random.default_rng(seed); rows = []
    ids = rng.permutation(n_participants)
    for k, pid in enumerate(ids):
        order = ORDERS[k % 6]; shift = (k // 6) % 3
        for b, cond in enumerate(order):
            rows.append(dict(participant=int(pid), block=b, condition=cond, scenario_set=(b + shift) % 3))
    return pd.DataFrame(rows).sort_values(["participant", "block"]).reset_index(drop=True)


class HumanSession:
    def __init__(self, participant: int, condition: str, scenario_set: int, lp: LineParams, tw: TwinParams = TwinParams(),
                 op: OperatorParams = OperatorParams(), disruption_kind: str = "regime", days: int = 4,
                 epoch_min: float = 180.0, base_seed: int = 31000):
        assert condition in CONDITIONS
        self.pid, self.cond, self.set, self.op, self.tw = participant, condition, scenario_set, op, tw
        dis = Disruption(kind=disruption_kind, t_start_min=(days / 2) * 1440.0, duration_min=1440.0 if disruption_kind == "regime" else 480.0)
        self.sim = LineSim(lp, "H", tw=tw, op=op, seed=base_seed + scenario_set, horizon_min=days * 1440.0,
                           disruption=dis, decide_every_min=epoch_min)
        self.trials: List[dict] = []; self.epoch = 0; self.done = False

    # ---- what the participant sees
    def start(self):
        self.done = not self.sim.advance(); return None if self.done else self.view()

    def view(self) -> dict:
        st = []
        for o in self.sim.observation():
            v = dict(station=o["station"], state=o["state"], pieces_since_pm=o["pieces_since_pm"], floor_cue=o["floor_cue"],
                     buffer_in=o["buffer_in"], actionable=o["actionable"])
            if self.cond in ("P", "C"):
                v.update(twin_health_est=o["twin_health_est"], twin_recommends_pm=o["twin_recommends_pm"])
            st.append(v)
        return dict(condition=self.cond, t_min=self.sim.t, day=self.sim.t / 1440.0, stations=st,
                    allowed=dict(confirm_only=self.cond == "P", contest=self.cond == "C", free=self.cond == "M"))

    def preview(self, station: int, proposed_pm: bool) -> dict:
        """Condition C: twin re-evaluation with the operator's information + consequence preview."""
        assert self.cond == "C"
        o = self.sim.observation()[station]; tw = self.tw
        wt, wc = 1 / tw.sigma_fuse ** 2, 1 / self.op.sigma_cue ** 2
        h_f = (wt * o["twin_health_est"] + wc * o["floor_cue"]) / (wt + wc)
        life = self.sim.lp.mean_life_pieces
        return dict(twin_before=o["twin_health_est"], twin_after=round(h_f, 3), twin_after_recommends_pm=bool(h_f >= tw.theta),
                    est_pieces_to_failure=int(max(0.0, (1 - h_f)) * life),
                    pm_cost_min=self.sim.lp.pm_mean_min, failure_cost_min=self.sim.lp.repair_mean_min)

    def submit(self, decisions: Dict[int, dict]) -> Optional[dict]:
        """decisions[station] = {'pm': bool, 'contest': bool, 'reason': str, 'rt_s': float}. Returns next view or None."""
        obs = {o["station"]: o for o in self.sim.observation()}; apply = {}
        for i, o in obs.items():
            if not o["actionable"]:
                continue
            d = decisions.get(i, {"pm": False}); pm, contest = bool(d.get("pm", False)), bool(d.get("contest", False))
            if self.cond == "P":
                pm, contest = o["twin_recommends_pm"], False          # prescriptive: directive is executed
            if self.cond == "M":
                contest = False
            if self.cond == "C":
                contest = contest and (pm != o["twin_recommends_pm"])  # a contest is a deviation from the recommendation
            delay = {"P": 0.0, "M": self.op.delay_manual_min if pm else 0.0, "C": self.op.delay_contest_min if contest else 0.0}[self.cond]
            apply[i] = dict(pm=pm, delay_min=delay)
            self.trials.append(dict(participant=self.pid, condition=self.cond, scenario_set=self.set, epoch=self.epoch,
                                    station=i, t_min=self.sim.t, true_h=o["true_h"], twin_est=o["twin_health_est"],
                                    twin_rec=o["twin_recommends_pm"], floor_cue=o["floor_cue"], pieces_since_pm=o["pieces_since_pm"],
                                    action_pm=pm, contested=contest, reason=d.get("reason", ""), rt_s=float(d.get("rt_s", np.nan)),
                                    correct=(pm == (o["true_h"] >= self.sim.h_star))))
        self.sim.apply_decisions(apply); self.epoch += 1
        self.done = not self.sim.advance()
        return None if self.done else self.view()

    def results(self) -> dict:
        r = self.sim.result(); r["trials"] = pd.DataFrame(self.trials); return r


# --------------------------------------------------------------------------- operator-parameter estimation
def fit_probit_h(h: np.ndarray, act: np.ndarray):
    """P(PM | true health h) = Phi((h - thr) / sigma). Returns (thr, sigma): maps to cue_threshold / sigma_cue."""
    h, act = np.asarray(h, float), np.asarray(act, float)
    def nll(p):
        z = (h - p[0]) / math.exp(p[1]); pr = np.clip(stats.norm.cdf(z), 1e-9, 1 - 1e-9)
        return -np.sum(act * np.log(pr) + (1 - act) * np.log(1 - pr))
    res = optimize.minimize(nll, [0.7, math.log(0.2)], method="Nelder-Mead")
    return float(res.x[0]), float(np.clip(math.exp(res.x[1]), 0.03, 0.8))


def estimate_operator_params(trials: pd.DataFrame, blocks: Optional[pd.DataFrame] = None, base: OperatorParams = OperatorParams()) -> dict:
    """Per-participant estimates from M (cue_threshold, sigma_cue), C (contest propensity, accuracy of contests) and,
    if per-block raw-TLX is supplied (columns participant, condition, tlx 0-100), workload sensitivity gamma_w."""
    per = []
    for pid, g in trials.groupby("participant"):
        m = g[g.condition == "M"]; c = g[g.condition == "C"]; row = dict(participant=pid)
        if len(m) >= 20 and 0 < m.action_pm.mean() < 1:
            row["cue_threshold"], row["sigma_cue"] = fit_probit_h(m.true_h, m.action_pm)
        if len(c) >= 20:
            thr = row.get("cue_threshold", base.cue_threshold)
            disagree = (c.floor_cue >= thr) != c.twin_rec
            row["contest_propensity"] = float(c[disagree].contested.mean()) if disagree.sum() >= 5 else np.nan
            ct = c[c.contested]
            row["n_contests"] = int(len(ct))
            row["contest_accuracy"] = float(ct.correct.mean()) if len(ct) else np.nan
            row["twin_accuracy_on_contested"] = float((ct.twin_rec == (ct.true_h >= 0.85)).mean()) if len(ct) else np.nan
        per.append(row)
    est = pd.DataFrame(per)
    out = dict(per_participant=est, summary=est.drop(columns="participant").median(numeric_only=True).to_dict())
    if blocks is not None and "tlx" in blocks:
        sig = []
        for (pid, cond), g in trials.groupby(["participant", "condition"]):
            if cond == "P" or len(g) < 20 or not (0 < g.action_pm.mean() < 1): continue
            sig.append(dict(participant=pid, condition=cond, sigma=fit_probit_h(g.true_h, g.action_pm)[1]))
        d = pd.DataFrame(sig).merge(blocks, on=["participant", "condition"])
        if len(d) >= 10:
            sl, ic, *_ = stats.linregress(d.tlx / 100.0, d.sigma); out["gamma_w"] = float(sl / ic) if ic > 0 else np.nan
    return out


def operator_params_from_estimates(est: pd.DataFrame, base: OperatorParams = OperatorParams(), n: int = 200, seed: int = 5) -> List[OperatorParams]:
    """Bootstrap a population of OperatorParams (heterogeneity + uncertainty) for use in ccsim.scenarios."""
    rng = np.random.default_rng(seed); pop = []; cols = [c for c in ("cue_threshold", "sigma_cue", "contest_propensity") if c in est]
    e = est.dropna(subset=cols) if cols else est
    for _ in range(n):
        row = e.iloc[rng.integers(len(e))] if len(e) else {}
        pop.append(replace(base, **{c: float(row[c]) for c in cols}))
    return pop
