import threading
import time

import streamlit as st

from chat import answer
from news_ingest import collection, ingest

st.set_page_config(page_title="NewsBot", page_icon="📰", layout="centered")

st.markdown("""
<style>
.stApp {background: radial-gradient(circle at top, #1f2340 0%, #0e1018 55%);}
.hero {text-align:center; padding: 0.5rem 0 1.5rem;}
.hero h1 {font-size: 3rem; margin:0;
  background: linear-gradient(90deg, #ff6b6b, #ffb86b, #7aa2ff);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;}
.hero p {color:#9aa0b5;}
.stButton button {border-radius:14px; border:1px solid #333a5c;
  background:#171a2b; min-height:3.2rem;}
.stButton button:hover {border-color:#ff6b6b; color:#ff6b6b;}
[data-testid="stChatMessage"] {background:#171a2bcc;
  border:1px solid #2a2f4a; border-radius:16px; padding:1rem;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def start_refresh():
    def loop():
        while True:
            try:
                ingest()
            except Exception as err:
                print("Refresh failed:", err)
            time.sleep(30 * 60)

    threading.Thread(target=loop, daemon=True).start()


start_refresh()
st.session_state.setdefault("messages", [])
picked = None
topics = {
    "🇮🇳 India": "Latest news in India",
    "🌍 World": "Latest world news",
    "🏏 Sports": "Latest sports news",
    "💻 Tech": "Latest technology news",
}

with st.sidebar:
    st.title("📰 NewsBot")
    st.metric("Articles stored", collection.count())
    st.caption("🟢 Refreshes every 30 minutes")
    st.divider()
    st.subheader("Quick topics")
    for label, prompt in topics.items():
        if st.button(label, key=f"side_{label}", width="stretch"):
            picked = prompt
    st.divider()
    if st.button("🗑️ Clear chat", width="stretch"):
        st.session_state.messages = []

st.markdown("""
<div class="hero">
  <h1>What's happening today?</h1>
  <p>Ask anything about current affairs. Verify important news at the source.</p>
</div>
""", unsafe_allow_html=True)

if not st.session_state.messages and not picked:
    cols = st.columns(2)
    for i, (label, prompt) in enumerate(topics.items()):
        if cols[i % 2].button(f"{label}: {prompt}", width="stretch"):
            picked = prompt

avatars = {"user": "🧑", "assistant": "📰"}
for m in st.session_state.messages:
    st.chat_message(m["role"], avatar=avatars[m["role"]]).markdown(m["text"])

question = st.chat_input("Ask about the news...") or picked
if question:
    history = "\n".join(
        f"{m['role']}: {m['text']}" for m in st.session_state.messages[-6:])
    st.chat_message("user", avatar=avatars["user"]).markdown(question)
    with st.chat_message("assistant", avatar=avatars["assistant"]):
        with st.spinner("Reading the news..."):
            try:
                reply = answer(question, history).replace("$", "\\$")
            except Exception as err:
                print(err)
                reply = "The news service is busy. Please try again in a minute."
        st.markdown(reply)
    st.session_state.messages += [
        {"role": "user", "text": question},
        {"role": "assistant", "text": reply},
    ]