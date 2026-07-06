import streamlit as st

st.title("Sign Up")

username = st.text_input("Create Username")
password = st.text_input("Create Password", type="password")

if st.button("Register"):
    st.success("Signup successful! Please login.")
    st.switch_page("pages/login.py")

