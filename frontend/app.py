import json
import os

import requests
import streamlit as st

st.set_page_config(page_title="CV Score Analyzer", page_icon="📄", layout="wide")
st.title("CV Score Analyzer")
st.caption("Compare your CV with a job description using retrieval-augmented AI.")
st.info("Your job description and relevant CV passages are sent to the configured AI provider. Only upload documents you are comfortable sharing.")
try:
    secret_url = st.secrets.get("BACKEND_URL", "")
except Exception:
    secret_url = ""
backend_url = (os.getenv("BACKEND_URL") or secret_url or "http://localhost:8000").rstrip("/")
with st.form("analyze"):
    cv = st.file_uploader("Upload your CV", type=["pdf", "docx"], help="Text-based PDF or DOCX, maximum 5 MB.")
    jd = st.text_area("Paste the job description", height=250, max_chars=12000)
    consent = st.checkbox("I consent to sending my CV and job description to the configured AI providers.")
    submit = st.form_submit_button("Analyze CV", type="primary")
if submit:
    if not cv or len(jd.strip()) < 50 or not consent:
        st.error("Upload a CV, enter a job description of at least 50 characters, and provide consent.")
    elif cv.size > 5 * 1024 * 1024:
        st.error("The CV must be 5 MB or smaller.")
    else:
        try:
            with st.spinner("Analyzing your CV. A sleeping free backend may take a minute to start..."):
                response = requests.post(f"{backend_url}/analyze", files={"cv":(cv.name, cv.getvalue(), cv.type or "application/octet-stream")}, data={"job_description":jd, "consent":"true"}, timeout=(20, 220))
            if not response.ok:
                try:
                    detail = response.json().get("detail", "Analysis failed.")
                except ValueError:
                    detail = "Backend returned an unexpected error."
                st.error(str(detail))
            else:
                st.session_state["report"] = response.json()
        except requests.RequestException:
            st.error("Could not reach the backend. Check BACKEND_URL and whether the backend is running.")
report = st.session_state.get("report")