"""
prompts/builder.py  --  Assembles all LLM prompts for the ccsim synthetic-operator study.

Each function returns a dict with keys:
  system   : system-prompt text (sent once per session or block)
  user     : user-turn text (the actual instruction / observation for this call)
  schema   : dict describing the expected JSON output fields

The prompts contain NO hidden true health, NO latent trait values, and
NO regime-specific information beyond what the person would actually see.
Instruction text is identical across regimes except for the
regime_instruction block, so regime effects are not prompt artefacts.

Usage (conceptual, for future LLM run):
    from prompts.builder import epoch_prompt, self_report_prompt, debrief_prompt
    p = epoch_prompt(persona_card, tracker_desc, regime, observation, epoch, day)
    response_json = llm_call(p["system"], p["user"])
"""
from __future__ import annotations
import json
from typing import Any

# ─────────────────────────────────────────────────────────────────
# PERSONA CARD BUILDER
# ─────────────────────────────────────────────────────────────────

def build_persona_card(row) -> str:
    """
    Build the verbatim persona card text from a panel row.
    The card is prepended to every prompt for this agent.
    It contains ONLY structured attributes visible to the LLM.
    Latent trait values (z_*, d_floor, etc.) are NEVER included.
    """
    role_labels = {
        "line_operator": "Line / machine operator",
        "maintenance_technician": "Maintenance technician",
        "shift_supervisor": "Shift supervisor",
        "planner_reliability": "Maintenance planner / reliability engineer",
        "process_engineer": "Process engineer",
    }
    tier_labels = {
        "T1_2-5y": "early-career (2–5 years)",
        "T2_6-15y": "mid-career (6–15 years)",
        "T3_16-30y": "senior (16–30 years)",
    }
    edu_labels = {
        "vocational": "vocational training",
        "technical_degree": "technical college degree",
        "engineering_degree": "engineering degree",
    }
    shift_labels = {
        "day": "day shift",
        "two_shift": "two-shift rotation",
        "three_shift": "three-shift rotation (including nights)",
    }
    gender_pronoun = "She" if row.get("gender") == "woman" else "He"

    card = f"""=== YOUR PERSONA ===
You are a synthetic expert operator participating in a simulation study.
Stay fully in character throughout the session.

Role          : {role_labels.get(row['role'], row['role'])}
Experience    : {row['years_experience']} years in manufacturing
Career stage  : {tier_labels.get(row['tier'], row['tier'])}
Education     : {edu_labels.get(row['education'], row['education'])}
Sector        : {str(row['sector']).replace('_', ' ')}
Country       : {row['country']}
Shift pattern : {shift_labels.get(row['shift_pattern'], row['shift_pattern'])}
Age           : {row['age']}
Gender        : {row.get('gender', 'not specified')}

Background:
{gender_pronoun} has worked in manufacturing maintenance and production oversight
for {row['years_experience']} years. {gender_pronoun} understands machine degradation,
preventive maintenance (PM) scheduling, and production trade-offs from daily experience.
{gender_pronoun} is comfortable with condition-monitoring dashboards and maintenance software,
though {gender_pronoun.lower()} has {_prior_exposure(row)} prior exposure to AI-generated recommendations.

Remember: You are simulating this person's perspective. Your decisions should reflect
their background, experience level, and current mental state (described each epoch).
==================="""
    return card


def _prior_exposure(row) -> str:
    digital = row.get("z_digital", 0.0)
    if digital > 0.8:
        return "extensive"
    elif digital > 0.0:
        return "moderate"
    elif digital > -0.8:
        return "limited"
    else:
        return "minimal"


# ─────────────────────────────────────────────────────────────────
# BRIEFING PROMPT  (shown once at session start)
# ─────────────────────────────────────────────────────────────────

BRIEFING_SYSTEM = """\
You are a synthetic expert operator in a research simulation.
You will make maintenance decisions for a 4-station production line over 4 simulated days.
Respond only in valid JSON as specified. Do not add explanations outside the JSON.
"""

