# Ask-the-Data: Pharmaceutical NL-to-SQL Analytics Assistant

**Live Demo:** [Launch the Streamlit App →](https://cwtn542qesjgqxkpmtsg4a.streamlit.app/)

An interactive **Natural Language-to-SQL (NL-to-SQL)** analytics assistant built for pharmaceutical commercial and healthcare data workflows. Inspired by enterprise analytics use cases at **Chiesi USA**, this app lets non-technical stakeholders ask plain-English business questions, inspect the generated SQL, execute queries locally against a relational DuckDB warehouse, and review results in real time.

---

## Key Features

- **Natural Language to SQL Translation:** Powered by the **Google Gemini API** (`google-genai`) grounded with explicit schema metadata (`data/schema_definitions.json`) to minimize hallucinations and enforce accurate joins.
- **Fast Local Analytical Engine:** Executes generated SQL directly against a relational **DuckDB** database (`hcps`, `products`, and commercial interaction tables) with zero external warehouse overhead.
- **3-Tab Recruiter-Ready UI:**
  - **Ask the Data:** Plain-English prompt input, generated SQL transparency panel, live DuckDB result table, and visual summaries.
  - **Schema Explorer:** Interactive view of database tables, column definitions, and relationships so users understand what can be queried.
  - **Evaluation / Guardrails:** Structured review workflow for validating AI-generated SQL outputs before trusting downstream business insights.
- **Secure Cloud Deployment:** Configured for **Streamlit Community Cloud** using `st.secrets` and environment variables, with `.gitignore` rules keeping API keys and local `.env` files out of version control.

---

## Architecture Overview

```text
User Question (Streamlit UI)
        │
        ▼
Schema Metadata Layer (data/schema_definitions.json)
        │
        ▼
Google Gemini API (NL-to-SQL Generation)
        │
        ▼
DuckDB Execution Engine (data/pharma_analytics.duckdb)
        │
        ▼
Results Table + Transparent SQL Audit View
```

---

## Human-in-the-Loop (HITL) Evaluation

Because commercial healthcare analytics requires high precision, this assistant is designed around a **Human-in-the-Loop** validation workflow rather than blind automation:

1. **SQL Transparency by Default:** Every generated query is displayed alongside its output so analysts can verify `JOIN` logic, `WHERE` filters, aggregations, and date ranges before acting on a number.
2. **Schema Grounding:** The prompt context restricts Gemini to documented tables and columns defined in `schema_definitions.json`, flagging ambiguous or out-of-scope requests instead of fabricating fields.
3. **Iterative QA Workflow:** Users can spot-check edge cases (e.g., HCP specialty rollups, product-level totals, and missing values) and refine phrasing or business definitions directly based on observed SQL accuracy.
4. **Portfolio Roadmap:** Planned enhancements include automated read-only SQL validation checks, a thumbs-up/thumbs-down feedback log for query accuracy tracking, and a curated benchmark suite of pharmaceutical KPI questions.

---

## Tech Stack

- **Frontend / Hosting:** Streamlit, Streamlit Community Cloud
- **Database:** DuckDB (relational pharma dataset)
- **LLM / NL-to-SQL:** Google Gemini API (`google-genai`)
- **Data & Utilities:** Python, Pandas, NumPy, Faker, `python-dotenv`

---

## Running Locally

### 1. Clone the repository
```bash
git clone [https://github.com/Joshe4512/-ask-the-data-pharma-nl-to-sql-assistant.git](https://github.com/Joshe4512/-ask-the-data-pharma-nl-to-sql-assistant.git)
cd -ask-the-data-pharma-nl-to-sql-assistant
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure your API key
Create a `.env` file in the project root (excluded from Git via `.gitignore`):
```env
GEMINI_API_KEY="your_gemini_api_key_here"
```

### 4. Launch the app
```bash
streamlit run app.py
```

---

## Project Structure

```text
├── app.py                        # Streamlit 3-tab web interface
├── nl_to_sql.py                  # Gemini NL-to-SQL pipeline & DuckDB execution logic
├── requirements.txt              # Python dependencies for local & cloud deployment
├── .gitignore                    # Excludes .env, secrets, and local artifacts
└── data/
    ├── schema_definitions.json   # Table/column metadata used to ground the LLM
    └── pharma_analytics.duckdb   # Relational synthetic pharmaceutical database
```

---

## Author

**Joshua Evans**  
Computer Science & Business Information Technology — North Carolina A&T State University  
[GitHub](https://github.com/Joshe4512) · [LinkedIn](https://www.linkedin.com/in/joshua-evans-39a164397)
