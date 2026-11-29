import duckdb

con = duckdb.connect()
con.execute("""
    CREATE TABLE data AS
    SELECT *, strptime(ORDERDATE, '%m/%d/%Y %H:%M')::DATE AS ORDER_DATE
    FROM read_csv_auto('data_clean.csv')
""")

print(con.execute("SELECT ORDERDATE, ORDER_DATE FROM data LIMIT 3").fetchdf())

print("\n=== Sales by year ===")
print(con.execute("""
    SELECT YEAR_ID, ROUND(SUM(SALES), 2) AS total_sales
    FROM data GROUP BY YEAR_ID ORDER BY YEAR_ID
""").fetchdf())

print("\n=== Top 3 product lines by sales ===")
print(con.execute("""
    SELECT PRODUCTLINE, ROUND(SUM(SALES), 2) AS total_sales
    FROM data GROUP BY PRODUCTLINE ORDER BY total_sales DESC LIMIT 3
""").fetchdf())