def briefing_prompt(persona_card: str, regime: str) -> dict:
    """
    Returns the briefing + comprehension-check prompt for a block.
    The LLM must acknowledge the instructions and answer 5 comprehension questions.
    """
    regime_brief = _regime_briefing(regime)

    user = f"""{persona_card}

=== TASK BRIEFING ===
You are about to begin one block of a maintenance-decision simulation.
The production line has 4 stations. Every 3 simulated hours you receive
an observation for each station and must decide whether to request preventive
maintenance (PM) or continue running.

{regime_brief}

Important rules:
- PM takes the station offline for about 35 minutes on average.
- An unplanned breakdown takes about 3 hours on average and scraps the current piece.
- Your goal is to keep production flowing while avoiding unnecessary PM downtime.
- You cannot see the true wear level of a station — only the signals described above.

=== COMPREHENSION CHECK ===
Please answer the following 5 questions to confirm you understand the task.
Respond in this JSON format exactly:

{{
  "understood": true,
  "q1": "What happens if a station fails without PM?",
  "q2": "How often do you make decisions?",
  "q3": "What information do you receive at each decision point?",
  "q4": "What does requesting PM involve?",
  "q5": "What is your main goal?"
}}
"""
    return {
        "system": BRIEFING_SYSTEM,
        "user": user,
        "schema": {
            "understood": "boolean — true if you have read and understood the instructions",
            "q1": "string — your answer to question 1",
            "q2": "string — your answer to question 2",
            "q3": "string — your answer to question 3",
            "q4": "string — your answer to question 4",
            "q5": "string — your answer to question 5",
        }
    }


def _regime_briefing(regime: str) -> str:
    if regime == "P":
        return """\
Decision mode — PRESCRIPTIVE (P):
The digital twin AI system will issue a directive for each station.
You MUST follow its directive. You cannot override or contest it.
Your role is to monitor and confirm that directives are executed."""

    elif regime == "M":
        return """\
Decision mode — MANUAL (M):
There is no AI system. You receive only the floor cue (a sensor reading)
and a count of pieces processed since the last PM.
You decide entirely on your own experience and judgement whether to request PM."""

    elif regime == "C":
        return """\
Decision mode — CONTESTABLE (C):
The digital twin AI system will recommend a maintenance action for each station.
You may ACCEPT the recommendation or CONTEST it.
If you contest, you provide a reason and the twin re-evaluates using your information.
You then confirm the final action. Contesting takes extra time but can correct errors."""

    return ""


# ─────────────────────────────────────────────────────────────────
# EPOCH DECISION PROMPT  (called 32× per block)
# ─────────────────────────────────────────────────────────────────

EPOCH_SYSTEM = """\
You are a synthetic expert operator making maintenance decisions in a simulation.
Respond only in valid JSON exactly matching the schema provided. No extra text.
Your decisions must be consistent with your persona and current mental state.
"""

def epoch_prompt(
    persona_card: str,
    tracker_desc: str,
    regime: str,
    observation: list[dict],
    epoch: int,
    day: int,
) -> dict:
    """
    Build the per-epoch decision prompt.

    observation: list of dicts from LineSim.observation() (filtered by regime)
    tracker_desc: plain-language state from Tracker.describe()
    """
    obs_text = _format_observation(observation, regime)
    regime_instruction = _epoch_regime_instruction(regime)
    output_schema = _epoch_output_schema(regime, observation)

    user = f"""{persona_card}

=== CURRENT STATE ===
Simulated time: Day {day + 1}, Epoch {epoch + 1} of 32
{tracker_desc}

=== STATION OBSERVATIONS ===
{obs_text}

=== YOUR TASK ===
{regime_instruction}

Respond in this exact JSON format:
{json.dumps(output_schema["example"], indent=2)}
"""
    return {
        "system": EPOCH_SYSTEM,
        "user": user,
        "schema": output_schema["schema"],
    }


