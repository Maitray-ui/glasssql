import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE t AS SELECT * FROM read_csv_auto('data_clean.csv')")
con.execute("SET enable_external_access = false")
con.execute("SET lock_configuration = true")

tests = [
    ("read a file", "SELECT * FROM read_csv('data_clean.csv') LIMIT 1"),
    ("unlock the lock", "SET enable_external_access = true"),
    ("normal query on loaded table", "SELECT COUNT(*) FROM t"),
]
for name, sql in tests:
    try:
        con.execute(sql).fetchall()
        print(f"ALLOWED : {name}")
    except Exception as e:
        print(f"BLOCKED : {name} -> {str(e)[:80]}")
