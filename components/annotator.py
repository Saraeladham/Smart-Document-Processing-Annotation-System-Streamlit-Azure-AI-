"""
annotator.py — Manual bounding-box annotation via drag-to-draw.

Flow:
  1. Upload document image
  2. Draw rectangles directly on the image
  3. Each rectangle gets a label you type manually
  4. Save → stored in JSON + CSV via annotation_store
"""

import io
import streamlit as st
from PIL import Image
from streamlit_drawable_canvas import st_canvas

from utils.annotation_store import (
    save_annotations,
    get_annotations_for_file,
    load_as_dataframe,
    delete_annotations,
)

DEFAULT_LABELS = [
    "Name", "ID Number", "Date of Birth", "Address",
    "Issue Date", "Expiry Date", "Nationality",
    "Phone", "Email", "Amount", "Invoice ID",
    "Vendor", "Tax", "Total",
]

# Canvas display width (px) — image is scaled to this
CANVAS_WIDTH = 700


def _load_image(uploaded_file) -> Image.Image:
    uploaded_file.seek(0)
    return Image.open(io.BytesIO(uploaded_file.read())).convert("RGB")


def _scale_bbox(rect: dict, scale: float) -> list[int]:
    """Convert canvas rect (scaled coords) back to original image coords."""
    x = int(rect["left"] / scale)
    y = int(rect["top"] / scale)
    w = int(rect["width"] / scale)
    h = int(rect["height"] / scale)
    return [x, y, w, h]


def render_annotator():
    st.subheader("✏️ Manual Document Annotator")
    st.markdown(
        "Upload a document image, **draw rectangles** over the fields you want to label, "
        "then assign a name to each box."
    )

    # ── Upload ────────────────────────────────────────────────────────────────
    uploaded_file = st.file_uploader(
        "Upload document image",
        type=["png", "jpg", "jpeg", "tiff", "bmp"],
        key="annotator_uploader",
    )

    if not uploaded_file:
        _render_saved_table()
        return

    file_name = uploaded_file.name

    # Load image and compute scale factor
    img = _load_image(uploaded_file)
    orig_w, orig_h = img.size
    scale = CANVAS_WIDTH / orig_w
    canvas_h = int(orig_h * scale)
    img_display = img.resize((CANVAS_WIDTH, canvas_h), Image.LANCZOS)

    # Init session state for this file
    if st.session_state.get("annotation_file") != file_name:
        st.session_state["annotation_file"] = file_name
        st.session_state["pending_rects"] = []   # drawn but not yet labeled
        st.session_state["current_annotations"] = get_annotations_for_file(file_name)

    # ── Label selector (shown above canvas so user picks before drawing) ──────
    st.markdown("#### 1️⃣ Choose a label, then draw a box on the document")
    col_label, col_custom = st.columns([2, 2])
    with col_label:
        label_choice = st.selectbox("Label", DEFAULT_LABELS + ["Custom…"], key="label_pick")
    with col_custom:
        custom_label = st.text_input(
            "Custom label",
            placeholder="Type label name…",
            key="custom_label",
            disabled=(label_choice != "Custom…"),
        )
    active_label = custom_label.strip() if label_choice == "Custom…" else label_choice

    st.markdown("#### 2️⃣ Draw rectangle(s) on the document")
    st.caption("🖱️ Click and drag to draw. Each box you draw will be captured below.")

    # ── Drawable Canvas ───────────────────────────────────────────────────────
    canvas_result = st_canvas(
        fill_color="rgba(0, 120, 212, 0.15)",   # Azure blue tint
        stroke_width=2,
        stroke_color="#0078D4",
        background_image=img_display,
        update_streamlit=True,
        height=canvas_h,
        width=CANVAS_WIDTH,
        drawing_mode="rect",
        key="annotation_canvas",
    )

    # ── Capture newly drawn rectangles ────────────────────────────────────────
    drawn_rects = []
    if canvas_result.json_data and canvas_result.json_data.get("objects"):
        for obj in canvas_result.json_data["objects"]:
            if obj.get("type") == "rect" and obj.get("width", 0) > 5 and obj.get("height", 0) > 5:
                drawn_rects.append(obj)

    # ── Add annotation button ─────────────────────────────────────────────────
    st.markdown("#### 3️⃣ Confirm and add the drawn box(es)")

    if drawn_rects:
        st.info(f"📐 {len(drawn_rects)} rectangle(s) drawn on canvas. "
                f"Click **Add** to save them with label **'{active_label}'**.")

        col_add, col_clear = st.columns(2)
        with col_add:
            if st.button("➕ Add Annotation(s)", type="primary", disabled=not active_label):
                if not active_label:
                    st.warning("Please select or type a label first.")
                else:
                    added = 0
                    for rect in drawn_rects:
                        bbox = _scale_bbox(rect, scale)
                        # Avoid exact duplicates
                        new_ann = {
                            "label": active_label,
                            "value": "",          # value left blank — filled by OCR matching later
                            "bbox": bbox,
                        }
                        st.session_state["current_annotations"].append(new_ann)
                        added += 1
                    st.success(f"✅ Added {added} annotation(s) with label **{active_label}**")
                    st.rerun()
    else:
        st.caption("No rectangles drawn yet. Draw on the image above.")

    st.divider()

    # ── Current annotations list ──────────────────────────────────────────────
    current = st.session_state.get("current_annotations", [])
    if current:
        st.markdown(f"#### 📋 Annotations for `{file_name}` — {len(current)} boxes")

        for i, ann in enumerate(current):
            c_label, c_bbox, c_val, c_del = st.columns([2, 3, 3, 1])
            c_label.markdown(f"**{ann['label']}**")
            c_bbox.markdown(f"bbox: `{ann['bbox']}`")

            # Inline editable value (for when user wants to type the text manually)
            new_val = c_val.text_input(
                "Value (optional)",
                value=ann.get("value", ""),
                key=f"val_{i}",
                label_visibility="collapsed",
                placeholder="Type text value…",
            )
            st.session_state["current_annotations"][i]["value"] = new_val

            if c_del.button("🗑️", key=f"del_{i}"):
                st.session_state["current_annotations"].pop(i)
                st.rerun()

        st.markdown("")
        save_col, clear_col = st.columns(2)
        with save_col:
            if st.button("💾 Save All Annotations", type="primary"):
                save_annotations(file_name, st.session_state["current_annotations"])
                st.success(f"✅ Saved {len(current)} annotations for `{file_name}`")
        with clear_col:
            if st.button("🗑️ Delete All for This File"):
                delete_annotations(file_name)
                st.session_state["current_annotations"] = []
                st.rerun()
    else:
        st.info("No annotations yet for this file. Draw boxes above and click Add.")

    st.divider()
    _render_saved_table()


def _render_saved_table():
    st.markdown("#### 🗃️ All Saved Annotations")
    df = load_as_dataframe()
    if df.empty:
        st.info("No annotations saved yet.")
        return
    st.dataframe(df, use_container_width=True)
    st.download_button(
        "⬇️ Download CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="annotations.csv",
        mime="text/csv",
    )