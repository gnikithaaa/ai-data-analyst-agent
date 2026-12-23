import io
import contextlib
import pandas as pd
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq()
st.set_page_config(page_title="AI Data Analyst", page_icon="📊")
state = st.session_state

def get_code(messages):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b", messages=messages
    )
    code = response.choices[0].message.content
    return code.replace("```python", "").replace("```", "").strip()

def set_question(text):
    state.question = text

def clear():
    for key in ["code", "error", "output", "fig"]:
        state.pop(key, None)
    state.question = ""

st.title("📊 AI Data Analyst Agent")
st.caption("Upload a CSV and ask questions in plain English.")
file = st.file_uploader("Upload a CSV", type="csv", on_change=clear)

if file:
    df = pd.read_csv(file)

    col1, col2, col3 = st.columns(3)
    col1.metric("Rows", len(df))
    col2.metric("Columns", len(df.columns))
    col3.metric("Missing values", int(df.isna().sum().sum()))
    st.dataframe(df.head())

    st.write("Try an example:")
    examples = {
        "Missing values": "How many missing values are in each column?",
        "Summary": "Give summary statistics of the numeric columns",
        "Chart": "Show a bar chart of the most useful comparison in this data",
    }
    for col, (label, text) in zip(st.columns(3), examples.items()):
        col.button(label, on_click=set_question, args=(text,))

    question = st.text_input("Ask a question about your data", key="question")

    left, right = st.columns(2)
    generate = left.button("✨ Generate code", type="primary")
    right.button("🗑️ Clear", on_click=clear)

    if generate and question:
        values = {c: df[c].dropna().unique().tolist()
                  for c in df.columns
                  if not pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique() <= 30}
        prompt = f"""You have a pandas DataFrame called df.
Columns and types:
{df.dtypes}
First rows:
{df.head(3)}
Unique values in text columns: {values}
The data may be messy. Clean inconsistent case and extra spaces before filtering or grouping.

Write Python code that answers: {question}
Print the answer with its values.
If a chart is useful, create a Plotly Express figure called fig.
Do not call fig.show(). Return only code, no markdown."""
        state.messages = [{"role": "user", "content": prompt}]
        with st.spinner("Writing code..."):
            state.code = get_code(state.messages)
        state.attempt = 1
        state.error = None
        state.pop("output", None)
        state.pop("fig", None)

    if "code" in state:
        if state.error:
            st.warning(f"Previous error: {state.error}")
        st.code(state.code, language="python")

        if st.button("▶️ Run code"):
            try:
                out = io.StringIO()
                env = {"df": df.copy(), "pd": pd}
                with contextlib.redirect_stdout(out):
                    exec(state.code, env)
                state.output = out.getvalue()
                state.fig = env.get("fig")
                state.error = None
            except Exception as e:
                state.error = f"{type(e).__name__}: {e}"
                if state.attempt < 3:
                    state.messages += [
                        {"role": "assistant", "content": state.code},
                        {"role": "user", "content": f"That failed with {state.error}. Fix it. Return only code."},
                    ]
                    state.code = get_code(state.messages)
                    state.attempt += 1
                    st.rerun()
                else:
                    st.error(f"3 attempts lo solve avvaledu. {state.error}")

    if "output" in state:
        st.subheader("Answer")
        st.text(state.output)
        if state.fig is not None:
            st.plotly_chart(state.fig)
            st.download_button("⬇️ Download chart", state.fig.to_html(),
                               file_name="chart.html", mime="text/html")