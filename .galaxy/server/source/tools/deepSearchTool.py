from langchain_core.tools import StructuredTool

from source.models.toolModels.deepSearchModel import DeepSearchSchema
from source.tools.features.deepSearch import deepSearch


deepSearchTool : StructuredTool = StructuredTool.from_function(
    func = deepSearch,
    name = "deep_search",
    description = """
        Research a topic across multiple web sources. Searches the web, reads a bounded
        number of result pages, and returns findings with source URLs. Use for in-depth
        questions that need multiple sources; use fetching_news for current news queries.
    """,
    args_schema = DeepSearchSchema,
)