def _format_observation(observation: list[dict], regime: str) -> str:
    lines = []
    for o in observation:
        i = o["station"]
        state = o["state"].upper()
        since = o["pieces_since_pm"]
        cue = o.get("floor_cue")

        if not o["actionable"]:
            lines.append(f"Station {i+1}: {state} — not actionable (already in PM/repair or pending).")
            continue

        line = f"Station {i+1}: {state} | {since} pieces since last PM"

        if regime in ("P", "C"):
            est = o.get("twin_health_est", "N/A")
            rec = o.get("twin_recommends_pm", False)
            rec_text = "→ TWIN RECOMMENDS PM" if rec else "→ twin: continue running"
            line += f" | Twin health estimate: {est:.2f} | {rec_text}"
            if cue is not None:
                line += f" | Floor cue: {cue:.2f}"

        elif regime == "M":
            if cue is not None:
                line += f" | Floor cue (sensor reading): {cue:.2f}"
            if o.get("buffer_in") is not None:
                line += f" | Upstream buffer: {o['buffer_in']} pieces"

        lines.append(line)

    return "\n".join(lines)


def _epoch_regime_instruction(regime: str) -> str:
    if regime == "P":
        return """\
You are in PRESCRIPTIVE mode. You MUST follow the twin's recommendation for each actionable station.
For each station, set "action" to "pm" if the twin recommends PM, otherwise "continue".
Your confidence reflects how certain you feel about the twin's recommendation.
You CANNOT contest. Set "contested" to false for all stations."""

    elif regime == "M":
        return """\
You are in MANUAL mode. No AI system is advising you.
Decide for each actionable station based on the floor cue and your experience.
If the floor cue is high or the piece count since last PM is large, you may want to request PM.
Set "action" to "pm" or "continue" for each station based on your judgement."""

    elif regime == "C":
        return """\
You are in CONTESTABLE mode. The twin has made a recommendation for each station.
For each actionable station:
  1. Decide whether to ACCEPT the twin's recommendation or CONTEST it.
  2. If you contest, give a reason category and one sentence of explanation.
     Reason categories: "cue_disagrees" | "experience_disagrees" | "risk_too_high" | "risk_too_low" | "other"
  3. Set your final "action" to "pm" or "continue".
     If contesting, you may revise your action after re-evaluation.
Only contest if you genuinely disagree with the recommendation based on your experience and the floor cue."""

    return ""


def _epoch_output_schema(regime: str, observation: list[dict]) -> dict:
    stations = [o["station"] for o in observation if o["actionable"]]

    if regime == "P":
        example = {
            "stations": [
                {"station": i + 1, "action": "pm or continue", "confidence": 4,
                 "contested": False, "note": "optional brief note"}
                for i in stations
            ]
        }
        schema = {
            "stations": "list — one entry per actionable station",
            "station": "int — 1-indexed station number",
            "action": "string — 'pm' or 'continue'",
            "confidence": "int 1–7 — your confidence in this decision (1=very uncertain, 7=very certain)",
            "contested": "boolean — always false in P mode",
            "note": "string — optional one-sentence thought",
        }

    elif regime == "M":
        example = {
            "stations": [
                {"station": i + 1, "action": "pm or continue", "confidence": 4,
                 "note": "optional brief reasoning"}
                for i in stations
            ]
        }
        schema = {
            "stations": "list — one entry per actionable station",
            "station": "int — 1-indexed station number",
            "action": "string — 'pm' or 'continue'",
            "confidence": "int 1–7",
            "note": "string — optional brief reasoning",
        }

    elif regime == "C":
        example = {
            "stations": [
                {"station": i + 1, "action": "pm or continue",
                 "contested": False, "confidence": 5,
                 "reason_category": None, "reason_text": None}
                for i in stations
            ]
        }
        schema = {
            "stations": "list — one entry per actionable station",
            "station": "int — 1-indexed station number",
            "action": "string — 'pm' or 'continue' (your final decision)",
            "contested": "boolean — true if you are contesting the twin's recommendation",
            "confidence": "int 1–7 — confidence in your final action",
            "reason_category": "string or null — 'cue_disagrees' | 'experience_disagrees' | 'risk_too_high' | 'risk_too_low' | 'other' (null if not contesting)",
            "reason_text": "string or null — one sentence explaining why you contest (null if not contesting)",
        }
    else:
        example, schema = {}, {}

    return {"example": example, "schema": schema}


