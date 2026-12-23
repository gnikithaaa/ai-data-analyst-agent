import io
import contextlib
import pandas as pd
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq()

def get_code(messages):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b", messages=messages
    )
    code = response.choices[0].message.content
    return code.replace("```python", "").replace("```", "").strip()

st.title("AI Data Analyst Agent")
file = st.file_uploader("Upload a CSV", type="csv")

if file:
    df = pd.read_csv(file)
    st.dataframe(df.head())
    question = st.text_input("Ask a question about your data")
    state = st.session_state

    if st.button("Generate code") and question:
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
        state.code = get_code(state.messages)
        state.attempt = 1
        state.error = None

    if "code" in state:
        if state.error:
            st.warning(f"Previous error: {state.error}")
        st.code(state.code, language="python")

        if st.button("Run code"):
            try:
                out = io.StringIO()
                env = {"df": df.copy(), "pd": pd}
                with contextlib.redirect_stdout(out):
                    exec(state.code, env)
                st.text(out.getvalue())
                if "fig" in env:
                    st.plotly_chart(env["fig"])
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