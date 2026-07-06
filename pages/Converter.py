import streamlit as st
from PIL import Image
from io import BytesIO

# 🔒 Protect page
if "logged_in" not in st.session_state or not st.session_state.logged_in:
    st.warning("Please login first")
    st.switch_page("pages/login.py")

# ---------- CSS ----------
st.markdown("""
<style>
.title {
    color: #FF5722;
    font-size: 42px;
    font-weight: 700;
    text-align: center;
}
.subtitle {
    color: #555;
    font-size: 20px;
    text-align: center;
    margin-bottom: 30px;
}
.upload-box {
    padding: 30px;
    background-color: #f8f8f8;
    border-radius: 15px;
    border: 2px dashed #ddd;
    width: 60%;
    margin: auto;
}
</style>
""", unsafe_allow_html=True)

# ---------- UI ----------
st.markdown('<div class="title">FlexiConvert</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Online Image Converter</div>', unsafe_allow_html=True)

st.markdown('<div class="upload-box">', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    "Choose your image",
    type=["jpg", "png", "jpeg", "webp", "bmp", "tiff"]
)

output_format = st.selectbox(
    "Choose output format",
    ["png", "jpg", "webp", "bmp", "tiff"]
)

if st.button("Convert"):
    if uploaded_file is None:
        st.warning("Please upload an image first")
    else:
        img = Image.open(uploaded_file)

        if output_format == "jpg":
            img = img.convert("RGB")

        buffer = BytesIO()
        format_map = {
            "jpg": "JPEG",
            "png": "PNG",
            "webp": "WEBP",
            "bmp": "BMP",
            "tiff": "TIFF"
        }

        img.save(buffer, format=format_map[output_format])
        buffer.seek(0)

        st.success("Conversion successful!")
        st.download_button(
            "Download Image",
            buffer,
            file_name=f"converted.{output_format}",
            mime=f"image/{output_format}"
        )

st.markdown('</div>', unsafe_allow_html=True)

# Logout
if st.button("Logout"):
    st.session_state.logged_in = False
    st.switch_page("pages/login.py")
