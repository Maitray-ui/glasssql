import json
import time
import duckdb
from google import genai
from guard import check_sql

MODELS = ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.8-flash"]
FENCE = "`" * 3
MAX_SERVER_RETRIES = 2

from google.genai import types
try:
    client = genai.Client(http_options=types.HttpOptions(
        timeout=30000,
        retry_options=types.HttpRetryOptions(attempts=1)))
except Exception:
    client = genai.Client(http_options=types.HttpOptions(timeout=30000))
con = duckdb.connect()
con.execute("""
    CREATE TABLE sales AS
    SELECT * EXCLUDE (ORDERDATE, PHONE, ADDRESSLINE1, ADDRESSLINE2, CONTACTLASTNAME, CONTACTFIRSTNAME),
           strptime(ORDERDATE, '%m/%d/%Y %H:%M')::DATE AS ORDER_DATE
    FROM read_csv_auto('data_clean.csv')
""")

# Layer 3: lock DuckDB itself (after the data is loaded)
try:
    con.execute("SET enable_external_access = false")
    con.execute("SET lock_configuration = true")
    print("[lock] DuckDB external file access disabled.")
except Exception as e:
    print("[lock] Could not apply DuckDB lock:", str(e)[:100])

schema = con.execute("DESCRIBE sales").fetchdf()
schema_text = "\n".join(f"- {r.column_name} ({r.column_type})" for r in schema.itertuples())
sample_text = con.execute("SELECT * FROM sales LIMIT 3").fetchdf().to_string(index=False)

PROMPT = f"""You are an expert DuckDB SQL writer.

Table: sales
Columns:
{schema_text}

Sample rows:
{sample_text}

Rules:
- Return ONE SQL query only. No explanation. No markdown.
- Use only the table sales and the columns listed above.
- Only write SELECT queries.
- SALES is revenue. For dates use ORDER_DATE, or YEAR_ID, QTR_ID, MONTH_ID.
- If the question cannot be answered with these columns, return exactly: CANNOT_ANSWER
"""


def call_model(prompt):
    """Try each model in order. Returns (text, model) or (None, None)."""
    for model in MODELS:
        for attempt in range(MAX_SERVER_RETRIES + 1):
            try:
                resp = client.models.generate_content(model=model, contents=prompt)
                return (resp.text or ""), model
            except Exception as e:
                code = getattr(e, "code", None)
                if code in (500, 502, 503, 504):
                    wait = 2 * (attempt + 1)
                    print(f"  ({model}: server busy {code}, retrying in {wait}s)")
                    time.sleep(wait)
                    continue
                if code == 429:
                    print(f"  ({model}: quota hit 429, switching model)")
                else:
                    print(f"  ({model}: error {code}, switching model)")
                break
    return None, None


def clean_sql(text):
    text = text.replace(FENCE + "sql", "").replace(FENCE, "")
    return text.strip()


def run_query(sql):
    """Guard first, then execute. Returns (dataframe, error_text, status)."""
    ok, reason = check_sql(sql)
    if not ok:
        return None, f"BLOCKED by guard: {reason}", "blocked"
    try:
        return con.execute(sql).fetchdf(), None, "ok"
    except Exception as e:
        return None, str(e)[:300], "error"


def log(entry):
    with open("queries_log.jsonl", "a") as f:
        f.write(json.dumps(entry) + "\n")


def answer(question):
    entry = {"question": question, "model": None, "sql": None,
             "status": None, "repaired": False}

    text, model = call_model(PROMPT + f"\nQuestion: {question}\nSQL:")
    if text is None:
        print("All models failed. Try again in a few minutes.")
        entry["status"] = "no_model"
        log(entry)
        return

    sql = clean_sql(text)
    entry["model"], entry["sql"] = model, sql
    print(f"\n[model: {model}]\nSQL:\n{sql}\n")

    if sql == "CANNOT_ANSWER":
        print("The AI says it can't answer that from this data.")
        entry["status"] = "cannot_answer"
        log(entry)
        return

    df, err, status = run_query(sql)

    # Self-fix: one repair attempt, only for execution errors (not guard blocks)
    if status == "error":
        print("SQL failed:", err)
        print("Asking the AI to repair its query (one attempt)...")
        fix_prompt = PROMPT + f"""
Question: {question}
Your previous SQL:
{sql}
It failed with this error:
{err}
Return a corrected SQL query only.
SQL:"""
        text2, model2 = call_model(fix_prompt)
        entry["repaired"] = True
        if text2:
            sql2 = clean_sql(text2)
            print(f"\n[repair by {model2}]\nSQL:\n{sql2}\n")
            if sql2 == "CANNOT_ANSWER":
                status, err = "cannot_answer", "AI gave up after the error."
            else:
                df, err, status = run_query(sql2)
                entry["sql"] = sql2

    if status == "ok":
        print(df)
    else:
        print("Could not produce an answer:", err)
    entry["status"] = status
    log(entry)


while True:
    q = input("\nQuestion (or 'quit'): ").strip()
    if q.lower() == "quit":
        break
    if q:
        answer(q)
