import sys
import duckdb
import core

df = core.read_csv_any(sys.argv[1])
df.columns = core.clean_columns(df.columns)
df, _ = core.auto_dates(df)

con = duckdb.connect()
con.register("src", df)
con.execute("CREATE TABLE data AS SELECT * FROM src")

print(con.execute("DESCRIBE data").fetchdf()[["column_name", "column_type"]])
print(len(df), "rows")

while True:
    q = input("\nYour SQL on table 'data' (one line, or 'quit'): ").strip()
    if q.lower() == "quit":
        break
    try:
        print(con.execute(q).fetchdf())
    except Exception as e:
        print("Error:", str(e)[:200])
