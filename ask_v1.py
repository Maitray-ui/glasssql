import time
import duckdb
from google import genai

MODELS = ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.8-flash"]
FENCE = "`" * 3

client = genai.Client()
con = duckdb.connect()
con.execute("""
    CREATE TABLE sales AS
    SELECT * EXCLUDE (ORDERDATE, PHONE, ADDRESSLINE1, ADDRESSLINE2, CONTACTLASTNAME, CONTACTFIRSTNAME),
           strptime(ORDERDATE, '%m/%d/%Y %H:%M')::DATE AS ORDER_DATE
    FROM read_csv_auto('data_clean.csv')
""")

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

def ask_llm(question):
    full_prompt = PROMPT + f"\nQuestion: {question}\nSQL:"
    for model in MODELS:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(model=model, contents=full_prompt)
                return resp.text, model
            except Exception as e:
                print(f"  ({model} attempt {attempt + 1} failed: {str(e)[:60]})")
                time.sleep(attempt + 1)
    return None, None

def clean_sql(text):
    text = text.replace(FENCE + "sql", "").replace(FENCE, "")
    return text.strip()

while True:
    q = input("\nQuestion (or 'quit'): ").strip()
    if q.lower() == "quit":
        break
    if not q:
        continue
    text, model = ask_llm(q)
    if text is None:
        print("All models failed. Try again in a few minutes.")
        continue
    sql = clean_sql(text)
    print(f"\n[model: {model}]\nSQL:\n{sql}\n")
    if sql == "CANNOT_ANSWER":
        print("The AI says it can't answer that from this data.")
        continue
    try:
        print(con.execute(sql).fetchdf())
    except Exception as e:
        print("SQL failed:", str(e)[:300])
