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

# Streamlit reruns this file on every action, so keep the chat in session_state
if "messages" not in st.session_state:
    st.session_state.messages = list(start_messages)
    st.session_state.chat = []

for role, text in st.session_state.chat:
    st.chat_message(role).markdown(text)

question = st.chat_input("What should I research?")

if question:
    st.chat_message("user").markdown(question)
    st.session_state.chat.append(("user", question))
    st.session_state.messages.append({"role": "user", "content": question})

    with st.chat_message("assistant"):
        try:
            with st.status("Working...") as status:
                answer = run_agent(
                    st.session_state.messages, web_mode=True, log=st.write
                )
                status.update(label="Done", state="complete")
            st.markdown(answer)
            st.session_state.chat.append(("assistant", answer))
        except Exception as e:
            st.error(f"Something went wrong: {e}")

if st.session_state.chat and st.session_state.chat[-1][0] == "assistant":
    st.download_button(
        "Download last answer",
        st.session_state.chat[-1][1],
        file_name="report.md",
    )
