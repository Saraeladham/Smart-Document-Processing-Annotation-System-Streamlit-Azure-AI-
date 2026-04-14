"""
Results component — renders raw JSON and structured table side by side.
"""

import json
import streamlit as st
import pandas as pd
from utils.formatters import result_to_dataframe


def render_results(result: dict):
    if not result:
        st.warning("No results to display.")
        return

    # Surface errors clearly
    if "error" in result:
        st.error(f"❌ {result['error']}")
        return

    st.divider()
    st.subheader("📊 Results")

    col_json, col_table = st.columns(2, gap="large")


    if result.get("model_id") == "annotation-based":
        _render_annotation_result(result)
        return

    # ── Raw JSON ──────────────────────────────────────────────────────────────
    with col_json:
        st.markdown("#### 🗂️ Raw JSON Output")
        st.json(result, expanded=True)
        json_str = json.dumps(result, indent=2, ensure_ascii=False)
        st.download_button(
            label="⬇️ Download JSON",
            data=json_str,
            file_name="result.json",
            mime="application/json",
        )

    # ── Structured table ──────────────────────────────────────────────────────
    with col_table:
        st.markdown("#### 📋 Structured Table")
        model_id = result.get("model_id", "")
        df = result_to_dataframe(result, model_id)

        if df is not None and not df.empty:
            st.dataframe(df, use_container_width=True)
            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇️ Download CSV",
                data=csv,
                file_name="result.csv",
                mime="text/csv",
            )
        else:
            st.info("No tabular data could be extracted. Check the JSON output.")
            


def _render_annotation_result(result: dict):
    """Special renderer for annotation-based extraction results."""
    if "warning" in result:
        st.warning(result["warning"])

    st.markdown(f"**File:** `{result.get('file_name', '—')}`  |  "
                f"**Match rate:** `{result.get('match_rate', '—')}`")

    matched = result.get("matched_fields", [])
    unmatched = result.get("unmatched_annotations", [])

    col_a, col_b = st.columns(2, gap="large")

    with col_a:
        st.markdown("#### ✅ Matched Fields")
        if matched:
            df_matched = pd.DataFrame(matched)
            st.dataframe(df_matched, use_container_width=True)
        else:
            st.info("No fields matched.")

    with col_b:
        st.markdown("#### ⚠️ Unmatched Annotations")
        if unmatched:
            df_unmatched = pd.DataFrame(unmatched)
            st.dataframe(df_unmatched, use_container_width=True)
            st.caption("These annotation values were not found in the OCR output. "
                       "Check value spelling or re-annotate.")
        else:
            st.success("All annotations matched!")

    with st.expander("📄 Full OCR Text"):
        st.text(result.get("ocr_content", ""))