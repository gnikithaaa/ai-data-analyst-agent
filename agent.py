import os
import webbrowser
import pandas as pd
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq()

df = pd.read_csv("data.csv")
question = input("Question: ")

prompt = f"""You have a pandas DataFrame called df.
Columns and types:
{df.dtypes}
First rows:
{df.head(3)}

Write Python code that answers: {question}
Print the answer with its values.
If a chart is useful, create a Plotly Express figure in a variable called fig.
Do not call fig.show(). Return only code, no markdown."""

messages = [{"role": "user", "content": prompt}]

for attempt in range(1, 4):
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=messages,
    )
    code = response.choices[0].message.content
    code = code.replace("```python", "").replace("```", "").strip()

    print(f"\n--- Attempt {attempt} code ---")
    print(code)
    if input("\nRun this code? (y/n): ") != "y":
        break

    try:
        print("\n--- Answer ---")
        env = {"df": df.copy(), "pd": pd}
        exec(code, env)
        if "fig" in env:
            env["fig"].write_html("chart.html")
            webbrowser.open(os.path.abspath("chart.html"))
        break
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
        print("Error:", error)
        messages.append({"role": "assistant", "content": code})
        messages.append({
            "role": "user",
            "content": f"That code failed with {error}. Fix it. Return only code."
        })
else:
    print("\n3 attempts lo solve avvaledu.")