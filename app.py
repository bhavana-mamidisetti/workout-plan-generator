"""Workout Plan Generator: a Streamlit app that turns structured fitness inputs
into a personalised weekly workout plan using an LLM via the Groq API."""

from __future__ import annotations

import os

import streamlit as st
from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    RateLimitError,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
GOALS: list[str] = ["Build muscle", "Lose fat", "General fitness", "Improve endurance"]
LEVELS: list[str] = ["Beginner", "Intermediate", "Advanced"]
EQUIPMENT: list[str] = ["No equipment", "Home dumbbells", "Full gym"]
MODELS: list[str] = ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]

INJURY_DISCLAIMER = (
    "> ⚠️ **Disclaimer:** This plan is general fitness guidance, not medical advice. "
    "Because you mentioned an injury or limitation, please check with a doctor or "
    "physiotherapist before starting, and stop any exercise that causes pain."
)


class PlanGenerationError(Exception):
    """Raised with a user-friendly message when a plan can't be generated."""


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------
def validate_inputs(goal: str, level: str, days: int, equipment: list[str]) -> list[str]:
    """Return a list of friendly error messages. An empty list means inputs are valid."""
    errors: list[str] = []
    if goal not in GOALS:
        errors.append("Please choose a fitness goal.")
    if level not in LEVELS:
        errors.append("Please choose your experience level.")
    if not isinstance(days, int) or not 1 <= days <= 7:
        errors.append("Please choose between 1 and 7 training days per week.")
    if not equipment:
        errors.append("Please select at least one equipment option (choose 'No equipment' if you have none).")
    return errors


def describe_equipment(equipment: list[str]) -> str:
    """Turn the equipment selection into an unambiguous sentence for the prompt."""
    usable = [e for e in equipment if e != "No equipment"]
    if not usable:
        return "Bodyweight only. NO equipment of any kind (no dumbbells, bands, bars or machines)."
    return "ONLY the following: " + ", ".join(usable) + ". Do not use any other equipment."


# ---------------------------------------------------------------------------
# Prompt design
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are an experienced, certified personal trainer writing a weekly workout plan.

HARD RULES (never break these):
1. Training days: schedule EXACTLY the number of training days requested, numbered Day 1 to Day N. Do not add extra training days. Spread them sensibly across the week and mention rest days.
2. Equipment: use ONLY the equipment listed. If the user has no equipment, every exercise must be bodyweight.
3. Injuries / limitations: never include exercises that load or aggravate the stated limitation. Replace them with a safer alternative and say why in the Notes column.
4. Experience level: match volume and exercise complexity to the level (beginners: simple movements, fewer sets, technique cues).
5. Goal: choose sets, reps and rest that fit the goal (muscle: 6-12 reps, longer rest; fat loss: circuits or supersets, shorter rest; endurance: higher reps or timed intervals; general fitness: balanced mix).
6. Scope: you are not a doctor. Make no medical claims, diagnoses or promises of results.

OUTPUT FORMAT (Markdown, follow exactly, no text before the first heading):
## Weekly overview
2-3 sentences explaining how the plan fits the goal, level, equipment and any limitations.

## Day 1 – <focus, e.g. Full body>
| Exercise | Sets | Reps / Time | Rest | Notes |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |
(Repeat for every training day. 4-7 exercises per day. Start each day with a short warm-up row and end with a cool-down row.)

## Rest days
Which days are rest days and what light activity is fine.

