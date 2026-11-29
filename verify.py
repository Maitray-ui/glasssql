import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE sales AS SELECT * FROM read_csv_auto('data_clean.csv')")

print("=== Q3: rows vs distinct orders per country ===")
print(con.execute("""
    SELECT COUNTRY,
           COUNT(*) AS order_lines,
           COUNT(DISTINCT ORDERNUMBER) AS distinct_orders
    FROM sales GROUP BY COUNTRY
    ORDER BY distinct_orders DESC LIMIT 5
""").fetchdf())

print("\n=== Q4: top 3 customers by total sales ===")
print(con.execute("""
    SELECT CUSTOMERNAME, ROUND(SUM(SALES), 2) AS total_sales
    FROM sales GROUP BY CUSTOMERNAME
    ORDER BY total_sales DESC LIMIT 3
""").fetchdf())
