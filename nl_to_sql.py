import csv
import json
import os
import re
from datetime import datetime

import duckdb
from dotenv import load_dotenv
from google import genai

load_dotenv()

DB_PATH = os.path.join("data", "pharma_analytics.duckdb")
SCHEMA_PATH = os.path.join("data", "schema_definitions.json")
AUDIT_LOG_PATH = os.path.join("data", "audit_log.csv")

# Initialize Gemini client (reads GEMINI_API_KEY from .env)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_NAME = "gemini-3.5-flash-lite"

# Disallowed SQL keywords for read-only safety guardrail
FORBIDDEN_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


def load_schema() -> dict:
    """Load the business glossary / schema definitions."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_schema_prompt(schema: dict) -> str:
    """Format the JSON schema into a clean prompt block for the LLM."""
    lines = []
    for table_name, meta in schema.items():
        lines.append(f"Table: {table_name} — {meta['description']}")
        for col, desc in meta["columns"].items():
            lines.append(f"  - {col}: {desc}")
        lines.append("")
    return "\n".join(lines)


def clean_sql_output(raw_text: str) -> str:
    """Strip markdown code fences if the LLM wraps the SQL in ```sql ... ```."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:sql)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip().rstrip(";")


def validate_sql_safety(sql: str) -> tuple[bool, str]:
    """Ensure the generated SQL is a single read-only SELECT or WITH query."""
    if not sql:
        return False, "Empty SQL query generated."

    if FORBIDDEN_KEYWORDS.search(sql):
        return False, "Blocked by safety guardrail: Query contains non-read-only SQL keywords."

    starts_valid = sql.lstrip().upper().startswith(("SELECT", "WITH"))
    if not starts_valid:
        return False, "Blocked by safety guardrail: Only SELECT or WITH (CTE) queries are permitted."

    return True, "Safe"


def generate_sql(question: str) -> str:
    """Translate a natural-language business question into DuckDB SQL."""
    schema_text = build_schema_prompt(load_schema())
    prompt = f"""
You are an expert pharmaceutical data analyst writing DuckDB SQL.
Use ONLY the tables and columns defined below. Do NOT invent columns or tables.

SCHEMA:
{schema_text}

RULES:
1. Return ONLY a single valid DuckDB SQL query (SELECT or WITH CTE).
2. Do NOT include explanations, markdown formatting, or code fences.
3. For dates, rx_date is stored as a YYYY-MM-DD string (use CAST(rx_date AS DATE) if doing date math).
4. Limit large unaggregated result sets to 50 rows unless the user asks for a specific number.

BUSINESS QUESTION:
{question}
"""
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )
    return clean_sql_output(response.text)


def execute_and_validate(question: str) -> dict:
    """
    Full NL-to-SQL pipeline:
    1. Generate SQL
    2. Check safety guardrail
    3. Run against DuckDB
    4. Flag empty results or errors
    """
    result = {
        "question": question,
        "sql": "",
        "df": None,
        "error": None,
        "warnings": [],
    }

    try:
        sql = generate_sql(question)
        result["sql"] = sql

        is_safe, reason = validate_sql_safety(sql)
        if not is_safe:
            result["error"] = reason
            return result

        con = duckdb.connect(DB_PATH, read_only=True)
        df = con.execute(sql).df()
        con.close()

        result["df"] = df
        if df.empty:
            result["warnings"].append(
                "Query returned 0 rows. Verify date ranges, filters, or spelling before sharing."
            )

    except Exception as e:
        result["error"] = f"Execution error: {str(e)}"

    return result


def summarize_results(question: str, sql: str, df) -> str:
    """Generate a concise 2-3 sentence business summary grounded strictly in the query output."""
    if df is None or df.empty:
        return "No data returned to summarize. Human review recommended."

    preview = df.head(10).to_string(index=False)
    prompt = f"""
You are a pharmaceutical analytics assistant.
Summarize the query results below in 2-3 crisp, factual sentences answering the user's question.
Do NOT invent numbers not present in the table.

Question: {question}
SQL Used: {sql}
Top Results (up to 10 rows):
{preview}
"""
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
    )
    return response.text.strip()


def log_audit_event(question: str, sql: str, status: str, notes: str = ""):
    """Append human-in-the-loop review decisions to audit_log.csv."""
    file_exists = os.path.isfile(AUDIT_LOG_PATH)
    with open(AUDIT_LOG_PATH, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "question", "sql", "status", "notes"])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            question,
            sql,
            status,
            notes,
        ])


if __name__ == "__main__":
    # Quick terminal test
    test_q = "Which 5 Pulmonology HCPs generated the highest total gross revenue?"
    print(f"Testing question: {test_q}\n")
    out = execute_and_validate(test_q)
    print("Generated SQL:\n", out["sql"], "\n")
    if out["error"]:
        print("ERROR:", out["error"])
    else:
        print("Results:\n", out["df"], "\n")
        print("Summary:\n", summarize_results(test_q, out["sql"], out["df"]))