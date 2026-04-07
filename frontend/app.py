"""Resume Rewrite Agent — Streamlit MVP Frontend.

Provides upload, analysis, rewrite preview, JD matching, and export
in a polished single-page layout.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Ensure the project root is on the path so we can import `app`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from app.models.api import PipelineConfig, PipelineResult
from app.models.rules import Severity
from app.services.pipeline import run_pipeline


# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Resume Rewrite Agent",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load custom CSS
CSS_PATH = Path(__file__).parent / "styles" / "custom.css"
if CSS_PATH.exists():
    st.markdown(f"<style>{CSS_PATH.read_text()}</style>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar — Upload & Configuration
# ---------------------------------------------------------------------------

with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/resume.png", width=64)
    st.title("Resume Rewrite Agent")
    st.caption("Upload · Analyse · Rewrite · Export")

    st.divider()

    uploaded_file = st.file_uploader(
        "Upload your resume (.docx)",
        type=["docx"],
        help="Only .docx files are supported.",
    )

    mode = st.selectbox(
        "Optimisation mode",
        ["clean_rewrite", "ats_format", "shorten_one_page", "stronger_bullets"],
        format_func=lambda x: x.replace("_", " ").title(),
    )

    template = st.selectbox(
        "Output template",
        ["ats_friendly", "modern_professional"],
        format_func=lambda x: x.replace("_", " ").title(),
    )

    enable_rewrite = st.checkbox("Enable LLM rewrite", value=True)

    st.divider()
    st.subheader("📋 Job Description (optional)")
    jd_text = st.text_area(
        "Paste the job description here",
        height=200,
        placeholder="Paste a job description to get skill-match analysis...",
    )

    st.divider()
    run_btn = st.button("🚀 Analyse Resume", type="primary", use_container_width=True)


# ---------------------------------------------------------------------------
# State management
# ---------------------------------------------------------------------------

if "result" not in st.session_state:
    st.session_state.result = None


# ---------------------------------------------------------------------------
# Run pipeline
# ---------------------------------------------------------------------------

if run_btn and uploaded_file:
    with st.spinner("Processing your resume…"):
        config = PipelineConfig(
            rule_profile=mode,
            template_name=template,
            enable_rewrite=enable_rewrite,
            job_description=jd_text or None,
        )
        file_bytes = uploaded_file.read()

        # Reject Word temp lock files before processing
        if uploaded_file.name.startswith("~$"):
            st.error(
                f"⚠️ **'{uploaded_file.name}'** is a temporary Word lock file, "
                "not your actual resume.\n\n"
                "**How to fix:** Close the file in Microsoft Word, then upload "
                "the original document (the one without `~$` in its name)."
            )
        else:
            try:
                result = run_pipeline(uploaded_file.name, file_bytes, config)
                st.session_state.result = result
            except ValueError as exc:
                st.error(f"⚠️ **Could not process your file.**\n\n{exc}")
            except Exception as exc:
                st.error(
                    f"⚠️ **An unexpected error occurred.**\n\n"
                    f"`{type(exc).__name__}: {exc}`\n\n"
                    "Please make sure you uploaded a valid `.docx` resume file."
                )

elif run_btn and not uploaded_file:
    st.warning("Please upload a .docx file first.")


# ---------------------------------------------------------------------------
# Display results
# ---------------------------------------------------------------------------

result: PipelineResult | None = st.session_state.result

if result is None:
    # Landing state
    st.markdown(
        """
        <div style="text-align:center; padding: 4rem 2rem;">
            <h1 style="font-size: 2.5rem; margin-bottom: 0.5rem;">📄 Resume Rewrite Agent</h1>
            <p style="font-size: 1.2rem; color: #666; max-width: 600px; margin: auto;">
                Upload your <code>.docx</code> resume, choose an optimisation mode, and get
                instant scoring, AI-powered rewrites, and a polished output document.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.stop()


# --- Tabs ------------------------------------------------------------------

tab_score, tab_parsed, tab_rewrite, tab_jd, tab_export = st.tabs([
    "📊 Resume Score",
    "📝 Parsed Data",
    "✏️ Rewrite Preview",
    "🎯 Job Match",
    "💾 Export",
])

report = result.rule_report
resume = result.parsed_resume
rewrite = result.rewrite_result

