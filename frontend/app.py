"""A small Streamlit page where you can ask the policy chatbot a question"""

import streamlit as st
from backend import make_pipelines, ask
from components import show_answer, show_chunks

st.set_page_config(page_title="Nordljus policy assistant", layout="wide")


@st.cache_resource
def get_pipelines():
    """Makes the pipelines once and reuses them on every click"""
    return make_pipelines()


st.title("Nordljus policy assistant")
st.caption("Ask about the policies of Nordljus Consulting AB")

with st.form("ask"):
    question = st.text_area("Your question", placeholder="Ask about a Nordljus policy...")
    asked = st.form_submit_button("Ask", type="primary")
    
if asked and not question.strip():
    st.warning("Write a question first.")
elif asked:
    with st.spinner("Thinking..."):
        chunks, answers = ask(get_pipelines(), question, ["A", "B"])

    left, right = st.columns(2)
    with left:
        show_answer("Variant A", answers["A"])
    with right:
        show_answer("Variant B", answers["B"])

    show_chunks(chunks)