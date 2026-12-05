"""
ccsim.model -- discrete-event model of a serial production line under three decision regimes.

  P  Prescriptive : the digital twin decides maintenance; the operator cannot intervene.
  M  Manual       : the operator decides alone (calendar rule + floor observations); no twin.
  C  Contestable  : the twin recommends; the operator may contest (structured), the twin
                    re-evaluates with the operator's information, the operator confirms.
  AS_IS           : replication policy used ONLY to validate the model against real data.
  H               : human-in-the-loop (decisions supplied externally; used by ccsim.experiment).

IMPORTANT: every operator/twin parameter below is an ASSUMPTION until it is replaced by a
value calibrated from real data (LineParams) or estimated from the participant experiment
(OperatorParams). Outputs obtained with default values are code checks, not findings.

Time unit: minutes. Energy: kWh of the *monitored electrical load* (see calibrate.py).
"""
from __future__ import annotations
import heapq, math, random
from collections import deque
from dataclasses import dataclass, field, asdict, replace
from typing import Dict, List, Optional, Tuple

import numpy as np

IDLE, RUN, DOWN, PM = 0, 1, 2, 3
(E_COMPLETE, E_FAIL, E_REPAIR_DONE, E_PM_DONE, E_DECIDE, E_PM_REQ,
 E_DIS_START, E_OUTAGE_END, E_SAMPLE, E_END) = range(10)


# --------------------------------------------------------------------------- parameters
@dataclass
class LineParams:
    """Physical line. Calibrated from real data in ccsim.calibrate (defaults = placeholders)."""
    n_stations: int = 4
    buffer_cap: int = 5
    station_speed: Tuple[float, ...] = (1.0, 0.95, 1.05, 0.9)  # cycle-time multipliers (cyclic)
    # (probability, mean cycle min, cycle CV, wear factor, power factor)
    product_mix: Tuple[Tuple[float, float, float, float, float], ...] = (
        (0.5, 3.0, 0.15, 1.00, 1.00),
        (0.3, 3.6, 0.15, 1.10, 1.05),
        (0.2, 4.4, 0.20, 1.30, 1.15))
    weibull_shape: float = 2.2          # wear-out failure process
    mean_life_pieces: float = 600.0     # mean life in nominal wear units (~pieces)
    wear_noise_cv: float = 0.25
    repair_mean_min: float = 180.0
    repair_cv: float = 0.6
    pm_mean_min: float = 35.0
    pm_cv: float = 0.3
    scrap_base: float = 0.004
    scrap_wear: float = 0.03            # extra scrap probability at h = 1 (scaled by h^2)
    p_run_kw: float = 7.5
    p_idle_kw: float = 2.0
    p_down_kw: float = 0.8
    p_pm_kw: float = 1.5
    demand_per_day: float = 350.0
    pm_embodied_kwh: float = 6.0        # PLACEHOLDER: embodied energy of spares/consumables per PM (from LCA / maintenance records)
    repair_embodied_kwh: float = 25.0   # PLACEHOLDER: same, per corrective repair


@dataclass
class TwinParams:
    theta: float = 0.80        # PM trigger on estimated health fraction
    sigma_raw: float = 0.25    # raw prognostic noise per update
    ewma_alpha: float = 0.4
    bias: float = 0.08         # baseline fractional under-estimation of health (model error)
    sigma_fuse: float = 0.15   # effective twin s.d. used when a contest re-evaluates
    fuse_inflate_k: float = 0.0   # >0: DEPLOYABLE drift hedge - widen twin s.d. by (1 + k*|cue - twin_est|) when fusing
    fuse_drift_mult: float = 1.0  # >1: ORACLE upper bound - twin s.d. x mult while a regime shift (incl. recal lag) is active


