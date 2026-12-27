import os
import json
import pandas as pd
import streamlit as st

from nl_to_sql import (
    AUDIT_LOG_PATH,
    SCHEMA_PATH,
    execute_and_validate,
    load_schema,
    log_audit_event,
    summarize_results,

)
st.set_page_config(
    page_title="Chiesi AI Analytics Assistant",
    page_icon="🩺",
    layout="wide",
)

st.title("🩺 Ask the Data: Pharma NL-to-SQL Assistant")
st.caption(
    "Prototype for responsible AI analytics — translating natural language into read-only DuckDB SQL with human-in-the-loop review."
)

# Sidebar sample prompts for quick demos
st.sidebar.header("Sample Stakeholder Questions")
sample_questions = [
    "Which 5 Pulmonology HCPs generated the highest total gross revenue?",
    "Compare total units prescribed and gross revenue by therapeutic area in 2026.",
    "Which territory has the highest Specialty Pharmacy revenue?",
    "Show monthly gross revenue trends for AeroClear in 2025 and 2026.",
    "Which key account HCOs have the most Tier 1 HCPs?",
]
for q in sample_questions:
    if st.sidebar.button(q, use_container_width=True):
        st.session_state["question_input"] = q

tab1, tab2, tab3 = st.tabs([
    "Ask the Data",
    "Human-in-the-Loop Audit Log",
    "Data Dictionary & Schema",
])

# ---------------------------------------------------------
# Tab 1: Ask the Data
# ---------------------------------------------------------
with tab1:
    question = st.text_input(
        "Ask a business question about HCPs, HCOs, territories, products, or prescriptions:",
        key="question_input",
        placeholder="e.g., Which Southeast territory products grew most in Q3 2026?",
    )

    run_clicked = st.button("Generate & Run SQL", type="primary")

    if run_clicked and question.strip():
        with st.spinner("Generating SQL and validating against DuckDB..."):
            result = execute_and_validate(question.strip())
            summary = ""
            if not result["error"] and result["df"] is not None:
                summary = summarize_results(question.strip(), result["sql"], result["df"])
            st.session_state["last_result"] = result
            st.session_state["last_summary"] = summary

    last_result = st.session_state.get("last_result")
    last_summary = st.session_state.get("last_summary", "")

    if last_result:
        st.subheader("Generated SQL (Read-Only)")
        st.code(last_result["sql"] or "-- No SQL generated", language="sql")

        for warning in last_result.get("warnings", []):
            st.warning(warning)

        if last_result["error"]:
            st.error(last_result["error"])
        else:
            df = last_result["df"]
            col1, col2 = st.columns(2)
            col1.metric("Rows Returned", len(df))
            col2.metric("Columns", len(df.columns))

            st.subheader("Query Results")
            st.dataframe(df, use_container_width=True)

            if not df.empty:
                st.download_button(
                    label="Download Results (CSV)",
                    data=df.to_csv(index=False).encode("utf-8"),
                    file_name="query_results.csv",
                    mime="text/csv",
                )

            st.subheader("Executive Summary")
            st.info(last_summary)

        # Human-in-the-loop review controls
        st.divider()
        st.subheader("Analyst Review & Guardrail Feedback")
        notes = st.text_input(
            "Review notes (optional — document hallucinations, missing filters, or caveats):",
            key="review_notes",
        )
        c1, c2 = st.columns(2)
        with c1:
            if st.button("Approve as Accurate", use_container_width=True):
                log_audit_event(
                    question=last_result["question"],
                    sql=last_result["sql"],
                    status="APPROVED",
                    notes=notes,
                )
                st.success("Logged as APPROVED in data/audit_log.csv.")
        with c2:
            if st.button("Flag for Analyst Review", use_container_width=True):
                log_audit_event(
                    question=last_result["question"],
                    sql=last_result["sql"],
                    status="FLAGGED",
                    notes=notes or "Needs manual verification",
                )
                st.warning("Logged as FLAGGED in data/audit_log.csv.")

# ---------------------------------------------------------
# Tab 2: Audit Log
# ---------------------------------------------------------
with tab2:
    st.subheader("Human-in-the-Loop Audit Log")
    if os.path.exists(AUDIT_LOG_PATH):
        audit_df = pd.read_csv(AUDIT_LOG_PATH)
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Reviews", len(audit_df))
        m2.metric("Approved", int((audit_df["status"] == "APPROVED").sum()))
        m3.metric("Flagged", int((audit_df["status"] == "FLAGGED").sum()))
        st.dataframe(audit_df.iloc[::-1], use_container_width=True)
    else:
        st.info("No audit entries yet. Run a query on Tab 1 and approve or flag it.")

# ---------------------------------------------------------
# Tab 3: Data Dictionary
# ---------------------------------------------------------
with tab3:
    st.subheader("Schema & Business Glossary")
    if os.path.exists(SCHEMA_PATH):
        schema = load_schema()
        for table_name, meta in schema.items():
            with st.expander(f"{table_name} — {meta['description']}", expanded=False):
                rows = [
                    {"column": col, "definition": desc}
                    for col, desc in meta["columns"].items()
                ]
                st.table(pd.DataFrame(rows))
    else:
        st.warning("schema_definitions.json not found.")