# ---- Tab 1 — Score -------------------------------------------------------
with tab_score:
    col_score, col_breakdown = st.columns([1, 2])

    with col_score:
        grade_color = {
            "A": "#27ae60", "B": "#2ecc71", "C": "#f1c40f",
            "D": "#e67e22", "F": "#e74c3c",
        }.get(report.grade, "#777")

        st.markdown(
            f"""
            <div class="score-card">
                <p class="score" style="color: {grade_color};">{report.overall_score:.0f}</p>
                <p class="grade">Grade {report.grade}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(report.summary)

    with col_breakdown:
        severity_counts = {s: 0 for s in Severity}
        for r in report.results:
            severity_counts[r.severity] += 1

        cols = st.columns(4)
        icons = {
            Severity.critical: ("🔴", "Critical"),
            Severity.warning: ("🟡", "Warnings"),
            Severity.suggestion: ("🔵", "Suggestions"),
            Severity.info: ("⚪", "Info"),
        }
        for col, sev in zip(cols, Severity):
            icon, label = icons[sev]
            col.metric(f"{icon} {label}", severity_counts[sev])

    st.divider()
    st.subheader("Detailed Findings")

    if not report.results:
        st.success("No issues found — your resume looks great!")
    else:
        for r in report.results:
            severity_badge = {
                Severity.critical: "🔴",
                Severity.warning: "🟡",
                Severity.suggestion: "🔵",
                Severity.info: "⚪",
            }[r.severity]

            with st.expander(f"{severity_badge} {r.title} — {r.section}"):
                st.write(f"**{r.message}**")
                if r.evidence:
                    st.code(r.evidence, language=None)
                if r.recommendation:
                    st.info(f"💡 {r.recommendation}")


# ---- Tab 2 — Parsed Data -------------------------------------------------
with tab_parsed:
    st.subheader(f"👤 {resume.contact.name or '(No name detected)'}")
    col1, col2, col3 = st.columns(3)
    col1.write(f"📧 {resume.contact.email or '—'}")
    col2.write(f"📞 {resume.contact.phone or '—'}")
    col3.write(f"📍 {resume.contact.location or '—'}")

    if resume.contact.links:
        st.write("🔗 " + " | ".join(resume.contact.links))

    if resume.summary:
        with st.expander("📝 Summary", expanded=True):
            st.write(resume.summary)

    if resume.experience:
        with st.expander(f"💼 Experience ({len(resume.experience)} entries)", expanded=True):
            for exp in resume.experience:
                conf_badge = "🟢" if exp.confidence >= 0.8 else "🟡" if exp.confidence >= 0.5 else "🔴"
                st.markdown(f"**{exp.title}** at **{exp.company}** {conf_badge}")
                st.caption(f"{exp.start_date} – {exp.end_date} | {exp.location}")
                for b in exp.bullets:
                    st.markdown(f"  • {b}")
                st.divider()

    if resume.education:
        with st.expander(f"🎓 Education ({len(resume.education)} entries)"):
            for edu in resume.education:
                st.markdown(f"**{edu.degree}** {'in ' + edu.major if edu.major else ''} — {edu.school}")
                st.caption(f"{edu.grad_date}  {'| GPA: ' + edu.gpa if edu.gpa else ''}")

    if resume.projects:
        with st.expander(f"🔧 Projects ({len(resume.projects)} entries)"):
            for proj in resume.projects:
                st.markdown(f"**{proj.name}**")
                if proj.description:
                    st.write(proj.description)
                for b in proj.bullets:
                    st.markdown(f"  • {b}")

    if resume.skills.technical or resume.skills.tools:
        with st.expander("🛠 Skills"):
            if resume.skills.technical:
                st.write(f"**Technical:** {', '.join(resume.skills.technical)}")
            if resume.skills.tools:
                st.write(f"**Tools:** {', '.join(resume.skills.tools)}")
            if resume.skills.languages:
                st.write(f"**Languages:** {', '.join(resume.skills.languages)}")
            if resume.skills.soft:
                st.write(f"**Soft Skills:** {', '.join(resume.skills.soft)}")

    if resume.meta.parse_warnings:
        st.warning("⚠️ Parse warnings: " + "; ".join(resume.meta.parse_warnings))
    if resume.meta.confidence_notes:
        st.info("ℹ️ " + " | ".join(resume.meta.confidence_notes))


# ---- Tab 3 — Rewrite Preview ---------------------------------------------
with tab_rewrite:
    if rewrite is None:
        st.info("LLM rewrite was disabled for this run.")
    elif not rewrite.changes:
        st.success("No fields were rewritten — original text was retained.")
    else:
        col_l, col_r = st.columns(2)
        col_l.markdown("### Original")
        col_r.markdown("### Rewritten")

        for change in rewrite.changes:
            col_l, col_r = st.columns(2)
            with col_l:
                st.caption(change.path)
                st.markdown(
                    f'<div class="diff-removed">{change.original}</div>',
                    unsafe_allow_html=True,
                )
            with col_r:
                st.caption(change.change_type)
                st.markdown(
                    f'<div class="diff-added">{change.rewritten}</div>',
                    unsafe_allow_html=True,
                )

        st.divider()
        met1, met2, met3 = st.columns(3)
        met1.metric("Fields Rewritten", rewrite.fields_rewritten)
        met2.metric("Fields Unchanged", rewrite.fields_unchanged)
        met3.metric("Fabrication Flags", len(rewrite.fabrication_flags))

        if rewrite.fabrication_flags:
            st.error("⚠️ Fabrication concerns detected:\n" + "\n".join(f"- {f}" for f in rewrite.fabrication_flags))


# ---- Tab 4 — Job Match ---------------------------------------------------
with tab_jd:
    jd_match = result.jd_match
    if jd_match is None:
        st.info("No job description was provided. Paste one in the sidebar and re-run.")
    else:
        # Match score
        score_color = "#27ae60" if jd_match.match_score >= 70 else "#f39c12" if jd_match.match_score >= 40 else "#e74c3c"
        st.markdown(
            f"""
            <div class="score-card" style="background: linear-gradient(135deg, #0f3460 0%, #16213e 100%);">
                <p class="score" style="color: {score_color};">{jd_match.match_score:.0f}%</p>
                <p class="grade">Skill Match</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_c, col_m = st.columns(2)
        with col_c:
            st.subheader("✅ Covered Skills")
            if jd_match.covered_skills:
                st.write(", ".join(jd_match.covered_skills))
            else:
                st.write("None detected")

            st.subheader("🔶 Implied Skills")
            if jd_match.implied_skills:
                st.write(", ".join(jd_match.implied_skills))
            else:
                st.write("None")

        with col_m:
            st.subheader("❌ Missing Skills")
            if jd_match.missing_skills:
                st.write(", ".join(jd_match.missing_skills))
            else:
                st.write("None — great match!")

            st.subheader("🚫 Do Not Claim")
            if jd_match.do_not_claim:
                st.write(", ".join(jd_match.do_not_claim))
            else:
                st.write("—")

        if jd_match.tailored_summary_suggestions:
            st.divider()
            st.subheader("💡 Tailoring Suggestions")
            for s in jd_match.tailored_summary_suggestions:
                st.write(f"• {s}")

        if jd_match.bullet_emphasis_suggestions:
            st.subheader("📌 Bullet Emphasis")
            for s in jd_match.bullet_emphasis_suggestions:
                st.write(f"• {s}")

        if jd_match.interview_focus_areas:
            st.subheader("🎤 Interview Focus Areas")
            for area in jd_match.interview_focus_areas:
                st.write(f"• {area}")


# ---- Tab 5 — Export -------------------------------------------------------
with tab_export:
    st.subheader("Download Your Results")

    final_resume = rewrite.resume if rewrite else resume

    col_d1, col_d2, col_d3 = st.columns(3)

    # .docx download
    with col_d1:
        if result.output_docx_path and Path(result.output_docx_path).exists():
            docx_bytes = Path(result.output_docx_path).read_bytes()
            st.download_button(
                "📄 Download Resume (.docx)",
                data=docx_bytes,
                file_name=Path(result.output_docx_path).name,
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        else:
            st.warning("No .docx rendered. Run `python scripts/seed_templates.py` first.")

    # Extracted JSON
    with col_d2:
        resume_json = final_resume.model_dump_json(indent=2)
        st.download_button(
            "📊 Download Extracted JSON",
            data=resume_json,
            file_name="resume_extracted.json",
            mime="application/json",
            use_container_width=True,
        )

    # Change report
    with col_d3:
        change_data = {
            "original": resume.model_dump(),
            "rewritten": final_resume.model_dump() if rewrite else None,
            "rule_report": report.model_dump(),
            "changes": [c.model_dump() for c in result.change_report],
            "jd_match": result.jd_match.model_dump() if result.jd_match else None,
        }
        st.download_button(
            "📋 Download Change Report",
            data=json.dumps(change_data, indent=2, default=str),
            file_name="change_report.json",
            mime="application/json",
            use_container_width=True,
        )

    st.divider()
    st.subheader("📈 Summary Statistics")
    stat1, stat2, stat3, stat4 = st.columns(4)
    stat1.metric("Score", f"{report.overall_score:.0f}/100")
    stat2.metric("Issues Found", len(report.results))
    stat3.metric("Fields Changed", rewrite.fields_rewritten if rewrite else 0)
    stat4.metric("JD Match", f"{result.jd_match.match_score:.0f}%" if result.jd_match else "N/A")