@dataclass
class OperatorParams:
    sigma_cue: float = 0.18          # s.d. of floor-cue noise (SDT sensitivity; lower = better)
    cue_threshold: float = 0.70      # criterion for flagging "abnormal"
    contest_propensity: float = 0.70 # P(contest | operator and twin disagree)
    contest_hold_min: float = 120.0  # contested decision persists without re-review
    delay_manual_min: float = 12.0   # M: time from cue to PM request
    delay_contest_min: float = 8.0   # C: review time per contest
    fixed_pm_interval_frac: float = 0.70  # M: calendar PM after this fraction of mean life
    w_monitor_P: float = 0.001       # workload increments per station-epoch
    w_check_M: float = 0.012
    w_review_C: float = 0.004
    w_contest: float = 0.06
    tau_w_min: float = 180.0         # workload decay time constant
    gamma_w: float = 1.0             # cue noise inflation: sigma*(1+gamma*W)
    eta_w: float = 1.0               # delay inflation:    delay*(1+eta*W)
    cue_placebo: bool = False        # True: cue independent of latent wear h (placebo control)
    unilateral_override: bool = False  # True: human contest overrides twin directly (w_c = 1.0)


@dataclass
class Disruption:
    kind: str = "none"               # 'none' | 'outage' | 'regime'
    t_start_min: float = 5 * 1440.0
    duration_min: float = 480.0
    stations: Tuple[int, ...] = (1,)
    wear_mult: float = 2.0           # regime: wear-rate multiplier on affected stations
    twin_bias_extra: float = 0.35    # regime: extra twin under-estimation (model mismatch)
    twin_recal_lag_min: float = 720.0


class _Station:
    __slots__ = ("state", "since", "energy", "mins", "wear", "thr", "since_pm", "twin_est",
                 "holding", "cur_type", "cur_inc", "run_pf", "op_id", "pm_pending",
                 "req_scheduled", "override_until", "override_action", "outage_until",
                 "outage_down", "n_fail", "n_pm")

    def __init__(self):
        self.state = IDLE; self.since = 0.0; self.energy = 0.0; self.mins = [0.0] * 4
        self.wear = 0.0; self.thr = 1.0; self.since_pm = 0; self.twin_est = 0.0
        self.holding = None; self.cur_type = 0; self.cur_inc = 0.0; self.run_pf = 1.0
        self.op_id = 0; self.pm_pending = False; self.req_scheduled = False
        self.override_until = -1.0; self.override_action = False
        self.outage_until = -1.0; self.outage_down = False; self.n_fail = 0; self.n_pm = 0


def _lognorm(rng: random.Random, mean: float, cv: float) -> float:
    if cv <= 0:
        return mean
    s2 = math.log(1.0 + cv * cv)
    return rng.lognormvariate(math.log(mean) - 0.5 * s2, math.sqrt(s2))


