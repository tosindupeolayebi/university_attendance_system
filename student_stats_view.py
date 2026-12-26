"""
student_stats_view.py

"""

import streamlit as st
from reports import get_attendance_by_student, get_threshold, get_student_session_detail


def _colour(pct: float, threshold: float) -> str:
    if pct >= threshold:
        return "#22c55e"
    if pct >= threshold - 10:
        return "#f59e0b"
    return "#ef4444"


def _progress_html(pct: float, threshold: float) -> str:
    colour = _colour(pct, threshold)
    filled = min(float(pct or 0), 100)
    return (
        f"<div style='background:#e5e7eb;border-radius:6px;height:12px;width:100%;margin:6px 0;'>"
        f"<div style='width:{filled}%;height:12px;border-radius:6px;"
        f"background:{colour};'></div></div>"
    )


def render_attendance_stats() -> None:
    user_id = st.session_state.get("user_id")
    if not user_id:
        st.error("No active session — please log in again.")
        st.stop()

    threshold = get_threshold()

    try:
        rows = get_attendance_by_student(user_id)
    except Exception as exc:
        st.error(f"Could not load attendance data: {exc}")
        return

    if not rows:
        st.info("No attendance records found yet.")
        return

    # ── Single metric at the top ──────────────────────────────────────
    total           = len(rows)
    eligible_count  = sum(1 for r in rows if float(r[4] or 0) >= threshold)

    st.markdown(
        f"""
        <div style="background:#4D0909;border-radius:12px;padding:20px 28px;
                    margin-bottom:24px;display:inline-block;min-width:220px;">
            <div style="color:rgba(255,252,246,0.7);font-size:13px;margin-bottom:4px;">
                Courses Eligible For
            </div>
            <div style="color:#FFFCF6;font-size:36px;font-weight:bold;">
                {eligible_count}<span style="font-size:20px;opacity:0.7;">/{total}</span>
            </div>
            <div style="color:rgba(255,252,246,0.6);font-size:12px;margin-top:4px;">
                Threshold: {threshold}%
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    for course_code, course_title, present, total_sess, pct in rows:
        pct_f        = float(pct or 0)
        eligible     = pct_f >= threshold
        badge_colour = "#22c55e" if eligible else "#ef4444"
        badge_label  = "Eligible" if eligible else "Ineligible"

        left, right = st.columns([4, 1])
        with left:
            st.markdown(f"**{course_code} — {course_title}**")
            st.markdown(
                f"Present: **{present}** / Total sessions: **{total_sess}**"
            )
            st.markdown(_progress_html(pct_f, threshold), unsafe_allow_html=True)
            st.markdown(
                f"<small style='color:{_colour(pct_f, threshold)};'>"
                f"<b>{pct_f:.1f}%</b></small>",
                unsafe_allow_html=True,
            )
        with right:
            st.markdown(
                f"<div style='background:{badge_colour}22;border:1.5px solid "
                f"{badge_colour};border-radius:8px;padding:8px 10px;"
                f"text-align:center;color:{badge_colour};font-weight:600;"
                f"margin-top:16px;font-size:13px;'>{badge_label}</div>",
                unsafe_allow_html=True,
            )

        # ── Expandable session detail ─────────────────────────────────
        with st.expander(f"View sessions — {course_code}"):
            try:
                sessions = get_student_session_detail(user_id, course_code)
            except Exception as exc:
                st.error(f"Could not load sessions: {exc}")
                continue

            if not sessions:
                st.info("No sessions recorded for this course yet.")
            else:
                for sess_title, sess_date, status in sessions:
                    date_str = sess_date.strftime("%d %b %Y") if sess_date else "—"

                    if status == "Present":
                        icon   = "✅"
                        colour = "#22c55e"
                    elif status == "Absent":
                        icon   = "❌"
                        colour = "#ef4444"
                    else:
                        icon   = "⚪"
                        colour = "#888888"

                    s1, s2, s3 = st.columns([3, 2, 1])
                    with s1:
                        st.markdown(f"**{sess_title}**")
                    with s2:
                        st.caption(date_str)
                    with s3:
                        st.markdown(
                            f"<span style='color:{colour};font-weight:600;'>"
                            f"{icon} {status}</span>",
                            unsafe_allow_html=True,
                        )

        st.markdown("---")

    # ── Ineligibility warning at the bottom ──────────────────────────
    ineligible_count = total - eligible_count
    if ineligible_count > 0:
        st.warning(
            f"You are ineligible in **{ineligible_count}** course(s) "
            f"(below {threshold}%). Contact your lecturer or administrator."
        )
