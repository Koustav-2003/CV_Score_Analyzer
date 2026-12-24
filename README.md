# CV Score Analyzer

RAG-based CV and job description analysis using FastAPI and Streamlit. The retrieval model runs locally on CPU with FastEmbed; Gemini, Groq, or OpenRouter provides requirement extraction and evidence-based assessment. Returned reports identify the provider used for each stage and the retrieval method. The provider-reported model name is used when available.

## Setup

Install `backend/requirements.txt` and `frontend/requirements.txt` in your Python environment. Set at least one of `GEMINI_API_KEY`, `GROQ_API_KEY` and `OPENROUTER_API_KEY` in the root `.env`. Set the same non-empty `API_ACCESS_TOKEN` in both applications (root `.env` locally; environment settings on Render and Streamlit secrets or environment on Streamlit Cloud). `BACKEND_URL` configures the frontend API URL. `.env` must never be committed. `.env.example` must contain no keys or token.

Run the backend from the repository root with `python -m uvicorn backend.app.main:app --reload`. In a second terminal run `python -m streamlit run frontend/app.py`.

The first semantic retrieval downloads `BAAI/bge-small-en-v1.5`. If it cannot initialize, the report says `keyword fallback`. The semantic model and runtime have not been validated against Render's free 512 MB limit. On free hosting, model downloads may recur after restarts. Verify RAM, build size and latency before relying on it. Free model access and quotas can change. Free tiers are not a promise of zero cost if paid features are separately enabled.

## Deployment and protection

On Render use the included `render.yaml`, configure the LLM keys and a strong unique `API_ACCESS_TOKEN`. Render sets `REQUIRE_API_TOKEN=true`, so analysis is rejected if the token is missing. Configure `BACKEND_URL` and the same `API_ACCESS_TOKEN` as Streamlit secrets. Tokens must not be placed in source, git or screenshots. The API uses a single-process global limit of 12 analysis requests per hour. This is a basic quota control: it resets on restart, is shared by all users, and does not coordinate multiple instances or stop distributed abuse. For public production use, add stronger authentication, a shared rate limiter and infrastructure-level controls. Health and model-information endpoints are public and expose configured provider names, not keys.

## Evaluation

Run `python -m unittest discover -s tests -v` for deterministic mocked checks. Run `python evaluation/run_evaluation.py` with a configured provider to compare model output against three synthetic cases and manually review the stated expectations. This makes real provider calls and may consume quota. Results are not proof of overall accuracy. Add more real, consented and labeled examples before claiming a score is reliable. The job description and retrieved CV passages are sent to the selected AI provider; use only information you can share. Scores are estimates, not official ATS scores or hiring predictions.