## Progression tips
3 bullet points on how to progress over the next 4 weeks.
"""


def build_user_prompt(
    goal: str, level: str, days: int, equipment: list[str], limitations: str
) -> str:
    """Build the user message from the structured inputs."""
    limitation_text = limitations.strip() or "None reported."
    return (
        "Create my weekly workout plan.\n\n"
        f"- Fitness goal: {goal}\n"
        f"- Experience level: {level}\n"
        f"- Training days per week: {days} (schedule exactly {days}, labelled Day 1 to Day {days})\n"
        f"- Equipment available: {describe_equipment(equipment)}\n"
        f"- Injuries or limitations: {limitation_text}\n\n"
        "Before answering, check every exercise against my equipment and limitations."
    )


# ---------------------------------------------------------------------------
# LLM call + response checks
# ---------------------------------------------------------------------------
def is_valid_plan(plan: str, days: int) -> bool:
    """Basic check that the response is a usable, structured plan."""
    if not plan or len(plan.strip()) < 200:
        return False
    return all(f"Day {d}" in plan for d in range(1, days + 1)) and "|" in plan


def generate_workout_plan(
    goal: str,
    level: str,
    days: int,
    equipment: list[str],
    limitations: str,
    api_key: str,
    model: str = MODELS[0],
    temperature: float = 0.5,
) -> str:
    """Build the prompt, call Groq and return a Markdown workout plan.

    Raises PlanGenerationError with a friendly message on any failure.
    """
    if not api_key:
        raise PlanGenerationError("No Groq API key found. Add it in the sidebar to generate a plan.")

    try:
        client = Groq(api_key=api_key, timeout=60)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(goal, level, days, equipment, limitations)},
            ],
            temperature=temperature,
            max_tokens=8000,
        )
        plan = (response.choices[0].message.content or "").strip()
    except AuthenticationError:
        raise PlanGenerationError("Your Groq API key was rejected. Please check it and try again.")
    except RateLimitError:
        raise PlanGenerationError("Too many requests right now. Please wait a minute and try again.")
    except (APIConnectionError, APITimeoutError):
        raise PlanGenerationError("Couldn't reach Groq. Please check your internet connection and try again.")
    except APIStatusError as e:
        if e.status_code == 404:
            raise PlanGenerationError(f"The model '{model}' isn't available. Pick another model in the sidebar.")
        raise PlanGenerationError(f"Groq returned an error ({e.status_code}). Please try again shortly.")
    except (IndexError, AttributeError):
        raise PlanGenerationError("The AI sent back an unexpected response. Please try again.")
    except Exception:
        raise PlanGenerationError("Something went wrong while generating your plan. Please try again.")

    if not is_valid_plan(plan, days):
        raise PlanGenerationError(
            "The AI's answer was empty or didn't follow the plan format. "
            "Please click Generate again. Trying the other model in the sidebar can also help."
        )

    if limitations.strip():
        plan = INJURY_DISCLAIMER + "\n\n" + plan
    return plan


def get_api_key() -> str:
    """Read the Groq key from Streamlit secrets, then the environment."""
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return os.getenv("GROQ_API_KEY", "")


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="Workout Plan Generator", page_icon="🏋️", layout="centered")
    st.session_state.setdefault("plan", "")
    st.session_state.setdefault("plan_inputs", None)

    with st.sidebar:
        st.header("Settings")
        api_key = get_api_key() or st.text_input("Groq API key", type="password", help="Get a free key at console.groq.com")
        model = st.selectbox("Model", MODELS)
        st.caption("If a model stops working, Groq may have retired it. Check console.groq.com/docs/models.")

    st.title("🏋️ Workout Plan Generator")
    st.write("Tell us about yourself and get a weekly plan built around your goal, schedule, equipment and any limitations.")

    with st.form("inputs"):
        col1, col2 = st.columns(2)
        goal = col1.selectbox("Fitness goal", GOALS)
        level = col2.selectbox("Experience level", LEVELS)
        days = st.slider("Days available per week", min_value=0, max_value=7, value=3)
        equipment = st.multiselect("Equipment access", EQUIPMENT, default=["No equipment"])
        limitations = st.text_area(
            "Injuries or limitations (optional)",
            placeholder="e.g. bad knees, no overhead pressing",
            max_chars=300,
        )
        submitted = st.form_submit_button("Generate Plan", type="primary", use_container_width=True)

    if submitted:
        errors = validate_inputs(goal, level, days, equipment)
        if errors:
            for msg in errors:
                st.warning(msg)
        else:
            inputs = dict(goal=goal, level=level, days=days, equipment=equipment, limitations=limitations)
            with st.spinner("Building your plan..."):
                try:
                    st.session_state.plan = generate_workout_plan(**inputs, api_key=api_key, model=model)
                    st.session_state.plan_inputs = inputs
                except PlanGenerationError as e:
                    st.error(str(e))

    if st.session_state.plan:
        st.divider()
        st.subheader("Your weekly plan")
        st.markdown(st.session_state.plan)

        col1, col2 = st.columns(2)
        if col1.button("🔄 Regenerate", use_container_width=True):
            with st.spinner("Creating a new variation..."):
                try:
                    st.session_state.plan = generate_workout_plan(
                        **st.session_state.plan_inputs, api_key=api_key, model=model, temperature=0.9
                    )
                    st.rerun()
                except PlanGenerationError as e:
                    st.error(str(e))
        col2.download_button(
            "⬇️ Download (.md)",
            data=st.session_state.plan,
            file_name="workout_plan.md",
            mime="text/markdown",
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
