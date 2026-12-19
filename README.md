# 🏋️ Workout Plan Generator

A Streamlit app that asks the questions a personal trainer would ask, then uses an LLM (OpenAI's open-weight gpt-oss models via the Groq API) to write a personalised, day-by-day weekly workout plan.

**🔗 Live demo:** <!-- TODO: paste your Streamlit Community Cloud link here -->

<!-- TODO: add a screenshot of a generated plan, e.g. save it as assets/screenshot.png and uncomment the line below -->
<!-- ![App screenshot](assets/screenshot.png) -->

Built for the Codebasics **AI Engineering Cohort** assignment.

## Features

- **Structured inputs:** fitness goal, experience level, training days per week, equipment and optional injuries or limitations.
- **Constraint-aware prompt:** the plan uses only the equipment you have, avoids exercises that aggravate your limitations and schedules exactly the number of days you chose.
- **Structured output:** a weekly overview, a table for each day (exercise, sets, reps, rest, notes), rest days and progression tips.
- **Output validation:** the code checks every response before showing it, and rejects plans that are empty, missing a day or not in table format.
- **Safety:** no medical claims, and a disclaimer is added automatically whenever an injury or limitation is entered.
- **Error handling:** friendly messages for invalid inputs (such as 0 days), a bad API key, rate limits, network problems, a retired model, and empty or malformed AI responses.
- **Extras:** a Regenerate button (higher temperature for variety), the plan kept in `st.session_state`, and download as Markdown.

## How it works

```
User inputs ──► validate_inputs() ──► build_user_prompt() + SYSTEM_PROMPT
                                                │
                                                ▼
                                    Groq API (gpt-oss)
                                                │
                                                ▼
              is_valid_plan() ──► add disclaimer if needed ──► display / download
```

| Function | Job |
|---|---|
| `validate_inputs()` | Checks the inputs and returns friendly error messages |
| `describe_equipment()` | Rewrites the equipment choice as an explicit restriction |
| `build_user_prompt()` | Turns the structured inputs into a clear, constraint-focused prompt |
| `SYSTEM_PROMPT` | Trainer persona, hard rules and the exact output format |
| `generate_workout_plan()` | Calls Groq inside try/except and maps each failure to a friendly message |
| `is_valid_plan()` | Rejects empty or badly formatted responses |

## Prompt design notes

- **Hard rules are numbered and stated as "never break these".** LLMs commonly add extra training days or slip in dumbbell exercises for bodyweight-only users, so the rules call these out directly.
- **Equipment is rewritten as an explicit restriction.** For example, "No equipment" becomes "Bodyweight only. NO equipment of any kind…". This was more reliable than passing the raw label.
- **The exact number of days is repeated** in the user prompt (labelled Day 1 to Day N), and the code checks that every day appears.
- **The output template is fixed** (Markdown headings plus a table per day), so every plan is easy to scan and follow.
- **Limitations require a safer alternative** with the reason given in the Notes column, not just a removed exercise.

### Testing log

<!-- TODO: run each test in the app and fill in the last two columns with what really happened. Delete this comment when done. -->

| # | Test inputs | What the model did | Prompt change made |
|---|---|---|---|
| 1 | Beginner, Lose fat, 3 days, No equipment, "bad knees" | | |
| 2 | Intermediate, Build muscle, 5 days, Home dumbbells, none | | |
| 3 | Advanced, Improve endurance, 6 days, Full gym, "no overhead pressing" | | |
| 4 | Beginner, General fitness, 1 day, No equipment, none | | |
| 5 | 0 days selected (invalid input) | App shows: "Please choose between 1 and 7 training days per week." | – |
| 6 | Any inputs, model `llama-3.3-70b-versatile` | App showed "model isn't available": Groq had retired the Llama 3.x models | Switched to `openai/gpt-oss-120b` / `gpt-oss-20b` and raised the token limit to 8000 for their reasoning |

## Run it locally

```bash
git clone https://github.com/bhavana-mamidisetti/workout-plan-generator.git
cd workout-plan-generator
pip install -r requirements.txt
```

Add your free Groq API key from [console.groq.com](https://console.groq.com): copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste in your key. You can also enter the key in the app's sidebar.

```bash
streamlit run app.py
```

## Deploy (free)

1. Push this repo to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io), click **Create app** and pick this repo with `app.py` as the main file.
3. Under **Advanced settings → Secrets**, add `GROQ_API_KEY = "your-key"`.
4. Click **Deploy**, then paste the link at the top of this README.

## Project structure

```
workout-plan-generator/
├── app.py                          # Streamlit UI, prompt, Groq call, validation
├── requirements.txt
├── .gitignore                      # keeps secrets.toml off GitHub
├── .streamlit/
│   └── secrets.toml.example        # template for your API key
└── README.md
```

## Tech stack

Python (type hints, try/except) · Streamlit · Groq API (gpt-oss-120b / gpt-oss-20b)
