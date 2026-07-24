# Natural Language SQL Data Analyst

Ask a business question in plain English, such as **“What were the top three categories last month?”**. The app turns it into safe read-only SQL, queries a local sales database, displays a chart, and explains what was found.

## How it works

```text
Question -> SQL planner -> Safety gate -> Read-only SQLite query -> Table + chart + insight
```

The app has two modes:

- **Demo mode** works without an API key for the included example questions.
- **LLM mode** uses Hugging Face Inference Providers to create SQL for broader questions.

## Step 1: open the project folder

```powershell
cd C:\Users\rupha\Documents\Codex\2026-07-23\te\nl_sql_analyst
```

## Step 2: create a Python environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once and retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Step 3: install packages

```powershell
pip install -r requirements.txt
```

## Step 4: run it

```powershell
streamlit run app.py
```

Open the local address Streamlit prints, usually `http://localhost:8501`.

## Optional: use Hugging Face for arbitrary questions

Create a fine-grained Hugging Face token with **Make calls to Inference Providers** permission. Then set it in the same PowerShell session before launching the app:

```powershell
$env:HF_TOKEN = "hf_your_token_here"
$env:HF_LLM_MODEL = "openai/gpt-oss-120b:cheapest"
streamlit run app.py
```

Inference Providers can use credits or paid usage. Demo mode does not make network calls.

## Safety model

The app uses several layers of protection:

1. It accepts one `SELECT`/`WITH` statement only.
2. It rejects SQL mutation and administration keywords.
3. It only permits the known tables: `orders`, `products`, and `categories`.
4. It forces a maximum row limit.
5. Most importantly, the database is opened in SQLite **read-only mode** and an SQLite authorizer denies write operations.

These controls are suitable for the included teaching demo. For a real company database, use a dedicated read-only database role, row-level access controls, audit logs, a query timeout, and review the threat model with your security team.
