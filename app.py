"""Streamlit entry point for the CityQuery QA portfolio edition."""

import sqlite3

import streamlit as st

from quality_checks import csv_report, run_checks

st.set_page_config(page_title="CityQuery QA", page_icon="🏙️", layout="wide")
st.title("CityQuery QA")
st.caption("QA edition by Yaswanth Rajamaniekam")
st.write("Check six city records against the expected values in the bundled dataset.")
demo_defect = st.toggle("Simulate a typo in Houston’s population")
if demo_defect:
    st.info("This run changes Houston’s population from 2,303,000 to 230,300 in a temporary copy.")

try:
    results = run_checks(demo_defect=demo_defect)
except (OSError, sqlite3.Error, ValueError) as error:
    st.error(f"Could not run the checks. {error}")
    st.stop()

passed = sum(result.status == "PASS" for result in results)
left, right = st.columns(2)
left.metric("Passed", passed)
right.metric("Failed", len(results) - passed)
st.dataframe([result.record() for result in results], hide_index=True, use_container_width=True)
if demo_defect:
    st.write("The row count still matches. The Houston lookup and the population total reveal the missing zero.")
st.download_button(
    "Download results as CSV",
    data=csv_report(results).encode("utf-8-sig"),
    file_name="cityquery_demo_defect.csv" if demo_defect else "cityquery_baseline.csv",
    mime="text/csv",
)
with st.expander("Inspect the SQL behind each check"):
    for result in results:
        st.markdown(f"**{result.check.name}**")
        st.code(result.check.sql, language="sql")
