"""
admin_reports.py

"""
import streamlit as st

from reports import (
    get_threshold, set_threshold,
    get_department_summary, get_course_breakdown,
    get_individual_report, get_all_students,
    get_ineligible_students,
)
from export_utils import render_export_buttons, clear_export_cache


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def render_admin_reports() -> None:
    st.header("Attendance Reports")

    st.markdown(
        """
        <style>
        div[data-testid="stRadio"] label div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stRadio"] label span {
            color: #1a1a1a !important;
            opacity: 1 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    threshold = get_threshold()

    # ------------------------------------------------------------------
    # 1. Threshold configuration
    # ------------------------------------------------------------------
    with st.expander("Configure Eligibility Threshold", expanded=False):
        new_val = st.number_input(
            "Attendance threshold (%)",
            min_value=0.0, max_value=100.0,
            value=float(threshold), step=1.0,
            help="Students below this percentage are marked ineligible.",
        )
        if st.button("Save threshold"):
            try:
                set_threshold(new_val)
                clear_export_cache()
                st.success(f"Threshold updated to {new_val}%.")
                threshold = new_val
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    st.caption(f"Active threshold: **{threshold}%**")
    st.markdown("---")

    # ------------------------------------------------------------------
    # 2. Report type selector
    # ------------------------------------------------------------------
    report = st.radio(
        "Select report",
        ["Department Summary", "Course Breakdown", "Individual Student"],
        horizontal=True,
    )

    # ------------------------------------------------------------------
    # 3a. Department summary
    # ------------------------------------------------------------------
    if report == "Department Summary":
        st.subheader("Per-Department Summary")
        headers = [
            "Department", "Total Students", "Avg Attendance (%)",
            "Eligible", "Ineligible",
        ]
        rows = get_department_summary(threshold)
        if not rows:
            st.info("No data available yet.")
        else:
            st.dataframe(
                [dict(zip(headers, r)) for r in rows],
                use_container_width=True,
            )
            render_export_buttons(
                "Department Summary", "dept_summary", headers, rows,
            )

    # ------------------------------------------------------------------
    # 3b. Course breakdown
    # ------------------------------------------------------------------
    elif report == "Course Breakdown":
        st.subheader("Per-Course Breakdown")
        course_headers = [
            "Course Code", "Course Title", "Department",
            "Enrolled", "Avg Attendance (%)", "Eligible", "Ineligible",
        ]
        course_rows = get_course_breakdown(threshold)
        if not course_rows:
            st.info("No data available yet.")
        else:
            st.dataframe(
                [dict(zip(course_headers, r)) for r in course_rows],
                use_container_width=True,
            )
            render_export_buttons(
                "Course Breakdown", "course_breakdown",
                course_headers, course_rows,
            )

        st.markdown("---")
        st.subheader("Ineligible Students")
        inelig_headers = [
            "Matric No", "Full Name", "Department",
            "Course Code", "Course Title", "Attendance (%)",
        ]
        inelig_rows = get_ineligible_students(threshold)
        if not inelig_rows:
            st.success("No students are currently below the threshold.")
        else:
            st.warning(
                f"{len(inelig_rows)} student-course record(s) below {threshold}%."
            )
            st.dataframe(
                [dict(zip(inelig_headers, r)) for r in inelig_rows],
                use_container_width=True,
            )

            render_export_buttons(
                "Ineligible Students", "ineligible_students",
                inelig_headers, inelig_rows,
                all_ineligible=True,
            )

    # ------------------------------------------------------------------
    # 3c. Individual student
    # ------------------------------------------------------------------
    elif report == "Individual Student":
        st.subheader("Individual Student Report")
        all_students = get_all_students()
        if not all_students:
            st.info("No students registered yet.")
            return

        options = {
            f"{matric} - {name}": sid
            for sid, matric, name in all_students
        }
        chosen_label = st.selectbox("Select student", list(options.keys()))
        chosen_id = options[chosen_label]

        data = get_individual_report(chosen_id, threshold)
        student = data["student"]
        courses = data["courses"]

        if not student:
            st.error("Student record not found.")
            return

        matric, full_name, email, dept, prog, level = student

        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**Name:** {full_name}")
            st.markdown(f"**Matric No:** `{matric}`")
            st.markdown(f"**Email:** {email}")
        with c2:
            st.markdown(f"**Department:** {dept}")
            st.markdown(f"**Programme:** {prog}")
            st.markdown(f"**Level:** {level}")

        st.markdown("---")

        if not courses:
            st.info("No attendance records found for this student.")
            return

        course_headers = [
            "Course Code", "Course Title",
            "Sessions Present", "Total Sessions",
            "Attendance (%)", "Eligible",
        ]
        st.dataframe(
            [dict(zip(course_headers, row)) for row in courses],
            use_container_width=True,
        )

        flat_rows = [(matric, full_name, *row) for row in courses]
        flat_headers = ["Matric No", "Full Name"] + course_headers
        render_export_buttons(
            f"Report - {full_name}",
            f"{matric}_report",
            flat_headers,
            flat_rows,
            report_key=f"individual_{chosen_id}",
            eligible_col=flat_headers.index("Eligible"),
        )
