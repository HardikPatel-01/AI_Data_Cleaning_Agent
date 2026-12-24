# AI Data Cleaning Agent

A beginner-friendly local data-cleaning web app built with Python, Streamlit and Pandas.

## Features
- Upload CSV and Excel (`.csv`, `.xlsx`, `.xls`) files.
- Profile rows, columns, missing values, duplicates and data types.
- Generate built-in data-quality recommendations.
- Trim whitespace, optionally standardize text case, remove exact duplicate rows.
- Handle missing values using a selected strategy.
- Detect and parse likely date columns.
- Flag potential numeric outliers in the recommendations (does not delete them).
- Preview results and download cleaned CSV or Excel with a cleaning report.
- Original uploaded data is never overwritten.

## Requirements
- Windows 10/11
- Python 3.10–3.12 recommended (Python 3.13 may work depending on package availability)
- Internet connection for the first installation only

## Windows setup
1. Extract the ZIP file to a folder, for example `C:\AI_Data_Cleaning_Agent`.
2. Install Python from https://www.python.org/downloads/ if it is not installed. During installation, tick **Add Python to PATH**.
3. Open the extracted folder.
4. Double-click `run_windows.bat`.
5. Wait for packages to install. The browser should open at `http://localhost:8501`.
6. Upload a CSV or Excel file and click **Clean my dataset**.

If double-click does not work:
- Open Command Prompt in the project folder.
- Run `python -m pip install --upgrade pip`
- Run `python -m pip install -r requirements.txt`
- Run `python -m streamlit run app.py`

## Included test file
Use `sample_messy_data.csv` to test missing values, duplicate rows, inconsistent city casing, whitespace and a suspicious age value.

## Important notes
- This first ready-to-run version uses transparent Pandas-based checks and recommendations. It does not require a paid AI API key.
- It is an AI-assisted data-cleaning starter agent, not a replacement for business validation. Review recommendations before applying them.
- Outliers are flagged only. Do not automatically delete them without understanding the business context.
- For sensitive datasets, use local files only and follow your organization's data privacy rules.

## Troubleshooting
- `python is not recognized`: reinstall Python and tick Add Python to PATH, then reopen Command Prompt.
- `No module named streamlit`: run `python -m pip install -r requirements.txt`.
- Port 8501 is busy: close another Streamlit app, or run `python -m streamlit run app.py --server.port 8502`.
- Excel read/write errors: ensure `openpyxl` installed using `python -m pip install openpyxl`.
