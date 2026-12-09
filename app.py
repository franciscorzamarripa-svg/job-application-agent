"""Streamlit demo. Run locally with `streamlit run app.py`."""

from __future__ import annotations

import io
import os
from pathlib import Path

import streamlit as st

from jobagent import run
from jobagent.fetch import FetchError
from jobagent.providers import ProviderError, get_provider
from jobagent.providers.fake import FakeProvider

EXAMPLES = Path(__file__).parent / "examples"
REPO = "https://github.com/franciscorzamarripa-svg/job-application-agent"
MAX_RUNS_PER_SESSION = 5  # protects the free quota of the hosted demo

st.set_page_config(page_title="Job Application Agent", page_icon="🧭", layout="wide")

st.markdown(
    """
    <style>
      .block-container {padding-top: 2rem; max-width: 1150px;}
      .step {font-size: .8rem; font-weight: 600; letter-spacing: .06em;
             text-transform: uppercase; color: #4F46E5;}
      .muted {color: #6B7280; font-size: .9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

# Streamlit Cloud secrets -> env vars, so the library reads them the same way locally and hosted.
try:
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "LLM_PROVIDER"):
        if key in st.secrets and not os.getenv(key):
            os.environ[key] = st.secrets[key]
except FileNotFoundError:  # no secrets.toml locally: env vars or offline mode
    pass

# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    choice = st.radio(
        "Model",
        ["Auto (Gemini, then Groq)", "Gemini", "Groq", "Offline (rule-based)"],
        help="Auto tries Gemini first and falls back to Groq if Gemini is busy. "
        "Offline uses simple rules, no AI and no quota.",
    )
    offline = choice.startswith("Offline")
    lang = st.selectbox(
        "Cover letter language",
        ["en", "es", "pt"],
        format_func={"en": "English", "es": "Español", "pt": "Português"}.get,
    )
    with st.expander("Use your own Gemini key"):
        own_key = st.text_input(
            "Gemini API key",
            type="password",
            help="Free at aistudio.google.com/apikey. Used for this session only, never stored.",
        )
    st.divider()
    st.markdown(
        f"**How it works**\n\n"
        f"1. An LLM extracts the posting's requirements into validated JSON.\n"
        f"2. The same for your CV.\n"
        f"3. A fixed formula (no AI) scores the match.\n"
        f"4. The LLM drafts a cover letter that addresses the gaps.\n\n"
        f"Runs on free tiers. [Source code]({REPO})"
    )


def read_upload(file) -> str:
    if file.name.lower().endswith(".pdf"):
        from pypdf import PdfReader

        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(file.read())).pages)
    return file.read().decode("utf-8", errors="ignore")


def md(text: str) -> str:
    """Escape '$' so salaries are not rendered as LaTeX."""
    return text.replace("$", "\\$")


def chips(items: list[str], color: str, icon: str) -> None:
    if items:
        st.markdown(md(" ".join(f":{color}-badge[{icon} {s}]" for s in items)))
    else:
        st.caption("None")


# ---------- Header ----------
st.title("🧭 Job Application Agent")
st.markdown(
    '<p class="muted">Paste a job posting and your CV. Get the requirements, an explainable '
    "match score and a tailored cover letter draft in under a minute.</p>",
    unsafe_allow_html=True,
)

# ---------- Inputs ----------
col_job, col_cv = st.columns(2, gap="large")
with col_job, st.container(border=True):
    st.markdown('<div class="step">Step 1</div>', unsafe_allow_html=True)
    st.subheader("Job posting", anchor=False)
    job_url = st.text_input("Job URL", placeholder="https://… (optional, overrides the text below)")
    job_text = st.text_area(
        "Or paste the posting",
        value=(EXAMPLES / "sample_job.txt").read_text(),
        height=280,
        help="Prefilled with a fictional example. Replace it with a real posting.",
    )
with col_cv, st.container(border=True):
    st.markdown('<div class="step">Step 2</div>', unsafe_allow_html=True)
    st.subheader("Your CV", anchor=False)
    upload = st.file_uploader("Upload a PDF, .md or .txt", type=["pdf", "md", "txt"])
    cv_text = st.text_area(
        "Or paste it",
        value=(EXAMPLES / "sample_cv.md").read_text(),
        height=180,
        help="Prefilled with a fictional CV. Nothing you paste is stored.",
    )
    if upload:
        cv_text = read_upload(upload)

st.session_state.setdefault("runs", 0)
clicked = st.button("Analyze match", type="primary", use_container_width=True)

if clicked:
    if st.session_state.runs >= MAX_RUNS_PER_SESSION and not own_key and not offline:
        st.warning("Demo limit reached. Add your own free key in the sidebar or use offline mode.")
        st.stop()
    try:
        if offline:
            provider = FakeProvider()
        elif own_key:
            from jobagent.providers.gemini import GeminiProvider

            provider = GeminiProvider(api_key=own_key)
        elif choice == "Gemini":
            provider = get_provider("gemini")
        elif choice == "Groq":
            provider = get_provider("groq")
        else:
            provider = get_provider()
        with st.status("Analyzing…", expanded=True) as status:
            st.write("Reading the posting and your CV, extracting requirements, scoring, writing…")
            st.caption("Free tiers can take up to a minute.")
            draft = run(
                cv_text=cv_text,
                job_text=None if job_url else job_text,
                job_url=job_url or None,
                language=lang,
                provider=provider,
            )
            used = getattr(provider, "last_used", None) or provider.name
            status.update(label=f"Done with {used.capitalize()}", state="complete", expanded=False)
        st.session_state.runs += 1
    except (ProviderError, FetchError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    m, job = draft.match, draft.job
    total_must = len(m.matched_must_have) + len(m.missing_must_have)

    # ---------- Results ----------
    st.markdown('<div class="step">Result</div>', unsafe_allow_html=True)
    st.subheader(f"{job.title}" + (f" · {job.company}" if job.company else ""), anchor=False)

    with st.container(border=True):
        a, b, c, d = st.columns([1.3, 1, 1, 1])
        a.metric("Match score", f"{m.score}/100" if m.reliable else "n/a")
        if m.reliable:
            a.progress(m.score / 100)
        b.metric("Must-haves", f"{len(m.matched_must_have)}/{total_must}")
        c.metric("Seniority", job.seniority.value)
        exp = {True: "✅ meets", False: "⚠️ below", None: "not stated"}[m.experience_ok]
        d.metric("Experience", f"{job.min_years_experience}+ y" if job.min_years_experience else "—")
        d.caption(exp)
        if not m.reliable:
            st.warning(m.summary)
        elif m.score >= 75:
            st.success(m.summary)
        elif m.score >= 50:
            st.info(m.summary)
        else:
            st.error(m.summary)

    tab_letter, tab_reqs, tab_json = st.tabs(["✉️ Cover letter", "📋 Requirements", "{ } JSON"])

    with tab_letter:
        if draft.cover_letter:
            subject = st.text_input("Subject", draft.cover_letter.subject)
            body = st.text_area("Body (editable)", draft.cover_letter.body, height=380)
            st.download_button(
                "Download .txt",
                f"{subject}\n\n{body}",
                file_name="cover_letter.txt",
                icon="⬇️",
            )
        else:
            st.caption("No cover letter was generated.")

    with tab_reqs:
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown("**Must-have: you have**")
            chips(m.matched_must_have, "green", "✓")
            st.markdown("**Must-have: missing**")
            chips(m.missing_must_have, "red", "✗")
            st.markdown("**Nice-to-have: you have**")
            chips(m.matched_nice_to_have, "blue", "+")
        with right:
            facts = {
                "Location": job.location or "—",
                "Remote": {True: "Yes", False: "No", None: "—"}[job.remote],
                "Languages": ", ".join(job.languages) or "—",
                "Salary": job.salary or "—",
            }
            for k, v in facts.items():
                st.markdown(f"**{k}:** {md(v)}")
            if job.responsibilities:
                st.markdown("**Responsibilities**")
                st.markdown(md("\n".join(f"- {r}" for r in job.responsibilities)))

    with tab_json:
        st.caption("Exactly what the LLM returned, after validation against the Pydantic schema.")
        st.json(job.model_dump(mode="json"))
