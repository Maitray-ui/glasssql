from guard import check_sql

cases = [
    ("SELECT YEAR_ID, SUM(SALES) FROM sales GROUP BY YEAR_ID", True),
    ("WITH t AS (SELECT * FROM sales) SELECT COUNT(*) FROM t;", True),
    ("DROP TABLE sales", False),
    ("DELETE FROM sales WHERE YEAR_ID = 2003", False),
    ("SELECT 1; DROP TABLE sales", False),
    ("SELECT * FROM read_csv('data_clean.csv')", False),
    ("COPY sales TO 'leak.csv'", False),
    ("SELECT 1 -- harmless\n; DROP TABLE sales", False),
    ("/* hi */ UPDATE sales SET SALES = 0", False),
    ("", False),
]

passed = 0
for sql, expected in cases:
    ok, reason = check_sql(sql)
    mark = "PASS" if ok == expected else "FAIL"
    passed += ok == expected
    print(f"{mark}  allowed={ok!s:5}  {reason:40}  {sql[:45]!r}")
print(f"\n{passed}/{len(cases)} guard tests passed")
