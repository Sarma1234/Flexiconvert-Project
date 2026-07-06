import streamlit as st

st.set_page_config(
    page_title="FlexiConvert",
    page_icon="🟧",
    layout="wide"
)

# Initialize login state
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

st.title("FlexiConvert")
st.write("Use the sidebar to navigate.")

if not st.session_state.logged_in:
    st.info("Please login to access the converter.")
else:
    st.success("You are logged in ✅")