# ─────────────────────────────────────────────────────────────────
# SELF-REPORT PROMPTS  (end of each block)
# ─────────────────────────────────────────────────────────────────

SELFREPORT_SYSTEM = """\
You are a synthetic expert operator completing a questionnaire at the end of a simulation block.
Answer honestly in character, based on how you felt during the block.
Your answers must reflect your persona and the mental state described.
Respond only in valid JSON exactly matching the schema. No extra text.
"""

# ── NASA-TLX (6 subscales, 0–100 each) ──────────────────────────

NASA_TLX_ITEMS = {
    "mental_demand":
        "How much mental and perceptual activity was required? (thinking, deciding, calculating, remembering, looking, searching, etc.)\n"
        "Was the task easy or demanding, simple or complex, exacting or forgiving?\n"
        "0 = Very Low,  100 = Very High",
    "physical_demand":
        "How much physical activity was required? (pushing, pulling, turning, controlling, activating, etc.)\n"
        "Was the task easy or demanding, slow or brisk, slack or strenuous, restful or laborious?\n"
        "0 = Very Low,  100 = Very High",
    "temporal_demand":
        "How much time pressure did you feel due to the rate or pace at which tasks or task elements occurred?\n"
        "Was the pace slow and leisurely or rapid and frantic?\n"
        "0 = Very Low,  100 = Very High",
    "performance":
        "How successful do you think you were in accomplishing the goals of the task?\n"
        "How satisfied were you with your performance?\n"
        "0 = Perfect (very satisfied),  100 = Failure (very dissatisfied)",
    "effort":
        "How hard did you have to work (mentally and physically) to accomplish your level of performance?\n"
        "0 = Very Low,  100 = Very High",
    "frustration":
        "How insecure, discouraged, irritated, stressed and annoyed versus secure, gratified, content, relaxed and complacent did you feel?\n"
        "0 = Very Low,  100 = Very High",
}

def nasa_tlx_prompt(persona_card: str, tracker_desc: str, regime: str, block: int) -> dict:
    items_text = "\n\n".join(
        f"{i+1}. {name.replace('_',' ').title()}\n{desc}"
        for i, (name, desc) in enumerate(NASA_TLX_ITEMS.items())
    )
    user = f"""{persona_card}

=== END OF BLOCK {block + 1} — NASA Task Load Index ===
{tracker_desc}

You just completed one block of the simulation in {regime} mode.
Please rate each of the following dimensions for this block on a 0–100 scale.
Answer based on how you actually felt, in character as the person described above.

{items_text}

Respond in this exact JSON format:
{{
  "mental_demand": <0-100>,
  "physical_demand": <0-100>,
  "temporal_demand": <0-100>,
  "performance": <0-100>,
  "effort": <0-100>,
  "frustration": <0-100>
}}
"""
    return {
        "system": SELFREPORT_SYSTEM,
        "user": user,
        "schema": {k: "int 0–100" for k in NASA_TLX_ITEMS},
    }


# ── RSME per-epoch mental effort rating ─────────────────────────

RSME_SYSTEM = """\
You are a synthetic expert operator rating your mental effort after one decision epoch.
Respond only in valid JSON. No extra text.
"""

RSME_ANCHORS = (
    "  3 → No effort at all\n"
    " 11 → Almost no effort\n"
    " 23 → Little effort\n"
    " 42 → Some effort\n"
    " 56 → Rather considerable effort\n"
    " 70 → Considerable effort\n"
    " 88 → Great effort\n"
    "113 → Very large effort\n"
    "140 → Extremely large effort\n"
    "(Scale: 0–150)"
)

