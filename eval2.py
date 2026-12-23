import io, re, time, contextlib
import pandas as pd
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
client = Groq()
df = pd.read_csv("sales.csv")

# correct answers
t = df.copy()
t["city"] = t["city"].str.strip().str.title()
t["rev"] = t["quantity"] * t["price"]
t["month"] = pd.to_datetime(t["date"]).dt.month

def num(x):
    return str(round(float(x), 2))

def total(mask, col="rev"):
    return num(t[mask][col].sum())

by_city = t.groupby("city")["rev"].sum()
by_product = t.groupby("product")

tests = [
    ("What is the total quantity sold?", num(t.quantity.sum())),
    ("What is the total revenue in Bangalore?", total(t.city == "Bangalore")),
    ("What is the Chennai revenue in February?", total((t.city == "Chennai") & (t.month == 2))),
    ("Which city has the lowest revenue?", by_city.idxmin()),
    ("Which product sold the most units?", by_product["quantity"].sum().idxmax()),
    ("Which product has the lowest revenue?", by_product["rev"].sum().idxmin()),
    ("Which month (1 to 6) had the highest revenue?", num(t.groupby("month")["rev"].sum().idxmax())),
    ("How many orders were placed in January?", num((t.month == 1).sum())),
    ("What is the average order revenue, to 2 decimals?", num(t.rev.mean())),
    ("What is the largest single order revenue?", num(t.rev.max())),
    ("How many orders have quantity greater than 5?", num((t.quantity > 5).sum())),
    ("How many monitors were sold in Pune?", total((t.city == "Pune") & (t["product"] == "Monitor"), "quantity")),
    ("What is the total revenue from keyboards?", total(t["product"] == "Keyboard")),
    ("How many orders are from Hyderabad and Chennai combined?", num(t.city.isin(["Hyderabad", "Chennai"]).sum())),
    ("What percentage of total revenue comes from laptops, to 2 decimals?", num(t[t["product"] == "Laptop"].rev.sum() / t.rev.sum() * 100)),
    ("Which city has the most orders?", t.city.value_counts().idxmax()),
    ("How many different products are there?", num(t["product"].nunique())),
    ("What is the total revenue from April to June?", total(t.month.between(4, 6))),
    ("How many orders have revenue above 100000?", num((t.rev > 100000).sum())),
    ("What is the average quantity of mouse orders, to 2 decimals?", num(t[t["product"] == "Mouse"].quantity.mean())),
]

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
    time.sleep(2)  # rate limit kosam gap

print(f"\nAccuracy: {passed}/{len(tests)}")
