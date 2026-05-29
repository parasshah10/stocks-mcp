from typing import List, Dict, Any
from core.session import screener_session

def search(query: str) -> List[Dict[str, Any]]:
    """
    Search for an Indian listed company by name, ticker, or code.
    Returns a list of dicts: [{"symbol": str, "name": str, "url": str}]
    """
    results = screener_session.search(query)
    formatted = []
    for r in results:
        url = r.get("url", "")
        # Extract symbol from URL: /company/AVANTEL/consolidated/ -> AVANTEL
        symbol = ""
        if "/company/" in url:
            parts = [p for p in url.split("/") if p]
            try:
                # Find index of 'company' and get the next part
                idx = parts.index("company")
                if idx + 1 < len(parts):
                    symbol = parts[idx + 1]
            except ValueError:
                pass
                
        formatted.append({
            "symbol": symbol.upper() if symbol else "",
            "name": r.get("name", ""),
            "url": f"https://www.screener.in{url}" if url.startswith("/") else url
        })
    return formatted
