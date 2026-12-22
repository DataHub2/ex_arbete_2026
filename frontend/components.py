"""Shows the answer and the chunks it was built from"""

import streamlit as st


def show_answer(title, result):
    """Shows one answer with a title and how long it took"""
    st.subheader(title)
    st.markdown(result["answer"])
    st.caption(f"Answered in {result['latency_ms']} ms")


def show_chunks(chunks):
    """Shows the chunks the search found"""
    st.subheader("Sources")
    for chunk in chunks:
        label = f"{chunk['document']} > {chunk['section']} (score {chunk['score']:.2f})"
        with st.expander(label):
            st.markdown(chunk["text"])