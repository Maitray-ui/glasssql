import duckdb

con = duckdb.connect()
con.execute("CREATE TABLE sales AS SELECT * FROM read_csv_auto('data_clean.csv')")

print("=== Q1: share of sales by deal size ===")
print(con.execute("""
    SELECT DEALSIZE,
           ROUND(100.0 * SUM(SALES) / (SELECT SUM(SALES) FROM sales), 2) AS pct
    FROM sales GROUP BY DEALSIZE ORDER BY pct DESC
""").fetchdf())

print("\n=== Q2: Q1 sales (months 1-3), 2003 vs 2004 ===")
print(con.execute("""
    SELECT YEAR_ID, ROUND(SUM(SALES), 2) AS q1_sales
    FROM sales
    WHERE MONTH_ID IN (1, 2, 3) AND YEAR_ID IN (2003, 2004)
    GROUP BY YEAR_ID ORDER BY YEAR_ID
""").fetchdf())

print("\n=== Q4: average order value ===")
print(con.execute("""
    SELECT COUNT(DISTINCT ORDERNUMBER) AS orders,
           ROUND(SUM(SALES) / COUNT(DISTINCT ORDERNUMBER), 2) AS avg_order_value
    FROM sales
""").fetchdf())

print("\n=== Q5: growth by product line, 2003 to 2004 ===")
print(con.execute("""
    WITH t AS (
        SELECT PRODUCTLINE,
               SUM(SALES) FILTER (WHERE YEAR_ID = 2003) AS s2003,
               SUM(SALES) FILTER (WHERE YEAR_ID = 2004) AS s2004
        FROM sales GROUP BY PRODUCTLINE
    )
    SELECT PRODUCTLINE,
           ROUND(s2003, 0) AS s2003,
           ROUND(s2004, 0) AS s2004,
           ROUND(s2004 - s2003, 0) AS abs_gain,
           ROUND(100.0 * (s2004 - s2003) / s2003, 1) AS pct_growth
    FROM t ORDER BY pct_growth DESC
""").fetchdf())
