"""LangChain declaration for local document search."""

from langchain_core.tools import StructuredTool

from source.models.toolModels.documentSearchModels import SearchLocalDocumentsModel
from source.tools.features.documentSearch import searchLocalDocuments

searchLocalDocumentsTool : StructuredTool = StructuredTool.from_function(
    func = searchLocalDocuments,
    args_schema = SearchLocalDocumentsModel,
    name = "search_local_documents",
    description = ("Search text within a user-selected local folder and its subfolders. "
     "Supports TXT, Markdown, CSV, JSON, YAML, and LOG files, skips hidden files, "
     "and returns bounded snippets with relative paths and line numbers. "
     "Use read_file when the user names one file; ask for or infer a folder only when grounded in the user's request."
     ),
)
