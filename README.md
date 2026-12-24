## Try the app

**[Open CV Score Analyzer](https://cv-score-analyzer-koustav.streamlit.app/)**

Upload a text-based PDF or DOCX CV, paste a job description, and review
the evidence and suggestions. The free backend may take a minute to wake up.

## How it works

```mermaid
flowchart TD
    A[Upload CV and job description] --> B[Extract CV text and requirements]
    B --> C[Split CV into passages]
    C --> D[Retrieve relevant passages]
    D --> E[Assess requirements with an LLM]
    E --> F[Show matches, score and suggestions]
```

FastEmbed performs semantic retrieval locally; keyword retrieval is used
if the embedding model cannot load. The configured Gemini, Groq, or
OpenRouter model extracts requirements and assesses them against the
retrieved evidence. The app tries the configured providers in order if a
model call fails.

The score is a weighted estimate of requirement coverage, not an official
ATS score. Review results and only add experience you actually have. The
job description and relevant CV passages are sent to the configured AI
provider.