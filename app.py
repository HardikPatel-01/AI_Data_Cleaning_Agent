import io
import re
import zipfile
from datetime import datetime

import pandas as pd
import streamlit as st

st.set_page_config(page_title="AI Data Cleaning Agent", page_icon="🧹", layout="wide")

st.title("🧹 AI Data Cleaning Agent")
st.caption("Upload a CSV or Excel file, inspect data quality, clean it with Pandas, and download the results.")

def read_uploaded_file(uploaded):
    name = uploaded.name.lower()
    if name.endswith(".csv"):
        try:
            return pd.read_csv(uploaded)
        except UnicodeDecodeError:
            uploaded.seek(0)
            return pd.read_csv(uploaded, encoding="latin-1")
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded)
    raise ValueError("Unsupported file type. Please upload CSV or Excel.")

def profile_data(df):
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "duplicates": int(df.duplicated().sum()),
        "missing_cells": int(df.isna().sum().sum()),
        "missing_by_column": df.isna().sum(),
        "types": df.dtypes.astype(str),
    }

def make_recommendations(df):
    recs = []
    missing = df.isna().sum()
    missing_cols = missing[missing > 0]
    if len(missing_cols):
        recs.append("Missing values found in: " + ", ".join(f"{c} ({int(v)})" for c, v in missing_cols.items()) + ". Choose a fill strategy or leave them unchanged.")
    dupes = int(df.duplicated().sum())
    if dupes:
        recs.append(f"{dupes} exact duplicate rows found. Review and remove them if they are not valid repeated transactions.")
    object_cols = df.select_dtypes(include=["object"]).columns
    messy = []
    for col in object_cols:
        s = df[col].dropna().astype(str)
        if len(s) and (s.str.strip().ne(s).any()):
            messy.append(col)
    if messy:
        recs.append("Leading/trailing spaces detected in: " + ", ".join(messy) + ". Trimming whitespace is recommended.")
    for col in df.select_dtypes(include="number").columns:
        s = df[col].dropna()
        if len(s) >= 8:
            q1, q3 = s.quantile(.25), s.quantile(.75)
            iqr = q3 - q1
            count = int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum()) if iqr else 0
            if count:
                recs.append(f"{count} possible outlier(s) detected in numeric column '{col}' using the IQR rule. They are flagged, not automatically deleted.")
    if not recs:
        recs.append("No obvious data-quality issues were detected by the built-in checks. Still review the dataset and business rules.")
    return recs

def clean_dataframe(df, trim_text, standardize_case, remove_duplicates, missing_action, numeric_fill, text_fill, parse_dates):
    cleaned = df.copy()
    actions = []
    if trim_text:
        for col in cleaned.select_dtypes(include=["object"]).columns:
            cleaned[col] = cleaned[col].map(lambda x: x.strip() if isinstance(x, str) else x)
        actions.append("Trimmed leading/trailing spaces in text columns.")
    if standardize_case:
        for col in cleaned.select_dtypes(include=["object"]).columns:
            cleaned[col] = cleaned[col].map(lambda x: x.title() if isinstance(x, str) else x)
        actions.append("Standardized text values to Title Case (review names/IDs where case is meaningful).")
    if remove_duplicates:
        before = len(cleaned)
        cleaned = cleaned.drop_duplicates()
        actions.append(f"Removed {before - len(cleaned)} exact duplicate row(s).")
    if missing_action == "Drop rows with missing values":
        before = len(cleaned)
        cleaned = cleaned.dropna()
        actions.append(f"Dropped {before - len(cleaned)} row(s) containing missing values.")
    elif missing_action == "Fill numeric with median and text with mode":
        for col in cleaned.columns:
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                if cleaned[col].isna().any():
                    val = cleaned[col].median()
                    cleaned[col] = cleaned[col].fillna(val)
            else:
                if cleaned[col].isna().any():
                    modes = cleaned[col].mode(dropna=True)
                    if len(modes):
                        cleaned[col] = cleaned[col].fillna(modes.iloc[0])
        actions.append("Filled numeric missing values with median and non-numeric missing values with mode where available.")
    elif missing_action == "Fill numeric with 0 and text with 'Unknown'":
        for col in cleaned.columns:
            if pd.api.types.is_numeric_dtype(cleaned[col]):
                cleaned[col] = cleaned[col].fillna(0)
            else:
                cleaned[col] = cleaned[col].fillna("Unknown")
        actions.append("Filled numeric missing values with 0 and non-numeric missing values with 'Unknown'.")
    elif missing_action == "Leave missing values unchanged":
        actions.append("Left missing values unchanged.")
    if parse_dates:
        converted = []
        for col in cleaned.select_dtypes(include=["object"]).columns:
            sample = cleaned[col].dropna().astype(str).head(30)
            if len(sample) and any(re.search(r"\d{1,4}[-/]\d{1,2}[-/]\d{1,4}", x) for x in sample):
                parsed = pd.to_datetime(cleaned[col], errors="coerce", dayfirst=True)
                # Convert only if a meaningful share of non-empty values parsed.
                nonempty = cleaned[col].notna().sum()
                if nonempty and parsed.notna().sum() / nonempty >= 0.7:
                    cleaned[col] = parsed
                    converted.append(col)
        actions.append("Parsed date-like columns: " + (", ".join(converted) if converted else "none confidently identified") + ".")
    return cleaned, actions

