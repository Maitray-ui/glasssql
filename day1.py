import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE data AS SELECT * FROM read_csv_auto('data_clean.csv')")

print("=== SCHEMA ===")
print(con.execute("DESCRIBE data").fetchdf()[["column_name", "column_type"]])

print("\n=== ROW COUNT ===")
print(con.execute("SELECT COUNT(*) AS total_rows FROM data").fetchdf())

print("\n=== SAMPLE ROWS ===")
print(con.execute("SELECT ORDERNUMBER, SALES, ORDERDATE, PRODUCTLINE, COUNTRY FROM data LIMIT 5").fetchdf())
