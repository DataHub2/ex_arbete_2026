"""Shows the answer and the chunks it was built from"""

import html
import streamlit as st


def show_answer(title, result):
    """Shows one answer in a box with a title and how long it took"""
    with st.container(border=True):
        st.subheader(title, anchor=False)
        if result["declined"]:
            st.markdown(":red-badge[Declined]")
        st.markdown(result["answer"])
        st.caption(f"Answered in {result['latency_ms']} ms")


def show_chunks(chunks):
    """Shows the sources in one box, click a source to read its text."""
    sources = []
    for chunk in chunks:
        text = chunk["text"]
        heading = f"{chunk['document']} - {chunk['section']}"
        if text.startswith(heading):
            text = text[len(heading):].strip()

        text = html.escape(text).replace("\n", "<br>")

        sources.append(
            f'<details class="source"><summary>'
            f'<span class="section">{html.escape(chunk["section"])}</span>'
            f'<span class="document">{html.escape(chunk["document"])}</span>'
            f'<span class="score">score {chunk["score"]:.2f}</span>'
            f"</summary><p>{text}</p></details>"
        )

    with st.expander(f"Sources ({len(chunks)})"):
        st.markdown("\n".join(sources), unsafe_allow_html=True)