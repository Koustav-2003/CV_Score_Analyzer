import logging
import os
import re
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core import AnalysisError, MAX_JD_CHARS, analyze, parse_cv

app = FastAPI(title="CV Score Analyzer API", version="1.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "").split(",") if x.strip()]
if origins:
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])
MAX_BYTES = 5 * 1024 * 1024

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/analyze")
async def analyze_cv(cv: Annotated[UploadFile, File()], job_description: Annotated[str, Form()], consent: Annotated[bool, Form()] = False):
    if not consent:
        raise HTTPException(400, "Consent is required before sending data to model providers.")
    jd = job_description.strip()
    if not 50 <= len(jd) <= MAX_JD_CHARS:
        raise HTTPException(400, "Job description must be between 50 and 12,000 characters.")
    data = await cv.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise HTTPException(400, "Upload a non-empty file of at most 5 MB.")
    try:
        cv_text = await run_in_threadpool(parse_cv, cv.filename or "", data)
        return await run_in_threadpool(analyze, cv_text, jd)
    except AnalysisError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception:
        logging.exception("Unexpected analysis error")
        raise HTTPException(500, "The analysis failed unexpectedly. Please try again.")
    finally:
        await cv.close()
