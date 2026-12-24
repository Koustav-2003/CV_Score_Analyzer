import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

import requests
import streamlit as st

st.set_page_config(page_title="CV Score Analyzer", page_icon="✦", layout="wide")

st.markdown("""
<style>
header[data-testid="stHeader"] {background-color: #0b1020;}
[data-testid="stToolbar"] {display: none;}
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
</style>
""", unsafe_allow_html=True)

try:
    secret_url = st.secrets.get("BACKEND_URL", "")
except Exception:
    secret_url = ""
backend_url = (os.getenv("BACKEND_URL") or secret_url or "http://localhost:8000").rstrip("/")
try:
    secret_token = st.secrets.get("API_ACCESS_TOKEN", "")
except Exception:
    secret_token = ""
api_token = os.getenv("API_ACCESS_TOKEN") or secret_token

header, info = st.columns([8, 1], vertical_alignment="center")
with header:
    st.markdown('<div class="hero-label">✦ Intelligent CV analysis</div>', unsafe_allow_html=True)
with info:
    with st.popover("ⓘ Info"):
        st.markdown("**Analysis models**")
        if st.button("Show configured models"):
            try:
                response = requests.get(f"{backend_url}/model-info", timeout=10)
                response.raise_for_status()
                st.session_state["model_info"] = response.json().get("models", [])
            except (requests.RequestException, ValueError, AttributeError):
                st.session_state.pop("model_info", None)
                st.error("Could not load model information. Check that the backend is running.")
        if "model_info" in st.session_state:
            models = st.session_state["model_info"]
            if models:
                for model in models:
                    st.write(f"**{model['role'].title()}:** {model['provider'].title()} · `{model['model']}`")
                if len(models) == 1:
                    st.caption("No backup is configured. Add another provider key to enable fallback.")
            else:
                st.caption("No provider keys are configured.")
        st.caption("Models are tried in this order. The selected model can differ for each stage. OpenRouter's free router chooses an available model.")

st.markdown('<div class="hero-title">Make your experience<br>stand out.</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-subtitle">See how your CV aligns with a role, explore the evidence, and find areas to strengthen.</div>', unsafe_allow_html=True)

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
                    headers={"X-API-Token": api_token} if api_token else {},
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
    models_used = report.get("models_used", {})
    with st.expander("Analysis details"):
        st.write(f"Retrieval: {report.get('retrieval_method', 'not reported')}")
        for stage, model_info in models_used.items():
            st.write(f"{stage.replace('_', ' ').title()}: {model_info.get('provider', 'unknown')} · {model_info.get('model', 'unknown')}")
        st.caption("Model names are reported by the provider when available; routed models can vary.")
    if report.get("summary"):
        st.write(report["summary"])

    st.markdown("### Relevant skills")
    st.markdown('<p class="section-note">Explore skills identified in the job description and see how they match your CV.</p>', unsafe_allow_html=True)
    skills = [item for item in requirements if item.get("category") == "skill"]
    if skills:
        display_groups(skills, "skills")
    else:
        st.info("No skills were identified separately in this job description.")

    st.markdown("### Suggestions for your CV")
    st.markdown('<p class="section-note">Up to four ways to make your experience clearer and more relevant to this role.</p>', unsafe_allow_html=True)
    suggestions = [
        item for item in requirements
        if isinstance(item.get("suggestion"), str) and item["suggestion"].strip()
    ]
    status_order = {"not_enough_evidence": 0, "partial": 1, "matched": 2}
    priority_order = {"required": 0, "unspecified": 1, "preferred": 2}
    suggestions.sort(key=lambda item: (
        status_order.get(item.get("status"), 3),
        priority_order.get(item.get("priority"), 3),
    ))
    suggestions = suggestions[:4]
    if suggestions:
        columns = st.columns(2)
        for index, item in enumerate(suggestions):
            with columns[index % 2]:
                with st.container(border=True):
                    st.markdown(f"**{item.get('requirement', 'CV improvement')}**")
                    st.write(item["suggestion"])
                    st.caption(f"Priority: {str(item.get('priority', 'unspecified')).title()}")
    else:
        st.info("No suggestions were returned for this analysis.")
    st.caption("Only add skills or experience you actually have.")

    with st.expander("About this analysis"):
        for note in report.get("limitations", []):
            st.write(f"- {note}")
