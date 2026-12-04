# Frontend architecture

This is a plan, not a description of something that is built. Only `frontend/app.py`
exists so far, and it is a page with a question box that does not answer yet.

The frontend will be a small Streamlit app where a user can ask about the policies and
see the answer from Variant A, Variant B or both side by side. It saves nothing to the
experiment tables. It is a demo only.

## Files

- `frontend/app.py` - the page with the question box and the choice of variant
- `frontend/backend.py` - connects to Databricks and sets up the RAG pipeline
- `frontend/components.py` - shows the answer and the chunks it used
- `app.yaml` - tells Databricks Apps to start `frontend/app.py`
- `requirements.txt` - streamlit and databricks-sdk

`app.yaml` is in the root of this repo so the app can import `src/rag.py`. The app uses
the same pipeline as the experiment and we do not change `src/`.