# --------------------------------------------------------------------------- simulator
class LineSim:
    def __init__(self, lp: LineParams, policy: str = "P", tw: Optional[TwinParams] = None,
                 op: Optional[OperatorParams] = None, seed: int = 0,
                 horizon_min: float = 14 * 1440.0, disruption: Optional[Disruption] = None,
                 decide_every_min: float = 30.0, asis_pm_interval_pieces: Optional[int] = None,
                 h_star: float = 0.85):
        assert policy in ("P", "M", "C", "AS_IS", "H")
        self.lp, self.policy = lp, policy
        self.tw, self.op = tw or TwinParams(), op or OperatorParams()
        self.dis = disruption or Disruption("none")
        self.K, self.H, self.dt_dec = lp.n_stations, float(horizon_min), decide_every_min
        self.asis_n, self.h_star = asis_pm_interval_pieces, h_star
        self.fixed_pm_pieces = self.op.fixed_pm_interval_frac * lp.mean_life_pieces
        self.rng_proc = random.Random(f"{seed}/proc")
        self.rng_obs = random.Random(f"{seed}/obs")
        self.rng_op = random.Random(f"{seed}/op")
        self.rng_st = [random.Random(f"{seed}/st{i}") for i in range(self.K)]
        mix = lp.product_mix
        self._cum = np.cumsum([m[0] for m in mix]) / sum(m[0] for m in mix)
        self._w_scale = lp.mean_life_pieces / math.gamma(1.0 + 1.0 / lp.weibull_shape)
        self.st = [_Station() for _ in range(self.K)]
        for i, s in enumerate(self.st):
            s.thr = self.rng_st[i].weibullvariate(self._w_scale, lp.weibull_shape)
        self.buf = [deque() for _ in range(self.K + 1)]
        self.heap: list = []; self._seq = 0; self.t = 0.0
        self.good = self.scrap = self.n_fail = self.released = 0
        self.fail_log: List[Tuple[float, float, int]] = []   # (t, repair duration, station)
        self.h_at_pm: List[float] = []
        self.W = 0.0; self._W_t = 0.0; self.op_minutes = 0.0; self.n_epochs = 0; self.n_overload = 0
        self.dec = dict(hit=0, fa=0, miss=0, cr=0)
        self.n_contest = self.contest_helpful = self.contest_harmful = self.contest_changed = 0
        self.hourly: List[Tuple[int, int, int, int, float, float]] = []
        self.awaiting = False; self._started = False; self.finished = False
        self.cue_now: List[float] = [0.0] * self.K

    # ---- utilities
    def _push(self, t, kind, i=-1, tag=0):
        self._seq += 1
        heapq.heappush(self.heap, (t, self._seq, kind, i, tag))

    def _draw_type(self) -> int:
        return int(np.searchsorted(self._cum, self.rng_proc.random(), side="right").clip(0, len(self._cum) - 1))

    def _power(self, s: _Station) -> float:
        lp = self.lp
        return (lp.p_idle_kw, lp.p_run_kw * s.run_pf, lp.p_down_kw, lp.p_pm_kw)[s.state]

    def _set_state(self, i, new, t):
        s = self.st[i]; dt = t - s.since
        if dt > 0:
            s.energy += self._power(s) * dt / 60.0; s.mins[s.state] += dt
        s.state, s.since = new, t

    def _h(self, i) -> float:
        s = self.st[i]
        return min(1.0, s.wear / s.thr) if s.state in (IDLE, RUN) else 0.0

    def _regime_active(self, i, t, extra_lag=0.0) -> bool:
        d = self.dis
        return (d.kind == "regime" and i in d.stations and
                d.t_start_min <= t < d.t_start_min + d.duration_min + extra_lag)

    def _w_decay(self, t):
        self.W *= math.exp(-(t - self._W_t) / self.op.tau_w_min); self._W_t = t

    def _w_add(self, x):
        self.W = min(1.0, self.W + x)

    def _sigma_cue(self):
        return self.op.sigma_cue * (1.0 + self.op.gamma_w * self.W)

    def _count(self, act: bool, h: float):
        pos = h >= self.h_star
        key = ("hit" if act else "miss") if pos else ("fa" if act else "cr")
        self.dec[key] += 1

    # ---- station logic
    def _try_start(self, i, t):
        s = self.st[i]
        if s.state != IDLE or s.holding is not None:
            return
        if s.pm_pending:
            self._start_pm(i, t); return
        if i == 0:
            ptype = self._draw_type(); self.released += 1
        else:
            if not self.buf[i]:
                return
            ptype = self.buf[i].popleft()
        self._start_proc(i, t, ptype)
        if i > 0:
            self._unblock(i - 1, t)

    def _unblock(self, j, t):
        s = self.st[j]
        if s.holding is not None and len(self.buf[j + 1]) < self.lp.buffer_cap:
            self.buf[j + 1].append(s.holding); s.holding = None
            self._try_start(j + 1, t); self._try_start(j, t)

    def _start_proc(self, i, t, ptype):
        lp, s, rng = self.lp, self.st[i], self.rng_st[i]
        _, cmean, ccv, wf, pf = lp.product_mix[ptype]
        ct = _lognorm(rng, cmean * lp.station_speed[i % len(lp.station_speed)], ccv)
        rm = self.dis.wear_mult if self._regime_active(i, t) else 1.0
        inc = wf * rm * _lognorm(rng, 1.0, lp.wear_noise_cv)
        s.cur_type, s.cur_inc, s.run_pf = ptype, inc, pf
        s.op_id += 1
        self._set_state(i, RUN, t)
        if s.wear + inc >= s.thr:
            self._push(t + rng.random() * ct, E_FAIL, i, s.op_id)
        else:
            self._push(t + ct, E_COMPLETE, i, s.op_id)

    def _start_pm(self, i, t):
        s, lp = self.st[i], self.lp
        s.pm_pending = False; s.n_pm += 1; s.op_id += 1
        self.h_at_pm.append(self._h(i))
        self._set_state(i, PM, t)
        self._push(t + _lognorm(self.rng_st[i], lp.pm_mean_min, lp.pm_cv), E_PM_DONE, i, s.op_id)

    def _renew(self, i, t):
        s = self.st[i]
        s.wear = 0.0; s.since_pm = 0; s.twin_est = 0.0; s.pm_pending = False
        s.override_until = -1.0   # a contested decision never outlives the renewal it concerned
        s.thr = self.rng_st[i].weibullvariate(self._w_scale, self.lp.weibull_shape)
        self._set_state(i, IDLE, t); self._try_start(i, t)

    def _request_pm(self, i, t):
        s = self.st[i]
        if s.pm_pending or s.state in (DOWN, PM):
            return
        s.pm_pending = True
        if s.state == IDLE:
            self._try_start(i, t)

    # ---- event handlers
    def _on_complete(self, i, t, tag):
        s = self.st[i]
        if tag != s.op_id or s.state != RUN:
            return
        s.wear += s.cur_inc; s.since_pm += 1
        h = min(1.0, s.wear / s.thr)
        self._set_state(i, IDLE, t)
        if self.rng_st[i].random() < self.lp.scrap_base + self.lp.scrap_wear * h * h:
            self.scrap += 1; self._try_start(i, t); return
        if i == self.K - 1:
            self.good += 1; self._try_start(i, t); return
        nxt = self.buf[i + 1]
        if len(nxt) < self.lp.buffer_cap:
            nxt.append(s.cur_type); self._try_start(i + 1, t); self._try_start(i, t)
        else:
            s.holding = s.cur_type

    def _on_fail(self, i, t, tag):
        s = self.st[i]
        if tag != s.op_id or s.state != RUN:
            return
        self.scrap += 1; self.n_fail += 1; s.n_fail += 1
        dur = _lognorm(self.rng_st[i], self.lp.repair_mean_min, self.lp.repair_cv)
        self.fail_log.append((t, dur, i))
        s.op_id += 1; self._set_state(i, DOWN, t)
        self._push(t + dur, E_REPAIR_DONE, i, s.op_id)

    def _on_done(self, i, t, tag, kind):
        s = self.st[i]
        want = DOWN if kind == E_REPAIR_DONE else PM
        if tag != s.op_id or s.state != want:
            return
        if t < s.outage_until:
            self._push(s.outage_until, kind, i, tag); return
        self._renew(i, t)

    def _on_dis_start(self, t):
        d = self.dis
        if d.kind != "outage":
            return
        for j in d.stations:
            s = self.st[j]; s.outage_until = t + d.duration_min
            if s.state == RUN:
                s.op_id += 1; self.scrap += 1
                self._set_state(j, DOWN, t); s.outage_down = True
                self._push(s.outage_until, E_OUTAGE_END, j)
            elif s.state == IDLE:
                self._set_state(j, DOWN, t); s.outage_down = True
                self._push(s.outage_until, E_OUTAGE_END, j)

    def _on_outage_end(self, j, t):
        s = self.st[j]
        if s.outage_down and s.state == DOWN:
            s.outage_down = False; self._set_state(j, IDLE, t); self._try_start(j, t)

    def _update_twin(self, i, t):
        s, tw = self.st[i], self.tw
        if s.state not in (IDLE, RUN):
            return
        b = tw.bias
        if self._regime_active(i, t, self.dis.twin_recal_lag_min):
            b += self.dis.twin_bias_extra
        obs = self._h(i) * (1.0 - b) + self.rng_obs.gauss(0.0, tw.sigma_raw)
        s.twin_est = tw.ewma_alpha * obs + (1.0 - tw.ewma_alpha) * s.twin_est

    # ---- decision policies
    def _apply_policy(self, i, t):
        s, op, tw = self.st[i], self.op, self.tw
        if s.state in (DOWN, PM) or s.pm_pending or s.req_scheduled:
            return
        h, pol = self._h(i), self.policy
        if pol == "AS_IS":
            if self.asis_n and s.since_pm >= self.asis_n:
                self._request_pm(i, t)
            return
        if pol == "P":
            self._w_add(op.w_monitor_P)
            act = s.twin_est >= tw.theta
            self._count(act, h)
            if act: self._request_pm(i, t)
            return
        if pol == "M":
            self._w_add(op.w_check_M)
            h_src = self.rng_op.random() if op.cue_placebo else h
            c = h_src + self.rng_op.gauss(0.0, self._sigma_cue())
            cal, cue = s.since_pm >= self.fixed_pm_pieces, c >= op.cue_threshold
            act = cal or cue
            self._count(act, h)
            if act:
                if cal:
                    self._request_pm(i, t)
                else:
                    delay = op.delay_manual_min * (1.0 + op.eta_w * self.W)
                    self.op_minutes += delay; s.req_scheduled = True
                    self._push(t + delay, E_PM_REQ, i)
            return
        if pol == "C":
            self._w_add(op.w_review_C)
            if s.override_until > t:
                act = s.override_action
            else:
                twin_rec = s.twin_est >= tw.theta
                sc = self._sigma_cue()
                h_src = self.rng_op.random() if op.cue_placebo else h
                c = h_src + self.rng_op.gauss(0.0, sc)
                cue = c >= op.cue_threshold
                act = twin_rec
                if twin_rec != cue and self.rng_op.random() < op.contest_propensity:
                    self._w_add(op.w_contest)
                    delay = op.delay_contest_min * (1.0 + op.eta_w * self.W)
                    self.op_minutes += delay
                    if op.unilateral_override:
                        act = cue
                    else:
                        sf = tw.sigma_fuse
                        if tw.fuse_inflate_k > 0.0: sf *= 1.0 + tw.fuse_inflate_k * abs(c - s.twin_est)
                        if tw.fuse_drift_mult != 1.0 and self._regime_active(i, t, self.dis.twin_recal_lag_min): sf *= tw.fuse_drift_mult
                        wt, wc = 1.0 / sf ** 2, 1.0 / sc ** 2
                        act = (wt * s.twin_est + wc * c) / (wt + wc) >= tw.theta
                    self.n_contest += 1; self.contest_changed += int(act != twin_rec)
                    truth = h >= self.h_star
                    twin_ok, new_ok = (twin_rec == truth), (act == truth)
                    self.contest_helpful += int(new_ok and not twin_ok)
                    self.contest_harmful += int(twin_ok and not new_ok)
                    s.override_until, s.override_action = t + op.contest_hold_min, act
                    self._count(act, h)
                    if act:
                        s.req_scheduled = True; self._push(t + delay, E_PM_REQ, i)
                    return
            self._count(act, h)
            if act: self._request_pm(i, t)

    def _on_decide(self, t) -> bool:
        self._w_decay(t)
        self.n_epochs += 1; self.n_overload += int(self.W >= 0.7)
        for i in range(self.K):
            self._update_twin(i, t)
        if self.policy == "H":
            self.cue_now = [self._h(i) + self.rng_op.gauss(0.0, self.op.sigma_cue) for i in range(self.K)]
            self.awaiting = True
            return True
        for i in range(self.K):
            self._apply_policy(i, t)
        self._push(t + self.dt_dec, E_DECIDE)
        return False

    def _sample(self, t):
        e = 0.0
        for s in self.st:
            e += s.energy + self._power(s) * (t - s.since) / 60.0
        self.hourly.append((self.good, self.scrap, self.n_fail, sum(s.n_pm for s in self.st), e, self.W))

    # ---- main loop
    def _init(self):
        self._started = True
        self._push(self.dt_dec, E_DECIDE); self._push(60.0, E_SAMPLE); self._push(self.H + 1e-6, E_END)
        if self.dis.kind != "none":
            self._push(self.dis.t_start_min, E_DIS_START)
        for i in range(self.K):
            self._try_start(i, 0.0)

    def advance(self) -> bool:
        """Run until the next human decision point (policy 'H') or the end. True if awaiting input."""
        if not self._started:
            self._init()
        while self.heap and not self.finished:
            t, _, kind, i, tag = heapq.heappop(self.heap)
            self.t = t
            if kind == E_COMPLETE: self._on_complete(i, t, tag)
            elif kind == E_FAIL: self._on_fail(i, t, tag)
            elif kind in (E_REPAIR_DONE, E_PM_DONE): self._on_done(i, t, tag, kind)
            elif kind == E_DECIDE:
                if self._on_decide(t): return True
            elif kind == E_PM_REQ:
                self.st[i].req_scheduled = False; self._request_pm(i, t)
            elif kind == E_DIS_START: self._on_dis_start(t)
            elif kind == E_OUTAGE_END: self._on_outage_end(i, t)
            elif kind == E_SAMPLE:
                self._sample(t)
                if t + 60.0 <= self.H: self._push(t + 60.0, E_SAMPLE)
            elif kind == E_END:
                self.finished = True
        return False

    def apply_decisions(self, decisions: Dict[int, dict]):
        """Human policy: decisions = {station: {'pm': bool, 'delay_min': float}}."""
        t = self.t
        for i, d in decisions.items():
            s = self.st[i]
            if s.state in (DOWN, PM) or s.pm_pending:
                continue
            self._count(bool(d["pm"]), self._h(i))
            if d["pm"]:
                delay = float(d.get("delay_min", 0.0)); self.op_minutes += delay
                if delay > 0:
                    s.req_scheduled = True; self._push(t + delay, E_PM_REQ, i)
                else:
                    self._request_pm(i, t)
        self.awaiting = False
        self._push(t + self.dt_dec, E_DECIDE)

    def run(self) -> dict:
        assert self.policy != "H", "use advance()/apply_decisions() for human sessions"
        self.advance()
        return self.result()

    # ---- results
    def result(self) -> dict:
        T = self.t if self.t > 0 else self.H
        for i, s in enumerate(self.st):
            self._set_state(i, s.state, self.H)
        energy = sum(s.energy for s in self.st)
        mins = np.sum([s.mins for s in self.st], axis=0)
        d = self.dec; npos, nneg = d["hit"] + d["miss"], d["fa"] + d["cr"]
        days = self.H / 1440.0
        r = dict(good=self.good, scrap=self.scrap, scrap_frac=self.scrap / max(1, self.scrap + self.good),
                 failures=self.n_fail, pm_count=sum(s.n_pm for s in self.st),
                 energy_kwh=energy, kwh_per_good=energy / max(1, self.good),
                 kwh_total_per_good=(energy + self.lp.pm_embodied_kwh * sum(s.n_pm for s in self.st)
                                     + self.lp.repair_embodied_kwh * self.n_fail) / max(1, self.good),
                 repair_h=mins[DOWN] / 60.0, pm_h=mins[PM] / 60.0, idle_h=mins[IDLE] / 60.0,
                 unmet=max(0.0, self.lp.demand_per_day * days - self.good),
                 mean_h_at_pm=float(np.mean(self.h_at_pm)) if self.h_at_pm else float("nan"),
                 W_mean=float(np.mean([h[5] for h in self.hourly])) if self.hourly else 0.0,
                 overload_share=self.n_overload / max(1, self.n_epochs),
                 op_minutes=self.op_minutes, contests=self.n_contest,
                 contest_helpful=self.contest_helpful, contest_harmful=self.contest_harmful,
                 contest_changed=self.contest_changed,
                 hit_rate=d["hit"] / npos if npos else float("nan"),
                 fa_rate=d["fa"] / nneg if nneg else float("nan"), **{f"dec_{k}": v for k, v in d.items()})
        r["series"] = np.array(self.hourly, dtype=float)  # cols: good, scrap, fails, pm, energy, W (cumulative)
        r["fail_log"] = list(self.fail_log)
        return r

    # ---- observation for human sessions
    def observation(self) -> List[dict]:
        out = []
        for i, s in enumerate(self.st):
            out.append(dict(station=i, state=("idle", "run", "down", "pm")[s.state],
                            pieces_since_pm=s.since_pm, twin_health_est=round(s.twin_est, 3),
                            twin_recommends_pm=bool(s.twin_est >= self.tw.theta),
                            floor_cue=round(self.cue_now[i], 3), true_h=round(self._h(i), 4),  # true_h is NEVER shown to participants
                            buffer_in=len(self.buf[i]) if i > 0 else None,
                            pm_pending=s.pm_pending or s.req_scheduled,
                            actionable=s.state in (IDLE, RUN) and not (s.pm_pending or s.req_scheduled)))
        return out
