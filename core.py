import json
import re
import time
import warnings

import duckdb
import pandas as pd
from google import genai
from google.genai import types

from guard import check_sql

MODELS = ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.8-flash"]
FENCE = "`" * 3
MAX_SERVER_RETRIES = 2
SENSITIVE_HINTS = ["phone", "mobile", "email", "address", "contact",
                   "ssn", "passport", "aadhaar", "aadhar", "password", "birth"]


def make_client():
    try:
        return genai.Client(http_options=types.HttpOptions(
            timeout=30000,
            retry_options=types.HttpRetryOptions(attempts=1)))
    except Exception:
        return genai.Client(http_options=types.HttpOptions(timeout=30000))


def read_csv_any(source):
    """Read a CSV as UTF-8, falling back to latin-1 (the encoding problem from Day 1)."""
    for enc in ("utf-8", "latin-1"):
        try:
            if hasattr(source, "seek"):
                source.seek(0)
            return pd.read_csv(source, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not read the file as a CSV.")


def clean_columns(columns):
    cleaned, seen = [], {}
    for c in columns:
        name = re.sub(r"\W+", "_", str(c).strip()).strip("_") or "column"
        if name[0].isdigit():
            name = "c_" + name
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name}_{seen[name]}"
        cleaned.append(name)
    return cleaned


def auto_dates(df):
    """Convert text columns that are clearly dates into real dates."""
    df = df.copy()
    converted = []
    for col in df.columns:
        if (not pd.api.types.is_numeric_dtype(df[col])) and (not pd.api.types.is_datetime64_any_dtype(df[col])) and re.search(r"date|time|_at$", col, re.I):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().mean() >= 0.9:
                df[col] = parsed
                converted.append(col)
    return df, converted


def sensitive_columns(columns):
    return [c for c in columns if any(h in c.lower() for h in SENSITIVE_HINTS)]


def build_database(df, selected):
    """Put ONLY the selected columns into DuckDB, then lock the database."""
    con = duckdb.connect()
    con.register("src", df[selected])
    con.execute("CREATE TABLE data AS SELECT * FROM src")
    con.unregister("src")
    try:
        con.execute("SET enable_external_access = false")
        con.execute("SET lock_configuration = true")
        lock_ok = True
    except Exception:
        lock_ok = False
    return con, lock_ok


def build_prompt(con, notes=""):
    schema = con.execute("DESCRIBE data").fetchdf()
    schema_text = "\n".join(f"- {r.column_name} ({r.column_type})" for r in schema.itertuples())
    sample_text = con.execute("SELECT * FROM data LIMIT 3").fetchdf().to_string(index=False)
    notes_block = ""
    if notes.strip():
        notes_block = f"\nNotes about the data (from the user):\n{notes.strip()}\n"
    return f"""You are an expert DuckDB SQL writer.

Table: data
Columns:
{schema_text}

Sample rows:
{sample_text}
{notes_block}
Rules:
- Return ONE SQL query only. No explanation. No markdown.
- Use only the table data and the columns listed above.
- Only write SELECT queries.
- If the question cannot be answered with these columns, return exactly: CANNOT_ANSWER
"""


def call_model(client, prompt):
    """Returns (text, model, codes). 5xx: retry with backoff. 429 or other: next model."""
    codes = []
    for model in MODELS:
        for attempt in range(MAX_SERVER_RETRIES + 1):
            try:
                resp = client.models.generate_content(model=model, contents=prompt)
                return (resp.text or ""), model, codes
            except Exception as e:
                code = getattr(e, "code", None)
                codes.append(code)
                if code in (500, 502, 503, 504):
                    time.sleep(2 * (attempt + 1))
                    continue
                break
    return None, None, codes


def clean_sql(text):
    return text.replace(FENCE + "sql", "").replace(FENCE, "").strip()


def run_query(con, sql):
    """The guard ALWAYS runs before execution."""
    ok, reason = check_sql(sql)
    if not ok:
        return None, reason, "blocked"
    try:
        return con.cursor().execute(sql).fetchdf(), None, "ok"
    except Exception as e:
        return None, str(e)[:300], "error"


def answer_question(client, con, base_prompt, question):
    res = {"question": question, "model": None, "sql": None, "status": None,
           "df": None, "error": None, "repaired": False, "codes": []}

    text, model, codes = call_model(client, base_prompt + f"\nQuestion: {question}\nSQL:")
    res["codes"] = codes
    if text is None:
        res["status"] = "no_model"
        return res

    sql = clean_sql(text)
    res["model"], res["sql"] = model, sql
    if sql.upper().startswith("CANNOT_ANSWER"):
        res["status"] = "cannot_answer"
        return res

    df, err, status = run_query(con, sql)

    # One repair attempt, only when the query ran and errored (never for guard blocks)
    if status == "error":
        res["repaired"] = True
        fix_prompt = base_prompt + f"""
Question: {question}
Your previous SQL:
{sql}
It failed with this error:
{err}
Return a corrected SQL query only.
SQL:"""
        text2, model2, codes2 = call_model(client, fix_prompt)
        res["codes"] += codes2
        if text2:
            sql2 = clean_sql(text2)
            res["sql"], res["model"] = sql2, model2
            if sql2.upper().startswith("CANNOT_ANSWER"):
                res["status"], res["error"] = "cannot_answer", None
                return res
            df, err, status = run_query(con, sql2)

    res["df"], res["error"], res["status"] = df, err, status
    return res


def log_result(res, **extra):
    entry = {k: v for k, v in res.items() if k != "df"}
    entry["rows"] = None if res["df"] is None else len(res["df"])
    entry["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    entry.update(extra)
    with open("queries_log.jsonl", "a") as f:
        f.write(json.dumps(entry, default=str) + "\n")
