# AI Data Analyst Agent

Ask questions about a CSV in plain English. The agent writes pandas code,
shows it to you, runs it after you approve, and retries if it fails.

## Features
- CSV upload and natural language questions
- Code review before execution
- Automatic error retry (up to 3 attempts)
- Plotly charts
- Handles inconsistent text case and extra spaces

## Tech stack
Python, Groq (openai/gpt-oss-120b), pandas, Plotly, Streamlit

## Run locally
```
pip install -r requirements.txt
python make_data.py
streamlit run app.py
```
Add `GROQ_API_KEY=your_key` to a `.env` file first.

## Evaluation
Tested on a 500-row synthetic sales dataset with messy values.
- First 10 questions: 6/10, then 10/10 after giving the model the text column values
- 20 new questions: 20/20

The questions are mostly totals, counts and rankings on a single dataset.

## Limitations
Generated code runs with `exec` and is not sandboxed. Run it only on your own machine.
Sample rows and text values from your CSV are sent to Groq.