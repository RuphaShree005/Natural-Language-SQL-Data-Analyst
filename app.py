"""Streamlit UI for the Natural Language SQL Data Analyst project."""

import plotly.express as px
import streamlit as st

from database import create_demo_database, database_schema, import_uploaded_csv
from planner import SCHEMA, create_plan
from safety import UnsafeQueryError, execute_readonly


st.set_page_config(page_title="Natural Language SQL Analyst", page_icon="📊", layout="wide")
st.title("📊 Natural Language SQL Data Analyst")
st.caption("Ask a business question. The app plans safe SQL, queries a read-only database, and charts the result.")

with st.sidebar:
    uploaded_file = st.file_uploader("Optional: upload your own CSV", type=["csv"])
    if uploaded_file:
        st.caption("Your CSV becomes the read-only `uploaded_data` table.")
    st.header("How this stays safe")
    st.markdown("- One SELECT/WITH query only\n- Approved tables only\n- Row limit enforced\n- SQLite read-only mode\n- SQLite authorizer blocks writes")
    st.header("Demo schema")
    st.code(SCHEMA, language="text")

examples = [
    "What were the top 3 performing categories last month?",
    "Which region has the highest total revenue?",
    "Show revenue over time.",
]
question = st.text_area("Ask a business question", value=examples[0], height=90)

if st.button("Analyze data", type="primary"):
    try:
        database_path = create_demo_database()
        has_upload = uploaded_file is not None
        if has_upload:
            database_path = import_uploaded_csv(uploaded_file)
        schema = database_schema(database_path, has_upload)
        plan, mode = create_plan(question, schema=schema, uploaded_data=has_upload)
        allowed_tables = {"orders", "products", "categories"}
        if has_upload:
            allowed_tables.add("uploaded_data")
        result = execute_readonly(database_path, plan["sql"], allowed_tables)
    except (UnsafeQueryError, KeyError, ValueError) as error:
        st.error(f"The safety gate stopped this request: {error}")
    except Exception as error:
        st.error(f"Analysis failed: {error}")
    else:
        st.success(f"Completed with {mode}")
        left, right = st.columns([1, 2])
        with left:
            st.subheader("Generated SQL")
            st.code(plan["sql"], language="sql")
            st.subheader("Quick insight")
            if result.empty:
                st.write("No matching rows were found.")
            elif plan.get("y") in result.columns:
                metric = result[plan["y"]].max()
                winner = result.loc[result[plan["y"]].idxmax(), plan.get("x", result.columns[0])]
                st.write(f"Highest value: **{winner}** with **{metric:,.2f}**.")
            else:
                st.write(f"Returned **{len(result)}** rows.")
        with right:
            st.subheader(plan.get("title", "Analysis result"))
            chart_type, x, y = plan.get("chart", "table"), plan.get("x"), plan.get("y")
            if chart_type == "bar" and x in result.columns and y in result.columns:
                st.plotly_chart(px.bar(result, x=x, y=y, text_auto=True), use_container_width=True)
            elif chart_type == "line" and x in result.columns and y in result.columns:
                st.plotly_chart(px.line(result, x=x, y=y, markers=True), use_container_width=True)
            st.dataframe(result, use_container_width=True, hide_index=True)
