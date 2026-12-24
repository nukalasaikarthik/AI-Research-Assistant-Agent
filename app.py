import os

import streamlit as st

# Show the title first, so the page is not blank while libraries load
st.title("AI Research Assistant Agent")

# On Streamlit Cloud the keys come from Secrets; on your PC they come from .env
try:
    for name, value in st.secrets.items():
        os.environ[name] = str(value)
except FileNotFoundError:
    pass

from agent import run_agent, messages as start_messages
