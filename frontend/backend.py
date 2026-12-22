# connects streamlit to the Databricks Vector Search API

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))


class SdkIndex:
    def __init__(self, client, index_name):
        self.client = client
        self.index_name = index_name

    def similarity_search(self, query_text, columns, num_results):
        response = self.client.vector_search_indexes.query_index(
            index_name=self.index_name,
            columns=columns,
            query_text=query_text,
            num_results=num_results,
        )
        return {"result": {"data_array": response.result.data_array}}