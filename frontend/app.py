"""A Streamlit page where you can ask the policy chatbot a question"""

import streamlit as st
from backend import make_pipelines, ask
from components import show_answer, show_chunks

st.set_page_config(page_title="Nordljus policy assistant", layout="wide")
st.markdown(
    """
    <style>
    :root {--content-width: 80rem;}
    [data-testid="stMainBlockContainer"] {
        max-width: var(--content-width);
        padding-top: 1.5rem;
    }
    /* Hides the top bar */
    [data-testid="stHeader"] {
        display: none;
    }
    /* Hides the line at the top of the page */
    [data-testid="stDecoration"] {
        display: none;
    }
    /* Smaller headings */
    h1 {
        font-size: 2rem !important;
    }
    h3 {
        font-size: 1.05rem !important;
        color: #9CC3FF !important;
    }
    /* Smaller text in the answers */
    [data-testid="stMarkdownContainer"] p {
        font-size: 0.92rem;
        line-height: 1.6;
    }
    /* Less space between the parts of the page */
    [data-testid="stVerticalBlock"] {
        gap: 0.6rem;
    }
    /* The question box is toned down until you point at it or click in it */
    [data-testid="stTextArea"] textarea {
        opacity: 0.55;
        transition: opacity 0.2s;
    }
    [data-testid="stTextArea"] textarea:hover,
    [data-testid="stTextArea"] textarea:focus {
        opacity: 1;
    }
    /* The Clear button is toned down until you point at it */
    .st-key-clear button {
        opacity: 0.5;
        transition: opacity 0.2s;
    }
    .st-key-clear button:hover {
        opacity: 1;
    }
    /* A thin line between the sources */
    .source {
        border-bottom: 1px solid rgba(255, 255, 255, 0.12);
        padding: 0.2rem 0;
    }
    .source:last-of-type {
        border-bottom: none;
    }
    /* Sources: click a name to show the text */
    .source summary {
        cursor: pointer;
        font-weight: 600;
        color: #9CC3FF;
        list-style: none;
        padding: 0.3rem 0;
        display: flex;
        align-items: baseline;
        gap: 0.6rem;
    }
    /* Hide the browser arrow */
    .source summary::-webkit-details-marker {
        display: none;
    }
    /* "show text" / "hide" after the name */
    .source summary::after {
        content: "show text";
        font-size: 0.75rem;
        font-weight: 400;
        opacity: 0.6;
        order: 1;
    }
    .source[open] summary::after {
        content: "hide";
    }
    /* Document name in small grey text after the section */
    .source .document {
        font-weight: 400;
        font-size: 0.8rem;
        color: #E6EAF2;
        opacity: 0.55;
    }
    /* Score on the far right */
    .source .score {
        font-weight: 400;
        font-size: 0.8rem;
        opacity: 0.6;
        order: 2;
        margin-left: auto;
    }
    /* The text of a source */
    .source p {
        opacity: 0.85;
        font-size: 0.88rem;
        margin: 0.2rem 0 0.6rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_pipelines():
    """Makes the pipelines once and reuses them on every click"""
    return make_pipelines()


# Example questions from our test set
EXAMPLES = [
    "How many vacation days do I get?",
    "Can I stay home when my kid is sick?",
    "Can I paste an API key into Nordljus Assistant to debug a problem?",
    "Can I put a client quote into Nordljus Assistant, and into Microsoft 365 Copilot?",
    "What is our wellness allowance?",
]


def use_example():
    """Saves the chosen example so it is asked on this run"""
    chosen = st.session_state["example"]
    if chosen:
        st.session_state["example_question"] = chosen
        st.session_state["example"] = None


st.title("Nordljus policy assistant", anchor=False)
st.caption("Ask about the policies of Nordljus Consulting AB")

# clear_on_submit empties the box after Ask
with st.form("ask", clear_on_submit=True):
    typed = st.text_area("Your question", placeholder="Ask about a Nordljus policy...", height=68)
    # Ask and Clear next to each other.
    with st.container(horizontal=True, gap="small"):
        asked = st.form_submit_button("Ask", type="primary")
        st.form_submit_button("Clear", type="tertiary", key="clear")

example = st.session_state.pop("example_question", None)
if asked:
    question = typed.strip()
elif example:
    question = example
else:
    question = ""

# The example questions are only shown before a question is asked
if not asked and not example:
    st.pills("Try a question", EXAMPLES, key="example", on_change=use_example)

if asked and not question:
    st.warning("Write a question first.")
elif question:
    st.markdown(f"**You asked:** {question}")
    with st.spinner("Thinking..."):
        chunks, answers = ask(get_pipelines(), question, ["A", "B"])

    left, right = st.columns(2)
    with left:
        show_answer("Variant A", answers["A"])
    with right:
        show_answer("Variant B", answers["B"])

    show_chunks(chunks)