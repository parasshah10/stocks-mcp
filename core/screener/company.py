from bs4 import BeautifulSoup
from typing import Dict, List, Any, Optional
from core.session import screener_session
from core.screener import parsers

def _trim_to_years(data: Dict[str, Any], years: int) -> Dict[str, Any]:
    """Trim the headers and data of a parsed table dict to the last N columns/years."""
    if not data or "headers" not in data or "data" not in data:
        return data
        
    headers = data["headers"]
    if len(headers) <= years:
        return data
        
    trimmed_headers = headers[-years:]
    trimmed_data = {}
    
    for row_label, row_values in data["data"].items():
        new_row_values = {}
        for h in trimmed_headers:
            if h in row_values:
                new_row_values[h] = row_values[h]
        trimmed_data[row_label] = new_row_values
        
    return {
        "headers": trimmed_headers,
        "data": trimmed_data
    }

def overview(symbol: str, consolidated: bool = True) -> Dict[str, Any]:
    """Quick snapshot: about, top ratios, pros/cons, sector."""
    soup = screener_session.get_company_page(symbol, consolidated)
    return {
        "top_ratios": parsers.parse_top_ratios(soup),
        "about": parsers.parse_about(soup),
        "analysis": parsers.parse_analysis(soup),
        "sector": parsers.parse_sector(soup),
    }

def financials(
    symbol: str, 
    sections: Optional[List[str]] = None, 
    years: int = 5, 
    consolidated: bool = True
) -> Dict[str, Any]:
    """
    Financial statements.
    Sections can include: 'quarters', 'profitLoss', 'balanceSheet', 'cashFlow', 'ratios', 'cagrs'.
    """
    soup = screener_session.get_company_page(symbol, consolidated)
    
    section_map = {
        "quarters": ("quarters", parsers.parse_data_table),
        "profitLoss": ("profit-loss", parsers.parse_data_table),
        "balanceSheet": ("balance-sheet", parsers.parse_data_table),
        "cashFlow": ("cash-flow", parsers.parse_data_table),
        "ratios": ("ratios", parsers.parse_data_table),
        "cagrs": ("profit-loss", parsers.parse_cagrs),  # CAGRs live in P&L section
    }
    
    if sections is None:
        sections = ["profitLoss", "balanceSheet", "cashFlow", "ratios"]
        
    result = {}
    for section in sections:
        if section in section_map:
            html_id, parser_fn = section_map[section]
            if section == "cagrs":
                data = parser_fn(soup)
            else:
                data = parser_fn(soup, html_id)
                if years > 0:
                    data = _trim_to_years(data, years)
            result[section] = data
            
    return result

def peers(symbol: str, consolidated: bool = True) -> List[Dict[str, Any]]:
    """Peer comparison table via AJAX API."""
    warehouse_id = screener_session.get_warehouse_id(symbol, consolidated)
    if not warehouse_id:
        return []
        
    url = f"{screener_session.BASE_URL}/api/company/{warehouse_id}/peers/"
    r = screener_session._session.get(
        url,
        headers={"X-Requested-With": "XMLHttpRequest"},
        timeout=20
    )
    r.raise_for_status()
    
    soup = BeautifulSoup(r.text, "lxml")
    return parsers.parse_peers_table(soup)

def shareholding(symbol: str, quarters: int = 8, consolidated: bool = True) -> Dict[str, Any]:
    """Shareholding pattern over time."""
    soup = screener_session.get_company_page(symbol, consolidated)
    data = parsers.parse_data_table(soup, "shareholding")
    if quarters > 0:
        data = _trim_to_years(data, quarters)
    return data

def documents(symbol: str, doc_type: str = "all", consolidated: bool = True) -> Dict[str, Any]:
    """Corporate documents: concalls, annual reports, credit ratings, announcements."""
    soup = screener_session.get_company_page(symbol, consolidated)
    all_docs = parsers.parse_documents(soup)
    if doc_type != "all":
        return {doc_type: all_docs.get(doc_type, [])}
    return all_docs