def build_xlsx(df, report_df):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned_Data")
        report_df.to_excel(writer, index=False, sheet_name="Cleaning_Report")
    buf.seek(0)
    return buf.getvalue()

uploaded = st.file_uploader("Upload your dataset", type=["csv", "xlsx", "xls"])

if uploaded:
    try:
        original = read_uploaded_file(uploaded)
        if original.empty:
            st.error("The uploaded file has no data rows.")
            st.stop()
        st.success(f"Loaded: {uploaded.name}")
        before = profile_data(original)
        st.subheader("1. Data quality analysis")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Rows", f"{before['rows']:,}")
        c2.metric("Columns", f"{before['columns']:,}")
        c3.metric("Missing cells", f"{before['missing_cells']:,}")
        c4.metric("Duplicate rows", f"{before['duplicates']:,}")

        with st.expander("Preview original data", expanded=True):
            st.dataframe(original.head(100), use_container_width=True)
        with st.expander("Missing values by column"):
            missing_table = before["missing_by_column"][before["missing_by_column"] > 0].rename("Missing Values").to_frame()
            if missing_table.empty:
                st.info("No missing values found.")
            else:
                st.dataframe(missing_table, use_container_width=True)
        with st.expander("Column data types"):
            st.dataframe(before["types"].rename("Data Type").to_frame(), use_container_width=True)

        st.subheader("2. Agent recommendations")
        for item in make_recommendations(original):
            st.write("• " + item)

        st.subheader("3. Choose cleaning actions")
        left, right = st.columns(2)
        with left:
            trim_text = st.checkbox("Trim extra spaces in text", value=True)
            standardize_case = st.checkbox("Standardize text to Title Case", value=False)
            remove_duplicates = st.checkbox("Remove exact duplicate rows", value=True)
        with right:
            missing_action = st.selectbox(
                "How should missing values be handled?",
                [
                    "Leave missing values unchanged",
                    "Fill numeric with median and text with mode",
                    "Fill numeric with 0 and text with 'Unknown'",
                    "Drop rows with missing values",
                ],
            )
            parse_dates = st.checkbox("Detect and parse date-like columns", value=True)

        st.warning("Outliers are only reported; this app does not delete or modify them automatically. Review business rules before changing suspicious values.")
        if st.button("✨ Clean my dataset", type="primary", use_container_width=True):
            cleaned, actions = clean_dataframe(
                original, trim_text, standardize_case, remove_duplicates,
                missing_action, None, None, parse_dates
            )
            after = profile_data(cleaned)
            report_rows = [
                ("Original rows", before["rows"]),
                ("Cleaned rows", after["rows"]),
                ("Original columns", before["columns"]),
                ("Original missing cells", before["missing_cells"]),
                ("Remaining missing cells", after["missing_cells"]),
                ("Original duplicate rows", before["duplicates"]),
                ("Remaining duplicate rows", after["duplicates"]),
                ("Rows removed", before["rows"] - after["rows"]),
                ("Cleaning timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            ]
            report_rows += [(f"Action {i+1}", a) for i, a in enumerate(actions)]
            report_df = pd.DataFrame(report_rows, columns=["Metric", "Value"])
            st.session_state["cleaned_df"] = cleaned
            st.session_state["report_df"] = report_df
            st.session_state["before"] = before
            st.session_state["after"] = after
            st.session_state["actions"] = actions

        if "cleaned_df" in st.session_state:
            cleaned = st.session_state["cleaned_df"]
            report_df = st.session_state["report_df"]
            after = st.session_state["after"]
            st.subheader("4. Cleaning results")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Cleaned rows", f"{after['rows']:,}", delta=after["rows"] - before["rows"])
            c2.metric("Remaining missing cells", f"{after['missing_cells']:,}")
            c3.metric("Remaining duplicates", f"{after['duplicates']:,}")
            c4.metric("Rows removed", f"{before['rows'] - after['rows']:,}")
            with st.expander("Preview cleaned data", expanded=True):
                st.dataframe(cleaned.head(100), use_container_width=True)
            with st.expander("Cleaning report"):
                st.dataframe(report_df, use_container_width=True)
            csv_bytes = cleaned.to_csv(index=False).encode("utf-8-sig")
            xlsx_bytes = build_xlsx(cleaned, report_df)
            st.download_button("⬇️ Download cleaned CSV", csv_bytes, "Cleaned_Dataset.csv", "text/csv", use_container_width=True)
            st.download_button("⬇️ Download cleaned Excel + report", xlsx_bytes, "Cleaned_Dataset_and_Report.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
            st.caption("Your original uploaded file is not overwritten. Downloaded files are generated from a copy.")
    except Exception as e:
        st.error(f"Could not process this file: {e}")
        st.info("Check that the file is a valid CSV or Excel workbook and that it is not password-protected.")
else:
    st.info("Upload a CSV or Excel file to start. You can also try the included sample_messy_data.csv file.")
