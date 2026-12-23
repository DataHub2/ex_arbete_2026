"""Connects streamlit to Databricks (vector search and the LLM)"""

import sys
from pathlib import Path

from databricks.sdk import WorkspaceClient
ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))

from src.prompts import REFUSAL_SENTENCE
from src.rag import RagConfig, RagPipeline


class SdkIndex:
    """Searches the vector index with databricks-sdk"""
    def __init__(self, client, index_name):
        self.client = client
        self.index_name = index_name

    def similarity_search(self, query_text, columns, num_results):
        """Returns the chunks most similar to the question, in the format rag.py expects"""
        response = self.client.vector_search_indexes.query_index(
            index_name=self.index_name,
            columns=columns,
            query_text=query_text,
            num_results=num_results,
        )
        return {"result": {"data_array": response.result.data_array}}


def make_pipelines():
    """Pipelines one for each variant"""
    client = WorkspaceClient()
    pipelines = {}
    for variant in ["A", "B"]:
        cfg = RagConfig(variant=variant)
        index = SdkIndex(client, cfg.index_name)
        pipelines[variant] = RagPipeline(cfg, index=index, llm_client=client)
    return pipelines


def ask(pipelines, question, variants):
    """Search once, each variant answer from the same chunks"""
    chunks = pipelines[variants[0]].retrieve(question)
    answers = {}
    for variant in variants:
        result = pipelines[variant].generate(question, chunks)
        result["declined"] = REFUSAL_SENTENCE in result["answer"]
        answers[variant] = result
    return chunks, answers