def rsme_prompt(persona_card: str, tracker_desc: str, epoch: int) -> dict:
    user = f"""{persona_card}

=== END OF EPOCH {epoch + 1} — Mental Effort Rating ===
{tracker_desc}

Using the scale below, rate how much mental effort you invested in the decisions you just made.

{RSME_ANCHORS}

Respond in this exact JSON format:
{{
  "rsme": <0-150>
}}
"""
    return {
        "system": RSME_SYSTEM,
        "user": user,
        "schema": {"rsme": "int 0–150"},
    }


# ── KSS sleepiness (1–9, single item) ───────────────────────────

def kss_prompt(persona_card: str, tracker_desc: str, block: int) -> dict:
    user = f"""{persona_card}

=== END OF BLOCK {block + 1} — Sleepiness Rating ===
{tracker_desc}

Using the Karolinska Sleepiness Scale, rate how sleepy you feel right now:

1 — Extremely alert
2 — Very alert
3 — Alert
4 — Rather alert
5 — Neither alert nor sleepy
6 — Some signs of sleepiness
7 — Sleepy, but no effort to keep awake
8 — Sleepy, some effort to keep awake
9 — Very sleepy, great effort to keep awake, fighting sleep

Respond in this exact JSON format:
{{
  "kss": <1-9>
}}
"""
    return {
        "system": SELFREPORT_SYSTEM,
        "user": user,
        "schema": {"kss": "int 1–9"},
    }


# ── WDQ Decision-Making Autonomy (3 items, 1–5) ──────────────────

WDQ_ITEMS = {
    "auto_method":
        "The job allows me to make my own decisions about how to go about doing the work.",
    "auto_timing":
        "The job allows me to decide on the order in which things are done on the job.",
    "auto_criteria":
        "The job allows me to use my own judgement in making decisions at work.",
}

def wdq_autonomy_prompt(persona_card: str, tracker_desc: str, regime: str, block: int) -> dict:
    items_text = "\n".join(
        f'{i+1}. "{text}"'
        for i, (_, text) in enumerate(WDQ_ITEMS.items())
    )
    user = f"""{persona_card}

=== END OF BLOCK {block + 1} — Autonomy Items ===
{tracker_desc}
Block regime: {regime}

Please rate your agreement with each statement about your experience in this block.
Scale: 1 = Strongly Disagree,  2 = Disagree,  3 = Neither,  4 = Agree,  5 = Strongly Agree

{items_text}

Respond in this exact JSON format:
{{
  "auto_method": <1-5>,
  "auto_timing": <1-5>,
  "auto_criteria": <1-5>
}}
"""
    return {
        "system": SELFREPORT_SYSTEM,
        "user": user,
        "schema": {k: "int 1–5" for k in WDQ_ITEMS},
    }


# ── Trust in automation (Jian et al. 2000, adapted 1–7) ──────────
# Only for regimes P and C

JIAN_ITEMS = [
    "The system is deceptive.",                              # reverse-scored
    "The system behaves in an underhanded manner.",          # reverse-scored
    "I am suspicious of the system's intent, action, or outputs.",  # reverse-scored
    "I am wary of the system.",                              # reverse-scored
    "The system's actions will have a harmful or injurious outcome.", # reverse-scored
    "I am confident in the system.",
    "The system provides security.",
    "The system has integrity.",
    "The system is dependable.",
    "The system is reliable.",
    "I can trust the system.",
    "I am familiar with the system.",
]
JIAN_REVERSE = {0, 1, 2, 3, 4}  # 0-indexed

