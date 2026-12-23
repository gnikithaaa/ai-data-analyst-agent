import io, re, contextlib
import pandas as pd
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq()
df = pd.read_csv("sales.csv")

# correct answers (test kosam matrame, agent ki kanipinchavu)
t = df.copy()
t["city"] = t["city"].str.strip().str.title()
t["rev"] = t["quantity"] * t["price"]
march = t[t["date"].str.startswith("2026-03")]

def num(x):
    return str(round(float(x), 2))

tests = [
    ("What is the total revenue?", num(t["rev"].sum())),
    ("What is the total revenue in Hyderabad?", num(t[t.city == "Hyderabad"]["rev"].sum())),
    ("Which city has the highest revenue?", t.groupby("city")["rev"].sum().idxmax()),
    ("How many different cities are there?", num(t["city"].nunique())),
    ("How many orders have a missing quantity?", num(t["quantity"].isna().sum())),
    ("What is the average quantity per order, to 2 decimals?", num(t["quantity"].mean())),
    ("What is the median order revenue?", num(t["rev"].median())),
    ("Which product had the highest revenue in March?", march.groupby("product")["rev"].sum().idxmax()),
    ("How many laptops were sold in Chennai?", num(t[(t.city == "Chennai") & (t["product"] == "Laptop")]["quantity"].sum())),
    ("How many orders are from Pune?", num((t.city == "Pune").sum())),
]

# agent ki text columns lo unna values chupinchadam
values = {c: df[c].dropna().unique().tolist()
          for c in df.columns
          if not pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique() <= 30}

passed = 0
for question, expected in tests:
    prompt = f"""You have a pandas DataFrame called df.
Columns and types:
{df.dtypes}
First rows:
{df.head(3)}
Unique values in text columns: {values}
The data may be messy. Clean inconsistent case and extra spaces before filtering or grouping.

Write Python code that answers: {question}
Print only the final answer. Return only code, no markdown."""
    out = io.StringIO()
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[{"role": "user", "content": prompt}],
        )
        code = response.choices[0].message.content
        code = code.replace("```python", "").replace("```", "").strip()
        with contextlib.redirect_stdout(out):
            exec(code, {"df": df.copy(), "pd": pd})
    except Exception as e:
        out.write(f"Error: {e}")

    result = out.getvalue().strip()
    if expected[0].isdigit():
        numbers = re.findall(r"\d+(?:\.\d+)?", result.replace(",", ""))
        ok = any(abs(float(expected) - float(n)) < 0.01 for n in numbers)
    else:
        ok = expected.lower() in result.lower()

    passed += ok
    print("PASS" if ok else "FAIL", "|", question, "| got:", result, "| expected:", expected)

print(f"\nAccuracy: {passed}/{len(tests)}")