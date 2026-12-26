import streamlit as st
import pandas as pd
from fpdf import FPDF

INELIGIBLE_RED = (178, 34, 34)
NORMAL_TEXT = (26, 26, 26)
HEADER_FILL = (77, 9, 9)
HEADER_TEXT = (255, 252, 246)
ROW_FILL_A = (255, 252, 246)
ROW_FILL_B = (245, 240, 235)

_INELIGIBLE_STRINGS = {"false", "no", "ineligible", "0"}


def _safe(text) -> str:
    """Strip characters unsupported by core Helvetica (e.g. em dash —)."""
    return str(text).encode("latin-1", errors="replace").decode("latin-1")


def _is_ineligible_value(value) -> bool:
    """Interpret a value from an 'Eligible' column as ineligible or not.
    Accepts bools, 0/1, and common string forms ('Yes'/'No',
    'Eligible'/'Ineligible', 'True'/'False')."""
    if isinstance(value, bool):
        return not value
    return str(value).strip().lower() in _INELIGIBLE_STRINGS


# ---------------------------------------------------------------------------
# CSV export
# ---------------------------------------------------------------------------
def to_csv_bytes(headers: list, rows: list) -> bytes:
    """Build CSV bytes from a headers/rows table via pandas' df.to_csv()."""
    df = pd.DataFrame(rows, columns=headers)
    return df.to_csv(index=False).encode("utf-8")


# ---------------------------------------------------------------------------
# PDF export
# ---------------------------------------------------------------------------
def to_pdf_bytes(
    title: str,
    headers: list,
    rows: list,
    eligible_col=None,
    all_ineligible: bool = False,
) -> bytes:
    """Build a table PDF from a headers/rows table.

    eligible_col : index into each row of an 'Eligible' value. If given,
        rows where that value reads as ineligible are printed in red.
    all_ineligible : if True, every row is printed in red regardless of
        eligible_col (for reports that are, by definition, all-ineligible
        records with no per-row flag, e.g. "Ineligible Students").
    """
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, _safe(title), new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.ln(4)

    col_w = 190 / max(len(headers), 1)

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_fill_color(*HEADER_FILL)
    pdf.set_text_color(*HEADER_TEXT)
    for h in headers:
        pdf.cell(col_w, 8, _safe(h), border=1, fill=True)
    pdf.ln()


    pdf.set_font("Helvetica", "", 8)
    if not rows:
        pdf.set_text_color(*NORMAL_TEXT)
        pdf.cell(190, 8, "No records found.", border=1, align="C")
        pdf.ln()
    else:
        for i, row in enumerate(rows):
            ineligible = all_ineligible or (
                eligible_col is not None
                and eligible_col < len(row)
                and _is_ineligible_value(row[eligible_col])
            )
            pdf.set_text_color(*(INELIGIBLE_RED if ineligible else NORMAL_TEXT))
            pdf.set_fill_color(*(ROW_FILL_A if i % 2 == 0 else ROW_FILL_B))
            for cell in row:
                pdf.cell(
                    col_w, 7, _safe(cell if cell is not None else ""),
                    border=1, fill=True,
                )
            pdf.ln()

    pdf.set_text_color(*NORMAL_TEXT)
    return bytes(pdf.output())


# ---------------------------------------------------------------------------
# Streamlit integration — click-to-generate, cached in session_state
# ---------------------------------------------------------------------------
def render_export_buttons(
    label: str,
    filename: str,
    headers: list,
    rows: list,
    report_key=None,
    eligible_col=None,
    all_ineligible: bool = False,
) -> None:
    
    report_key = report_key or filename
    csv_state_key = f"_export_csv__{report_key}"
    pdf_state_key = f"_export_pdf__{report_key}"

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Generate CSV", key=f"_gen_csv__{report_key}"):
            st.session_state[csv_state_key] = to_csv_bytes(headers, rows)
        if csv_state_key in st.session_state:
            st.download_button(
                "Download CSV",
                data=st.session_state[csv_state_key],
                file_name=f"{filename}.csv",
                mime="text/csv",
                key=f"_dl_csv__{report_key}",
            )
    with col2:
        if st.button("Generate PDF", key=f"_gen_pdf__{report_key}"):
            st.session_state[pdf_state_key] = to_pdf_bytes(
                label, headers, rows,
                eligible_col=eligible_col, all_ineligible=all_ineligible,
            )
        if pdf_state_key in st.session_state:
            st.download_button(
                "Download PDF",
                data=st.session_state[pdf_state_key],
                file_name=f"{filename}.pdf",
                mime="application/pdf",
                key=f"_dl_pdf__{report_key}",
            )


def clear_export_cache(prefix: str = "") -> None:
    for key in list(st.session_state.keys()):
        if key.startswith("_export_csv__" + prefix) or key.startswith(
            "_export_pdf__" + prefix
        ):
            del st.session_state[key]
