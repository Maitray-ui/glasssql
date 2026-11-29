import os

import streamlit as st

import core

st.set_page_config(page_title="GlassSQL", layout="wide")

# GlassSQL theme
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #000000 0%, #0a1930 55%, #0f2a52 100%);
    background-attachment: fixed;
}
[data-testid="stHeader"] { background: transparent; }
h1 {
    background: linear-gradient(90deg, #9cc7f5, #4a90d9);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-weight: 800;
    letter-spacing: -1px;
}
h2, h3 { color: #7fb2ea !important; }
.stButton > button {
    background: linear-gradient(90deg, #2a6fb8, #3b82c4);
    color: #f2f7fd;
    font-weight: 700;
    border: none;
    border-radius: 10px;
    padding: 0.5rem 1.4rem;
}
.stButton > button:hover {
    background: linear-gradient(90deg, #3b82c4, #5a9ee0);
    color: #ffffff;
}
[data-baseweb="tag"] {
    background: linear-gradient(90deg, #2a6fb8, #3b82c4) !important;
    color: #f2f7fd !important;
}
[data-testid="stFileUploader"] section {
    border: 1px dashed #4a90d9;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.03);
}
[data-testid="stCodeBlock"] {
    border: 1px solid #1f4a7a;
    border-radius: 10px;
}
hr { border-color: #1f4a7a !important; }
</style>
""", unsafe_allow_html=True)



















st.title("GlassSQL")
st.subheader("Ask your data in plain English. See exactly how it was answered.")
st.caption("An AI writes the SQL, DuckDB runs it locally, and a safety guard blocks "
           "anything that is not a read-only SELECT. The SQL is always shown so you can check it.")


@st.cache_resource
def get_client():
    return core.make_client()


try:
    client = get_client()
except Exception:
    st.error("Could not start the AI client. Set GEMINI_API_KEY in the same Terminal "
             "window you launched this app from, then restart.")
    st.stop()

# ---- Step 1: data ----
st.header("1. Choose your data")
uploaded = st.file_uploader("Upload a CSV", type="csv")
use_sample = False
if uploaded is None and os.path.exists("data_clean.csv"):
    use_sample = st.checkbox("Or use the bundled sales sample (data_clean.csv)")

if uploaded is None and not use_sample:
    st.info("Upload a CSV to begin.")
    st.stop()

source = uploaded if uploaded is not None else "data_clean.csv"
name = uploaded.name if uploaded is not None else "data_clean.csv"

if st.session_state.get("loaded_name") != name:
    df = core.read_csv_any(source)
    df.columns = core.clean_columns(df.columns)
    df, date_cols = core.auto_dates(df)
    st.session_state.update(df=df, date_cols=date_cols, loaded_name=name,
                            ctx=None, history=[])

df = st.session_state.df
st.write(f"**{name}**: {len(df):,} rows, {len(df.columns)} columns")
if st.session_state.date_cols:
    st.caption("Converted to real dates: " + ", ".join(st.session_state.date_cols))
st.dataframe(df.head(5), use_container_width=True)

# ---- Step 2: privacy ----
st.header("2. Choose what the AI may see")
risky = core.sensitive_columns(df.columns)
selected = st.multiselect(
    "Columns the AI is allowed to see",
    list(df.columns),
    default=[c for c in df.columns if c not in risky],
    key=f"cols_{name}",
)
st.caption("Columns whose names look sensitive (phone, email, address...) are unticked by default. "
           "That is a name-based guess and can miss things, so check it yourself. "
           "Column names and 3 sample rows are sent to the AI. The full data never is.")
notes = st.text_area(
    "Notes about the data (optional)",
    placeholder="Example: data covers Jan 2003 to May 2005, so 2005 is a partial year.",
    key=f"notes_{name}",
)

if st.button("Load data"):
    if not selected:
        st.warning("Pick at least one column.")
    else:
        con, lock_ok = core.build_database(df, selected)
        st.session_state.ctx = {
            "con": con, "lock_ok": lock_ok, "n_cols": len(selected),
            "base_prompt": core.build_prompt(con, notes), "notes_used": bool(notes.strip()),
        }

ctx = st.session_state.ctx
if ctx is None:
    st.info("Press 'Load data' to continue. If you change the columns or notes, press it again.")
    st.stop()

st.success(f"Loaded {ctx['n_cols']} columns. Database file-access lock: "
           f"{'on' if ctx['lock_ok'] else 'NOT applied'}.")

# ---- Step 3: ask ----
st.header("3. Ask a question")
question = st.text_input("Your question")
if st.button("Ask") and question.strip():
    with st.spinner("Thinking..."):
        res = core.answer_question(client, ctx["con"], ctx["base_prompt"], question.strip())
    core.log_result(res, dataset=name, columns=ctx["n_cols"], notes_used=ctx["notes_used"])
    st.session_state.history.insert(0, res)


def render(res):
    st.markdown(f"**Q: {res['question']}**")
    if res["sql"]:
        st.code(res["sql"], language="sql")
    status = res["status"]
    if status == "ok":
        st.dataframe(res["df"], use_container_width=True)
        extra = " | repaired once after an error" if res["repaired"] else ""
        st.caption(f"{len(res['df'])} rows | model: {res['model']}{extra}")
    elif status == "cannot_answer":
        st.warning("The AI says it cannot answer that from the columns it can see.")
    elif status == "blocked":
        st.error(f"Blocked by the safety guard: {res['error']}")
    elif status == "error":
        st.error(f"The query failed: {res['error']}")
    elif status == "no_model":
        if 429 in res["codes"]:
            st.error("The free quota looks used up on the available models (429). Wait a while and try again.")
        elif res["codes"]:
            st.error("The AI models are busy right now. Try again in a minute.")
        else:
            st.error("No model could answer.")


for res in st.session_state.history[:6]:
    st.divider()
    render(res)
