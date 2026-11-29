import re

BLOCKED = [
    "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "REPLACE",
    "TRUNCATE", "COPY", "ATTACH", "DETACH", "INSTALL", "LOAD", "PRAGMA",
    "EXPORT", "IMPORT", "CALL", "SET", "GRANT", "VACUUM",
]
FILE_FUNCTIONS = [
    "READ_CSV", "READ_CSV_AUTO", "READ_PARQUET", "READ_JSON", "READ_TEXT",
    "READ_BLOB", "GLOB", "PARQUET_SCAN", "SQLITE_SCAN",
]

def strip_comments(sql):
    sql = re.sub(r"--.*?$", " ", sql, flags=re.MULTILINE)
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return sql

def check_sql(sql):
    """Returns (ok, reason). ok=True means the query may run."""
    cleaned = strip_comments(sql).strip()
    if not cleaned:
        return False, "Empty query."

    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    if ";" in cleaned:
        return False, "Multiple statements are not allowed."

    upper = cleaned.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        return False, "Only SELECT queries are allowed."

    for word in BLOCKED:
        if re.search(rf"\b{word}\b", upper):
            return False, f"Blocked keyword: {word}"
    for func in FILE_FUNCTIONS:
        if re.search(rf"\b{func}\b", upper):
            return False, f"File access is not allowed: {func}"

    return True, "OK"