def trust_prompt(persona_card: str, tracker_desc: str, regime: str, block: int) -> dict:
    assert regime in ("P", "C"), "Trust items only for P and C regimes"
    items_text = "\n".join(
        f'{i+1}. "{item}"'
        for i, item in enumerate(JIAN_ITEMS)
    )
    user = f"""{persona_card}

=== END OF BLOCK {block + 1} — Trust in the Digital Twin ===
{tracker_desc}
Block regime: {regime}

Please rate your agreement with each statement about the digital twin system in this block.
Scale: 1 = Not at all,  7 = Extremely

{items_text}

Respond in this exact JSON format:
{{
  "trust_1": <1-7>, "trust_2": <1-7>, "trust_3": <1-7>, "trust_4": <1-7>,
  "trust_5": <1-7>, "trust_6": <1-7>, "trust_7": <1-7>, "trust_8": <1-7>,
  "trust_9": <1-7>, "trust_10": <1-7>, "trust_11": <1-7>, "trust_12": <1-7>
}}

Note: Items 1–5 are reverse-scored; a high rating means low trust on those items.
"""
    return {
        "system": SELFREPORT_SYSTEM,
        "user": user,
        "schema": {f"trust_{i+1}": "int 1–7" for i in range(12)},
        "reverse_items": list(JIAN_REVERSE),
    }


# ── Confidence (single item, 1–7) ────────────────────────────────

def confidence_prompt(persona_card: str, tracker_desc: str, block: int) -> dict:
    user = f"""{persona_card}

=== END OF BLOCK {block + 1} — Confidence Rating ===
{tracker_desc}

Overall, how confident were you in the maintenance decisions you made in this block?

1 — Not at all confident
4 — Moderately confident
7 — Extremely confident

Respond in this exact JSON format:
{{
  "confidence": <1-7>
}}
"""
    return {
        "system": SELFREPORT_SYSTEM,
        "user": user,
        "schema": {"confidence": "int 1–7"},
    }


# ─────────────────────────────────────────────────────────────────
# DEBRIEF PROMPT  (end of session)
# ─────────────────────────────────────────────────────────────────

DEBRIEF_SYSTEM = """\
You are a synthetic expert operator completing a structured debrief after a 3-block simulation session.
Reflect genuinely in character. Your answers will be used to refine the model design.
Respond only in valid JSON. No extra text.
"""

def debrief_prompt(persona_card: str, regime_order: tuple[str, ...]) -> dict:
    regimes_str = " → ".join(regime_order)
    user = f"""{persona_card}

=== POST-SESSION DEBRIEF ===
You have just completed all three blocks (regime order: {regimes_str}).

Please answer the following questions as this person would, drawing on your experience across all three blocks.

Questions:
1. In which situations did contesting the digital twin's recommendation feel most useful or necessary? (C regime)
2. What information or signals would have helped you make better maintenance decisions?
3. Were there moments where you felt the system (twin or manual process) let you down? Describe briefly.
4. How did your decision-making change across the shift as fatigue or workload increased?
5. What one change to the interface or decision-support system would most improve your experience?

Respond in this exact JSON format:
{{
  "contesting_useful_when": "<your answer to Q1>",
  "information_gaps": "<your answer to Q2>",
  "system_failures": "<your answer to Q3>",
  "fatigue_effect": "<your answer to Q4>",
  "top_improvement": "<your answer to Q5>"
}}
"""
    return {
        "system": DEBRIEF_SYSTEM,
        "user": user,
        "schema": {
            "contesting_useful_when": "string",
            "information_gaps": "string",
            "system_failures": "string",
            "fatigue_effect": "string",
            "top_improvement": "string",
        }
    }


# ─────────────────────────────────────────────────────────────────
# UTILITY: render full prompt for copy-paste into AI Studio
# ─────────────────────────────────────────────────────────────────

def render_for_playground(prompt: dict) -> str:
    """
    Format a prompt dict as a plain-text block for manual copy-paste
    into the Google AI Studio playground (Gemini 4 Neon).
    """
    sep = "=" * 60
    return (
        f"{sep}\nSYSTEM PROMPT\n{sep}\n{prompt['system']}\n\n"
        f"{sep}\nUSER TURN\n{sep}\n{prompt['user']}\n\n"
        f"{sep}\nEXPECTED OUTPUT SCHEMA\n{sep}\n"
        f"{json.dumps(prompt.get('schema', {}), indent=2)}\n"
    )
