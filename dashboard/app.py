"""SkillBridge KSA -- Streamlit dashboard.

Thin UI layer: imports only skillbridge.*, streamlit, plotly, and pandas.
No analytics/scoring logic lives here -- every number shown comes straight
out of a ``skillbridge.scoring`` / ``skillbridge.recommend`` /
``skillbridge.evaluation`` call; this module only shapes DataFrames into
tables/figures and lays out the page.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from skillbridge.config import CATEGORIES, DB_PATH, ROOT, SAMPLE_DIR
from skillbridge.db import get_engine, session_scope
from skillbridge.evaluation import evaluate_classification, evaluate_extraction
from skillbridge.extraction import KeywordSkillExtractor
from skillbridge.recommend import recommend_for_student
from skillbridge.scoring import (
    Frames,
    curriculum_coverage,
    load_frames,
    skill_demand,
    skill_gaps,
    top_categories,
    top_missing,
)
from skillbridge.taxonomy import build_alias_index, load_aliases, load_taxonomy

st.set_page_config(page_title="SkillBridge KSA — جسر المهارات", layout="wide")

EVAL_REPORT_PATH = ROOT / "docs" / "evaluation-report.md"
LABELED_EVAL_PATH = SAMPLE_DIR / "labeled_eval.csv"


# --------------------------------------------------------------------------
# Data loading (cached)
# --------------------------------------------------------------------------
@st.cache_data
def _load_frames() -> Frames:
    engine = get_engine()
    with session_scope(engine) as session:
        return load_frames(session)


@st.cache_data
def _load_labeled_eval() -> pd.DataFrame:
    return pd.read_csv(LABELED_EVAL_PATH, dtype=str, keep_default_na=False)


def _bilingual_label(row: pd.Series) -> str:
    """"esco_label (label_ar)", omitting the parenthetical when there is no
    Arabic label -- pure display formatting, not a scoring rule."""
    label_ar = row.get("label_ar", "")
    esco_label = row.get("esco_label", "")
    if label_ar:
        return f"{esco_label} ({label_ar})"
    return esco_label


def _with_bilingual_label(df: pd.DataFrame, skills: pd.DataFrame) -> pd.DataFrame:
    """Left-join ``label_ar`` from the skills table onto ``df`` (which
    already has ``skill_id``/``esco_label``) for display purposes."""
    if "label_ar" in df.columns:
        return df
    return df.merge(skills[["skill_id", "label_ar"]], on="skill_id", how="left")


def _filtered_frames(frames: Frames, categories: list[str], cities: list[str]) -> Frames:
    """Subset the jobs/job_skills frames to the sidebar's selected
    categories/cities (empty selection == no filter == all). Pure row
    filtering -- the demand/coverage/gap formulas themselves stay in
    skillbridge.scoring untouched."""
    jobs = frames.jobs
    if categories:
        jobs = jobs[jobs["category"].isin(categories)]
    if cities:
        jobs = jobs[jobs["city_norm"].isin(cities)]
    job_ids = set(jobs["id"])
    job_skills = frames.job_skills[frames.job_skills["job_id"].isin(job_ids)]
    return Frames(
        jobs=jobs.reset_index(drop=True),
        job_skills=job_skills.reset_index(drop=True),
        skills=frames.skills,
        courses=frames.courses,
        course_skills=frames.course_skills,
    )


def _missing_db_error() -> None:
    st.error(
        "No SkillBridge database found at `data/skillbridge.db`. "
        "Run `python scripts/generate_sample_data.py` (if needed) and then "
        "`python scripts/run_pipeline.py` to build it, then reload this page."
    )


def main() -> None:
    st.title("SkillBridge KSA — جسر المهارات")
    st.caption(
        "Bridging Saudi job-market skill demand with curriculum coverage. "
        "ربط الطلب على المهارات في سوق العمل السعودي بتغطية المنهج الدراسي."
    )

    if not DB_PATH.exists():
        _missing_db_error()
        return

    try:
        frames = _load_frames()
    except Exception:
        _missing_db_error()
        return

    if frames.jobs.empty:
        _missing_db_error()
        return

    # ---------------- sidebar filters ----------------
    st.sidebar.header("Filters / التصفية")
    all_categories = sorted(frames.jobs["category"].unique())
    all_cities = sorted(frames.jobs["city_norm"].unique())
    selected_categories = st.sidebar.multiselect("Category / الفئة", options=all_categories)
    selected_cities = st.sidebar.multiselect("City / المدينة", options=all_cities)
    st.sidebar.caption("Filters apply to the Top Skills and By Category & City tabs.")

    filtered = _filtered_frames(frames, selected_categories, selected_cities)

    tabs = st.tabs(
        [
            "Top Skills / أعلى المهارات",
            "By Category & City",
            "Curriculum Coverage / تغطية المنهج",
            "Course → Skill Map",
            "Student Advisor / المرشد",
            "Evaluation / التقييم",
        ]
    )

    _render_top_skills(tabs[0], filtered)
    _render_by_category_city(tabs[1], filtered)
    _render_curriculum_coverage(tabs[2], frames)
    _render_course_skill_map(tabs[3], frames)
    _render_student_advisor(tabs[4], frames)
    _render_evaluation(tabs[5])


# --------------------------------------------------------------------------
# Tab 1 -- Top Skills
# --------------------------------------------------------------------------
def _render_top_skills(tab, frames: Frames) -> None:
    with tab:
        st.subheader("Top-20 skills by demand")
        st.caption("demand(s) = n_jobs_with_skill(s) / n_jobs_total, over the filtered job set.")

        demand = skill_demand(frames)
        if demand.empty or frames.jobs.empty:
            st.info("No jobs match the current filters.")
            return

        demand = _with_bilingual_label(demand, frames.skills)
        top20 = demand.head(20).copy()
        top20["demand_pct"] = top20["demand"] * 100

        fig = px.bar(
            top20.sort_values("demand_pct"),
            x="demand_pct",
            y="esco_label",
            orientation="h",
            labels={"demand_pct": "Demand (%)", "esco_label": "Skill"},
            text=top20.sort_values("demand_pct")["demand_pct"].map(lambda v: f"{v:.1f}%"),
        )
        fig.update_layout(xaxis_ticksuffix="%", height=600)
        st.plotly_chart(fig, use_container_width=True)

        table = top20[["esco_label", "label_ar", "n_jobs", "demand_pct"]].rename(
            columns={
                "esco_label": "Skill (EN)",
                "label_ar": "Skill (AR)",
                "n_jobs": "n_jobs",
                "demand_pct": "Demand %",
            }
        )
        st.dataframe(table, use_container_width=True, hide_index=True)


# --------------------------------------------------------------------------
# Tab 2 -- By Category & City
# --------------------------------------------------------------------------
def _render_by_category_city(tab, frames: Frames) -> None:
    with tab:
        st.subheader("Skill demand heatmap by category")
        overall_demand = skill_demand(frames)
        top15_ids = list(overall_demand.head(15)["skill_id"])
        top15_labels = dict(zip(overall_demand["skill_id"], overall_demand["esco_label"]))

        matrix = []
        for category in CATEGORIES:
            cat_demand = skill_demand(frames, category=category).set_index("skill_id")["demand"]
            matrix.append([float(cat_demand.get(sid, 0.0)) * 100 for sid in top15_ids])

        if top15_ids:
            fig = go.Figure(
                data=go.Heatmap(
                    z=matrix,
                    x=[top15_labels[sid] for sid in top15_ids],
                    y=CATEGORIES,
                    colorscale="Blues",
                    colorbar=dict(title="Demand %"),
                )
            )
            fig.update_layout(height=450, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No jobs match the current filters.")

        st.subheader("Demand by city for a selected skill")
        if overall_demand.empty:
            st.info("No jobs match the current filters.")
            return
        skill_options = list(zip(overall_demand["skill_id"], overall_demand["esco_label"]))
        selected_skill_id = st.selectbox(
            "Skill", options=[sid for sid, _ in skill_options],
            format_func=lambda sid: dict(skill_options)[sid],
        )
        all_cities = sorted(frames.jobs["city_norm"].unique())
        city_rows = []
        for city in all_cities:
            city_demand = skill_demand(frames, city=city).set_index("skill_id")
            demand_pct = float(city_demand.loc[selected_skill_id, "demand"]) * 100 if selected_skill_id in city_demand.index else 0.0
            n_jobs = int(city_demand.loc[selected_skill_id, "n_jobs"]) if selected_skill_id in city_demand.index else 0
            city_rows.append({"city": city, "demand_pct": demand_pct, "n_jobs": n_jobs})
        city_df = pd.DataFrame(city_rows).sort_values("demand_pct", ascending=False)

        fig2 = px.bar(
            city_df, x="city", y="demand_pct",
            labels={"demand_pct": "Demand (%)", "city": "City"},
            text=city_df["demand_pct"].map(lambda v: f"{v:.1f}%"),
        )
        fig2.update_layout(yaxis_ticksuffix="%")
        st.plotly_chart(fig2, use_container_width=True)


# --------------------------------------------------------------------------
# Tab 3 -- Curriculum Coverage
# --------------------------------------------------------------------------
def _render_curriculum_coverage(tab, frames: Frames) -> None:
    with tab:
        st.subheader("Overall curriculum coverage index")
        coverage_df, coverage_index = curriculum_coverage(frames)
        st.metric(
            "Coverage index / مؤشر التغطية",
            f"{coverage_index * 100:.1f}%",
            help="coverage_index = sum(demand(s)*covered(s)) / sum(demand(s)), over skills with demand(s) > 0.",
        )

        display_df = coverage_df.merge(frames.skills[["skill_id", "label_ar"]], on="skill_id", how="left")
        display_df["Demand %"] = display_df["demand"] * 100
        display_df["Covered"] = display_df["covered"].map(lambda c: "✓" if c else "✗")
        display_df["Covering courses"] = display_df["covering_courses"].map(
            lambda courses: ", ".join(courses) if courses else "—"
        )
        table = display_df[["esco_label", "label_ar", "Demand %", "Covered", "Covering courses"]].rename(
            columns={"esco_label": "Skill (EN)", "label_ar": "Skill (AR)"}
        ).sort_values("Demand %", ascending=False)
        st.dataframe(table, use_container_width=True, hide_index=True)

        st.subheader("Top-15 skill gaps (demand not covered by curriculum)")
        st.caption("gap(s) = demand(s) * (1 - covered(s))")
        gaps = skill_gaps(frames).head(15)
        gaps = gaps.merge(frames.skills[["skill_id", "esco_label"]], on="skill_id", how="left")
        gaps["gap_pct"] = gaps["gap"] * 100
        gaps["Covered"] = gaps["covered"].map(lambda c: "Covered" if c else "Uncovered")
        fig = px.bar(
            gaps.sort_values("gap_pct"),
            x="gap_pct", y="esco_label", orientation="h", color="Covered",
            color_discrete_map={"Covered": "#4C78A8", "Uncovered": "#E45756"},
            labels={"gap_pct": "Gap score (%)", "esco_label": "Skill"},
        )
        fig.update_layout(height=550)
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------
# Tab 4 -- Course -> Skill Map
# --------------------------------------------------------------------------
def _render_course_skill_map(tab, frames: Frames) -> None:
    with tab:
        st.subheader("Course → skill mapping")
        rows = []
        counts = []
        for _, course in frames.courses.sort_values("code").iterrows():
            mapped = frames.course_skills[frames.course_skills["course_code"] == course["code"]]
            mapped = mapped.merge(frames.skills[["skill_id", "esco_label"]], on="skill_id", how="left")
            skills_str = ", ".join(
                f"{r['esco_label']} (evidence: \"{r['evidence']}\")" for _, r in mapped.iterrows()
            )
            rows.append(
                {
                    "code": course["code"],
                    "name_en": course["name_en"],
                    "name_ar": course["name_ar"],
                    "mapped_skills": skills_str or "—",
                }
            )
            counts.append({"code": course["code"], "n_skills": len(mapped)})

        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.subheader("Skills covered per course")
        counts_df = pd.DataFrame(counts)
        fig = px.bar(counts_df, x="code", y="n_skills", labels={"code": "Course", "n_skills": "# skills mapped"})
        st.plotly_chart(fig, use_container_width=True)


# --------------------------------------------------------------------------
# Tab 5 -- Student Advisor
# --------------------------------------------------------------------------
def _render_student_advisor(tab, frames: Frames) -> None:
    with tab:
        st.subheader("Student Advisor / المرشد")
        all_codes = sorted(frames.courses["code"])
        default_codes = all_codes[:6]
        selected_codes = st.multiselect(
            "Completed courses / المقررات المكتملة", options=all_codes, default=default_codes
        )

        if not selected_codes:
            st.info("Select at least one completed course to see recommendations.")
            return

        rec = recommend_for_student(frames, selected_codes)

        st.markdown("**Student skills / مهارات الطالب**")
        student_rows = frames.skills[frames.skills["skill_id"].isin(rec.student_skill_ids)]
        st.dataframe(
            student_rows[["esco_label", "label_ar"]].rename(
                columns={"esco_label": "Skill (EN)", "label_ar": "Skill (AR)"}
            ),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("**Top-3 closest job categories / أقرب ٣ فئات وظيفية**")
        cats = rec.top_categories.copy()
        cats["compatibility_pct"] = cats["compatibility"] * 100
        fig = px.bar(
            cats, x="category", y="compatibility_pct",
            labels={"category": "Category", "compatibility_pct": "Compatibility (%)"},
            text=cats["compatibility_pct"].map(lambda v: f"{v:.0f}%"),
        )
        fig.update_layout(yaxis_ticksuffix="%")
        st.plotly_chart(fig, use_container_width=True)

        def _labels_for(ids: list[str]) -> str:
            rows = frames.skills[frames.skills["skill_id"].isin(ids)]
            return ", ".join(_bilingual_label(r) for _, r in rows.iterrows()) or "—"

        for _, row in cats.iterrows():
            st.write(
                f"**{row['category']}** — {row['compatibility_pct']:.0f}% match. "
                f"Matched: {_labels_for(row['matched_skills'])}. "
                f"Missing: {_labels_for(row['missing_skills'])}."
            )

        st.markdown("**Top-5 highest-value missing skills / أعلى ٥ مهارات مفقودة قيمة**")
        missing = rec.top_missing_skills.merge(
            frames.skills[["skill_id", "label_ar"]], on="skill_id", how="left"
        )
        st.dataframe(
            missing[["esco_label", "label_ar", "value", "why"]].rename(
                columns={"esco_label": "Skill (EN)", "label_ar": "Skill (AR)", "value": "Value", "why": "Why"}
            ),
            use_container_width=True,
            hide_index=True,
        )

        st.markdown("**Explanations / التوضيحات**")
        for sentence in rec.explanations:
            st.markdown(f"- {sentence}")


# --------------------------------------------------------------------------
# Tab 6 -- Evaluation
# --------------------------------------------------------------------------
def _render_evaluation(tab) -> None:
    with tab:
        st.subheader("Evaluation report / تقرير التقييم")
        if EVAL_REPORT_PATH.exists():
            st.markdown(EVAL_REPORT_PATH.read_text(encoding="utf-8"))
        else:
            st.warning(
                "No evaluation report found. Run `python scripts/run_evaluation.py` "
                "to generate `docs/evaluation-report.md`."
            )

        st.subheader("Live metrics on the labeled evaluation set")
        try:
            labeled_df = _load_labeled_eval()
        except FileNotFoundError:
            st.warning(f"Labeled evaluation set not found at `{LABELED_EVAL_PATH}`.")
            return

        taxonomy = load_taxonomy()
        aliases = load_aliases(taxonomy=taxonomy)
        alias_index = build_alias_index(taxonomy, aliases)
        extractor = KeywordSkillExtractor(alias_index)

        extraction = evaluate_extraction(extractor, labeled_df)
        classification = evaluate_classification(labeled_df, taxonomy, extractor=extractor)

        col1, col2, col3 = st.columns(3)
        col1.metric("Extraction F1", f"{extraction.f1 * 100:.1f}%", help=f"TP={extraction.n_tp}, predicted={extraction.n_pred}, true={extraction.n_true}")
        col2.metric("Extraction precision", f"{extraction.precision * 100:.1f}%")
        col3.metric("Extraction recall", f"{extraction.recall * 100:.1f}%")

        col4, col5 = st.columns(2)
        col4.metric("Classification accuracy", f"{classification.accuracy * 100:.1f}%", help=f"n={classification.n}")
        col5.metric("Evaluated rows", classification.n)


if __name__ == "__main__":
    main()
