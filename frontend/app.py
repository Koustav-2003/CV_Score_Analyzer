import os

import requests
import streamlit as st

st.set_page_config(page_title="CV Score Analyzer", page_icon="✦", layout="wide")

st.markdown("""
<style>
.stApp {background: #0b1020; color: #e8edf9;}
.block-container {max-width: 1120px; padding-top: 2.8rem; padding-bottom: 4rem;}
h1, h2, h3 {letter-spacing: -0.035em;}
.hero-label {color: #a99eff; font-size: .76rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase;}
.hero-title {font-size: clamp(2.3rem, 5vw, 3.6rem); font-weight: 750; line-height: 1.05; margin: .6rem 0; letter-spacing: -.05em; color: #f3f5ff;}
.hero-subtitle {color: #aab6ce; font-size: 1.05rem; max-width: 690px; line-height: 1.6; margin-bottom: 1.5rem;}
.section-note {color: #aab6ce; margin-top: -.5rem; margin-bottom: 1.1rem;}
div[data-testid="stForm"] {background: #121a2d; border: 1px solid #29344c; border-radius: 18px; padding: 1.5rem;}
div[data-testid="stMetric"] {background: #151f36; border: 1px solid #2d3b58; border-radius: 16px; padding: 1.1rem;}
div[data-testid="stMetricLabel"] {color: #aab6ce;}
div[data-testid="stExpander"] {border: 1px solid #33405b; border-radius: 12px; background: #131c30; margin-bottom: .55rem;}
div[data-testid="stExpander"] summary:hover {color: #bcb2ff;}
.stTabs [data-baseweb="tab-list"] {gap: 8px; border-bottom: 1px solid #29344c;}
.stTabs [data-baseweb="tab"] {border-radius: 9px 9px 0 0; padding: 10px 16px; color: #b8c5db;}
.stTabs [aria-selected="true"] {color: #c8bfff !important;}
div.stButton > button[kind="primaryFormSubmit"], div.stButton > button[kind="primary"] {border-radius: 10px; background: #7865f5; border: 0; font-weight: 650;}
header[data-testid="stHeader"] {
    background-color: #0b1020;
}
[data-testid="stToolbar"] {
    display: none;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="hero-label">✦ Intelligent CV analysis</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-title">Make your experience<br>stand out.</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-subtitle">See how your CV aligns with a role, explore the evidence, and find areas to strengthen.</div>', unsafe_allow_html=True)

try:
    secret_url = st.secrets.get("BACKEND_URL", "")
except Exception:
    secret_url = ""
backend_url = (os.getenv("BACKEND_URL") or secret_url or "http://localhost:8000").rstrip("/")

with st.form("analyze"):
    st.subheader("Start your analysis")
    cv = st.file_uploader("Your CV", type=["pdf", "docx"], help="Text-based PDF or DOCX, up to 5 MB.")
    jd = st.text_area("Job description", height=220, max_chars=12000, placeholder="Paste the job description here...")
    consent = st.checkbox("I consent to sending the job description and relevant CV passages to the configured AI provider.")
    submit = st.form_submit_button("Analyze my CV", type="primary")

if submit:
    st.session_state.pop("report", None)
    if not cv or len(jd.strip()) < 50 or not consent:
        st.error("Upload a CV, enter at least 50 characters of the job description, and provide consent.")
    elif cv.size > 5 * 1024 * 1024:
        st.error("The CV must be 5 MB or smaller.")
    else:
        try:
            with st.spinner("Analyzing your CV. The first request may take a little longer..."):
                response = requests.post(
                    f"{backend_url}/analyze",
                    files={"cv": (cv.name, cv.getvalue(), cv.type or "application/octet-stream")},
                    data={"job_description": jd, "consent": "true"},
                    timeout=(20, 220),
                )
            if not response.ok:
                try:
                    detail = response.json().get("detail", "Analysis failed.")
                except (ValueError, AttributeError):
                    detail = "The backend returned an unexpected error."
                st.error(str(detail))
            else:
                st.session_state["report"] = response.json()
        except requests.Timeout:
            st.error("The analysis timed out. Please try again.")
        except requests.RequestException:
            st.error("Could not reach the backend. Check that it is running and the backend URL is correct.")


def display_requirement(requirement):
    status = requirement.get("status", "not_enough_evidence")
    icons = {"matched": "🟢", "partial": "🟠", "not_enough_evidence": "🔴"}
    labels = {"matched": "Matched", "partial": "Partial match", "not_enough_evidence": "Not enough evidence"}
    icon = icons.get(status, "⚪")
    label = labels.get(status, "Needs review")
    title = requirement.get("requirement", "Requirement")
    with st.expander(f"{icon}  {title}  ·  {label}"):
        st.caption(f"Priority: {str(requirement.get('priority', 'unspecified')).title()}")
        st.write(requirement.get("explanation", ""))
        evidence = requirement.get("evidence", [])
        if evidence:
            st.markdown("**Evidence from your CV**")
            for passage in evidence:
                st.info(passage.get("text", ""))
        if requirement.get("suggestion"):
            st.markdown("**Suggestion**")
            st.write(requirement["suggestion"])


def display_groups(items, key):
    groups = {
        "All": items,
        "Matched": [item for item in items if item.get("status") == "matched"],
        "Partial": [item for item in items if item.get("status") == "partial"],
        "Needs attention": [item for item in items if item.get("status") == "not_enough_evidence"],
    }
    tabs = st.tabs([f"{name}  ·  {len(group)}" for name, group in groups.items()])
    for tab, (name, group) in zip(tabs, groups.items()):
        with tab:
            if not group:
                st.caption("No items in this category.")
            for item in group:
                display_requirement(item)


report = st.session_state.get("report")
if report:
    requirements = report.get("requirements", [])
    matched = sum(item.get("status") == "matched" for item in requirements)
    partial = sum(item.get("status") == "partial" for item in requirements)
    attention = sum(item.get("status") == "not_enough_evidence" for item in requirements)

    st.divider()
    st.subheader("Your analysis")
    score_col, match_col, partial_col, attention_col = st.columns(4)
    score_col.metric("Estimated coverage", f"{report.get('score', 0)} / 100")
    match_col.metric("Matched", matched)
    partial_col.metric("Partial matches", partial)
    attention_col.metric("Needs attention", attention)
    st.caption(report.get("score_explanation", ""))
    if report.get("summary"):
        st.write(report["summary"])

    st.markdown("### Relevant skills")
    st.markdown('<p class="section-note">Explore skills identified in the job description and see how they match your CV.</p>', unsafe_allow_html=True)
    skills = [item for item in requirements if item.get("category") == "skill"]
    if skills:
        display_groups(skills, "skills")
    else:
        st.info("No skills were identified separately in this job description.")

    st.markdown("### Requirement analysis")
    st.markdown('<p class="section-note">Select a category, then open any requirement for the evidence and suggestions.</p>', unsafe_allow_html=True)
    display_groups(requirements, "requirements")

    with st.expander("About this analysis"):
        for note in report.get("limitations", []):
            st.write(f"- {note}")
