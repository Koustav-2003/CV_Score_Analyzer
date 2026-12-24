# CV Score Analyzer

A CV and job-description analyzer using retrieval-augmented generation, FastAPI and Streamlit.

CV passages are retrieved with TF-IDF and assessed against extracted job requirements by the configured language model. The report includes evidence, weighted requirement coverage and improvement suggestions. Retrieval is lexical rather than embedding-based.

Provider selection uses the first non-empty key: Gemini, Groq, then OpenRouter. Models: `gemini-3.5-flash-lite`, `llama-3.3-70b-versatile`, and `openrouter/free`, respectively. Model access and free quotas depend on the account and can change. OpenRouter's free router selects a currently available free model.

The score is an estimate, not an official ATS score or hiring prediction. Verify evidence and suggestions. Job descriptions and retrieved CV passages are sent to the selected model provider. CVs are not intentionally stored by the application.

The public API has no authentication or rate limiting. Anyone who can reach it can consume the configured API quota. Secure it before public use. Free Render instances can sleep and hosted resource usage has not been verified.
