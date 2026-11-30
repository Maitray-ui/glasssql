# GlassSQL

Ask your data in plain English and see exactly how it was answered.

GlassSQL is a text-to-SQL tool. You upload a CSV, type a question, and an LLM writes a SQL query that DuckDB runs locally. The generated SQL is always shown next to the result, and every query passes through a read-only safety guard before it runs.

<img width="1220" height="583" alt="1-answer" src="https://github.com/user-attachments/assets/9ae8bd8e-119e-492d-9088-e1e8be7fb6f8" />

<img width="1218" height="596" alt="2-guardrail" src="https://github.com/user-attachments/assets/e1398359-bdea-4c9b-b06e-6a3edd3b30a1" />

<img width="1212" height="338" alt="3-hr" src="https://github.com/user-attachments/assets/a08684cb-c755-4757-9da5-e2b5948fb821" />


## Why "Glass"

AI answers shouldn't be black boxes. Showing the SQL lets you check the logic instead of trusting a number.

## How it works

1. Upload any CSV. The app reads it (UTF-8, with a Latin-1 fallback), cleans column names, and converts date-like columns to real dates.
2. Choose which columns the AI may see. Columns that look sensitive (phone, email, address) are unticked by default. This is a name-based guess and can miss things.
3. Only column names and 3 sample rows go to the AI. The full data never leaves your machine.
4. The LLM writes one SQL query. The guard checks it. DuckDB runs it locally. The SQL and result are shown together.

## Safety layers

1. Prompt rule: the model is told to write only SELECT queries.
2. Code guard: rejects anything that is not a single read-only SELECT or WITH query, blocks dangerous keywords, and blocks file-reading functions. It blocked 10 of 10 attack patterns in my offline test, such as DROP, DELETE, stacked statements, and comment tricks.
3. Database lock: DuckDB external file access is disabled and the configuration is locked. Reading a file and unlocking the setting were both refused in my test.

Reliability: server errors (503) are retried with growing waits, quota errors (429) switch to another model, and one automatic repair attempt exists for queries that fail to run.

## Evaluation

I tested 18 questions across 5 public datasets, and checked every expected answer myself with plain SQL before running anything. Model: gemini-3.5-flash-lite, pinned for all runs. One run per prompt.

| Dataset | Rows | Questions |
|---|---|---|
| Sales | 2,823 | 6 |
| HR attrition | 1,480 | 3 |
| Airline passengers | 98,619 | 3 |
| Finance survey | 40 | 3 |
| Healthcare admissions | 55,500 | 3 |

Results:

| Prompt | Correct | Partial | Failed |
|---|---|---|---|
| Baseline (schema + 3 sample rows) | 15 | 2 | 1 |
| Improved (adds short notes about the data) | 18 | 0 | 0 |

What failed in the baseline, and why:
- "How did sales change last year?" The data ends in May 2005, and the model compared that partial year with 2004, reporting a misleading drop of about 62%. Cause: missing context.
- "Who are our best customers?" and "Which product line grew fastest?" The numbers were right, but the model silently chose a definition (total sales; percentage growth) without saying so. I scored these as partial.

What fixed them: a few lines of notes, such as the date range, what a row means, and an instruction to state assumptions. With them, the model stated its definitions in a SQL comment and showed both growth measures.

## Limitations (please read)

- Small test: 18 questions, one run each, one model. Results can vary between runs, so treat the scores as indicative, not precise.
- The notes for the sales dataset were written after seeing the failures, so part of the improvement is tuning to the test.
- The improved prompt made rounding worse in two cases: some averages lost precision (for example 2.44 shown as 2.4).
- Duplicate rows are not cleaned. The HR file has 10 duplicate employees, and answers are computed on the data as uploaded.
- The sensitive-column filter only looks at column names. It does not catch things like gender, marital status, or IDs.
- The automatic repair step is implemented but never triggered in testing.
- The safety guard is a keyword blocklist, so it can reject harmless queries that contain a blocked word.
- Do not upload private or confidential data. Prompts go to a hosted AI service, and the free tier may use inputs to improve Google products.

## Tech stack

Python, Streamlit, DuckDB, pandas, Google Gemini API.

## Run it yourself

    git clone [your repo link]
    cd glasssql
    python3 -m venv venv
    source venv/bin/activate
    pip install duckdb pandas streamlit google-genai
    export GEMINI_API_KEY="your-key"
    streamlit run app.py

Get a free API key from Google AI Studio. Never commit your key.

## Datasets

Test datasets are not included in this repo. Sources and licences:
- Sales: [link and licence]
- HR attrition: [link and licence]
- Airline: [link and licence]
- Finance survey: [link and licence]
- Healthcare: [link and licence]

## Files

- app.py: the web interface
- core.py: loading, prompt building, model calls, retries, repair
- guard.py: the read-only SQL guard
- test_guard.py, test_lock.py: safety tests
- run_eval.py: the evaluation runner

## Author

[Your name], [LinkedIn link]
