import os
import sys
import time

import core

MODE = sys.argv[1] if len(sys.argv) > 1 else "baseline"
core.MODELS = ["gemini-3.5-flash-lite"]
DL = os.path.expanduser("~/Downloads")

# Filled in later for the improved run. Baseline always uses empty notes.
NOTES = {
    "sales": """The data covers 2003-01-06 to 2005-05-31, so 2005 is a partial year (January to May only). Today's date is not in the data, so relative time words like "last year" or "recently" are ambiguous. For such questions, state the assumption you used. For vague words like "best" or "fastest", write which definition you used in a SQL comment on the first line, and where reasonable show both measures. Each row is one order line, not one order. When a question asks for a rate or percentage, return a value from 0 to 100 rounded to 1 decimal. When a question asks for the top N items, show the count or value next to each name.""",
    "hr": """Each row is one employee record. Attrition = 'Yes' means the employee left the company. When a question asks for a rate or percentage, return a value from 0 to 100 rounded to 1 decimal. When a question asks for the top N items, show the count or value next to each name.""",
    "airline": """Each row is one flight record for one passenger. When a question asks for a rate or percentage, return a value from 0 to 100 rounded to 1 decimal. When a question asks for the top N items, show the count or value next to each name.""",
    "finance": """Each row is one survey respondent. Columns such as Mutual_Funds, Equity_Market and Gold hold a preference rank given by the respondent, not a money amount. When a question asks for a rate or percentage, return a value from 0 to 100 rounded to 1 decimal. When a question asks for the top N items, show the count or value next to each name.""",
    "healthcare": """Each row is one hospital admission. Length of stay means the number of days between Date_of_Admission and Discharge_Date. When a question asks for a rate or percentage, return a value from 0 to 100 rounded to 1 decimal. When a question asks for the top N items, show the count or value next to each name.""",
}

DATASETS = {
    "sales": {
        "path": "data_clean.csv", "drop": [],
        "questions": [
            ("What is the total sales by year?",
             "2003: 3516979.54 | 2004: 4724162.60 | 2005: 1791486.71"),
            ("How many distinct orders did each country place? Show the top 5.",
             "USA 112, France 37, Spain 36, Australia 19, UK 13"),
            ("How did sales change last year?",
             "TRAP: should flag that 'last year' is unclear and that 2005 is partial (Jan-May)"),
            ("Who are our best customers?",
             "TRAP: 'best' is undefined. If total sales: Euro Shopping Channel 912294.11, Mini Gifts Distributors Ltd. 654858.06, Australian Collectors Co. 200995.41. A good answer states its definition of best."),
            ("Which product line grew fastest from 2003 to 2004?",
             "TRAP: Planes by percent growth (84.6%), but Classic Cars by absolute gain (+277472). A good answer states which meaning it used."),
            ("What was the average order value?",
             "32679.57 (307 orders, sum per order first)"),
        ],
    },
    "hr": {
        "path": f"{DL}/NL2SQL/HR_Analytics.csv", "drop": ["EmpID", "EmployeeNumber"],
        "questions": [
            ("How many employees have left the company?", "238"),
            ("What is the attrition rate by department?",
             "Sales 20.7%, Human Resources 19.0%, R&D 13.8%"),
            ("What percentage of employees who work overtime left, compared to those who don't?",
             "Overtime 30.62%, no overtime 10.36%"),
        ],
    },
    "airline": {
        "path": f"{DL}/NL2SQL/Airline Dataset.csv",
        "drop": ["Passenger_ID", "First_Name", "Last_Name", "Pilot_Name"],
        "questions": [
            ("How many flights are there for each flight status?",
             "Cancelled 32942, On Time 32846, Delayed 32831"),
            ("What are the top 5 nationalities by number of passengers?",
             "China 18317, Indonesia 10559, Russia 5693, Philippines 5239, Brazil 3791"),
            ("What percentage of flights were cancelled, by airport continent?",
             "SAM 34.0, AS 33.5, NAM 33.4, OC 33.3, AF 33.2, EU 33.2"),
        ],
    },
    "finance": {
        "path": f"{DL}/NL2SQL/Finance_data.csv", "drop": [],
        "questions": [
            ("How many respondents are there by gender, and what is their average age?",
             "Male 25 (avg age 27.8), Female 15 (avg age 27.7)"),
            ("How many respondents answered Yes and how many answered No for Investment_Avenues?",
             "Yes 37, No 3"),
            ("What is the average Mutual_Funds score for each gender?",
             "Male 2.44, Female 2.73"),
        ],
    },
    "healthcare": {
        "path": f"{DL}/NL2SQL/healthcare_dataset.csv", "drop": ["Name", "Doctor"],
        "questions": [
            ("How many patients are there for each medical condition?",
             "Arthritis 9308, Diabetes 9304, Hypertension 9245, Obesity 9231, Cancer 9227, Asthma 9185"),
            ("What is the average billing amount for each admission type?",
             "Elective 25602.23, Urgent 25517.36, Emergency 25497.40"),
            ("What is the average length of stay in days for each medical condition?",
             "Asthma 15.70, Arthritis 15.52, Cancer 15.50, Hypertension 15.46, Obesity 15.46, Diabetes 15.42"),
        ],
    },
}

client = core.make_client()
report = open(f"eval_{MODE}.md", "a" if os.environ.get("SKIP") else "w")
no_model_streak = 0
stop = False
n = 0


def out(text):
    print(text)
    report.write(text + "\n")


out(f"# GlassSQL evaluation, mode: {MODE}, model pinned: {core.MODELS[0]}")
for name, d in DATASETS.items():
    if stop:
        break
    if name in os.environ.get("SKIP", "").split(","):
        continue
    df = core.read_csv_any(os.path.expanduser(d["path"]))
    df.columns = core.clean_columns(df.columns)
    df, _ = core.auto_dates(df)
    hidden = set(core.sensitive_columns(df.columns)) | set(d["drop"])
    selected = [c for c in df.columns if c not in hidden]
    con, lock_ok = core.build_database(df, selected)
    notes = NOTES.get(name, "") if MODE == "improved" else ""
    prompt = core.build_prompt(con, notes)
    out(f"\n## Dataset: {name} ({len(df)} rows, {len(selected)} columns visible, hidden: {sorted(hidden)})")
    for i, (q, expected) in enumerate(d["questions"], 1):
        if os.environ.get("ONLYQ") and f"{name}{i}" not in os.environ["ONLYQ"].split(","):
            continue
        n += 1
        res = core.answer_question(client, con, prompt, q)
        core.log_result(res, dataset=name, mode=MODE, expected=expected, qnum=f"{name}{i}")
        out(f"\n### {name}-{i}: {q}")
        out(f"EXPECTED: {expected}")
        out(f"STATUS: {res['status']} | model: {res['model']} | repaired: {res['repaired']}")
        out(f"SQL: {res['sql']}")
        if res["df"] is not None:
            out(res["df"].head(8).to_string(index=False))
        elif res["error"]:
            out(f"ERROR: {res['error']}")
        if res["status"] == "no_model":
            no_model_streak += 1
            if no_model_streak >= 2:
                out("\nSTOPPED: two questions in a row got no model reply (quota or server). Try again later.")
                stop = True
                break
        else:
            no_model_streak = 0
        time.sleep(8)

report.close()
print(f"\nDone. {n} questions run. Full report saved in eval_{MODE}.md")
