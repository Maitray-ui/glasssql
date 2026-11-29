import pandas as pd

df = pd.read_csv("data.csv", encoding="latin-1")
df.to_csv("data_clean.csv", index=False, encoding="utf-8")

print("Rows:", len(df))
print("Columns:", len(df.columns))
print(df.columns.tolist())
