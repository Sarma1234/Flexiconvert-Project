import streamlit as st

st.title("Login")

username = st.text_input("Username")
password = st.text_input("Password", type="password")

if st.button("Login"):
    if username == "admin" and password == "1234":
        st.session_state.logged_in = True
        st.success("Login successful")

        # Redirect to Improve UI page
        st.switch_page("pages/Converter.py")
    else:
        st.error("Invalid username or password")


