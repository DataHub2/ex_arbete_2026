"""Shows the answer and the chunks it was built from"""

import html
import streamlit as st


def show_answer(title, result):
    """Shows one answer with a title and how long it took"""
    with st.container(border=True):
        st.subheader(title)
        st.markdown(result["answer"])
        st.caption(f"Answered in {result['latency_ms']} ms")


def show_chunks(chunks):
    """Shows the sources in one box"""
    with st.expander(f"Sources ({len(chunks)})"):
        for chunk in chunks:
            name = f"{chunk['document']} > {chunk['section']}"
            text = html.escape(chunk["text"])
            st.markdown(
                f'<details class="source"><summary>{html.escape(name)}'
                f' <span class="score">score {chunk["score"]:.2f}</span></summary>'
                f"<p>{text}</p></details>",
                unsafe_allow_html=True,
            )