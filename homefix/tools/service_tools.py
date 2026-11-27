"""Read-only discovery tool; returns catalog evidence, never books a visit."""
from homefix.tools.rag import lexical_rank, semantic_rank, render_service

def search_service_catalog(query: str, *, live=False, k=3) -> str:
    """Find matching home services by symptom, category, preference or budget."""
    matches = (semantic_rank if live else lexical_rank)(query, k=k)
    if not matches:
        return "No matching service found in the demo catalog. Try another symptom or budget."
    return "\n".join(render_service(item) for item, _ in matches)

def get_service_tools():
    from langchain_core.tools import tool
    @tool
    def search_service_catalog(query: str) -> str:
        """Find home repair and maintenance services by symptom, service type or price constraint. Read-only catalog."""
        return globals()['search_service_catalog'](query, live=True)
    return [search_service_catalog]
