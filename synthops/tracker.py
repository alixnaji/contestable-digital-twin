"""Deterministic state tracker (protocol 4). Coefficients are PLACEHOLDERS."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class OperatorState:
    epoch: int = 0
    fatigue: float = 0.0     # 0..1
    workload: float = 0.2    # 0..1
    trust: float = 0.6       # 0..1 in the twin


class Tracker:
    def __init__(self, params: dict, epochs_per_day: int = 8, trust0: float | None = None):
        self.p, self.epd = params, epochs_per_day
        self.s = OperatorState(trust=trust0 if trust0 is not None else float(params["twin_weight"]))

    def step(self, n_actions: int, n_contests: int, disruption: bool,
             twin_was_right: bool | None = None) -> OperatorState:
        s = self.s
        s.epoch += 1
        if s.epoch % self.epd == 1 and s.epoch > 1:          # new day: partial recovery
            s.fatigue *= 0.35
        inst = 0.15 + 0.08 * n_actions + 0.12 * n_contests + 0.25 * float(disruption)
        s.workload = float(np.clip(0.5 * s.workload + 0.5 * inst, 0, 1))
        s.fatigue = float(np.clip(s.fatigue + self.p["fatigue_slope"] * (1 + 0.5 * s.workload), 0, 1))
        if twin_was_right is True:
            s.trust += 0.04 * (1 - s.trust)
        elif twin_was_right is False:
            s.trust -= 0.15 * s.trust                        # errors hurt more than hits help
        s.trust = float(np.clip(s.trust, 0, 1))
        return s

    def noise_multiplier(self) -> float:
        """Inflation of decision noise from workload and fatigue (feeds the simulator's cue noise)."""
        return 1 + self.p["workload_sens"] * 4 * self.s.workload + 0.5 * self.s.fatigue

    def describe(self) -> str:
        """Plain-language state description. Deliberately contains no numbers."""
        s = self.s
        f = "fresh" if s.fatigue < .25 else "getting tired" if s.fatigue < .5 else \
            "tired" if s.fatigue < .75 else "exhausted"
        w = "light" if s.workload < .3 else "moderate" if s.workload < .6 else "heavy"
        t = "have little faith in" if s.trust < .3 else "are cautious about" if s.trust < .55 else \
            "generally rely on" if s.trust < .8 else "strongly trust"
        return f"You feel {f}. Your recent workload has been {w}. You {t} the twin's recommendations."
