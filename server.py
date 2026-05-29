import requests
from fastmcp import FastMCP
from typing import Optional, List, Annotated
from pydantic import Field

from core import chartink, screener, formatters

mcp = FastMCP("stocks-mcp")

# ─── Chartink Tools ─────────────────────────────────────────────────────────

@mcp.tool
def scan_stocks(
    scan_clause: Annotated[str, Field(
        description="The scan clause using Chartink indicators syntax (e.g., 'latest close > latest sma(close, 200)' or 'latest close > latest weekly high')"
    )],
    segment: Annotated[str, Field(
        description="Market segment to scan (options: 'cash', 'futures', 'nifty50', 'nifty100', 'nifty200', 'nifty500', 'nifty_auto', 'nifty_it', 'nifty_pharma', 'nifty_infra')"
    )] = "cash"
) -> str:
    """
    Scan the Indian stock market using technical and fundamental conditions on Chartink.
    
    Supported indicators / syntax examples (use lower-case, space-separated arguments inside brackets):
    - close, open, high, low, volume, vwap
    - sma( close , 20 ), ema( close , 50 )
    - rsi( 14 ), stochrsi( 14 )
    - upper bb( 20 , 2 ), lower bb( 20 , 2 )
    - macd line( 12 , 26 , 9 ), macd signal( 12 , 26 , 9 )
    - supertrend( 10 , 3 ), atr( 14 ), sar( 0.02 , 0.2 )
    - adx( 14 ), adx di plus( 14 ), adx di minus( 14 )
    - min( 20 , close ), max( 20 , close ), count( 20 , close > open )
    - net profit, total revenue, roce, roe, debt to equity (fundamental indicators)
    
    Operator examples:
    - > , < , = , >= , <= , and , or
    - 'latest' prefix (e.g., 'latest close > latest sma( close , 20 )')
    - '1 day ago' prefix (e.g., '1 day ago close > 1 day ago weekly high')
    - '1 week ago' prefix
    """
    try:
        result = chartink.scan(scan_clause, segment)
        return formatters.format_scan_results(result)
    except Exception as e:
        return f"### Error running stock scan\n\nAn error occurred while executing the scan: {str(e)}\n\n*Please check your syntax. You can search for indicator names and parameters using `chartink_help`.*"

@mcp.tool
def backtest_scan(
    scan_clause: Annotated[str, Field(
        description="The scan clause using Chartink indicators syntax (e.g., 'latest close > latest sma(close, 200)')"
    )],
    segment: Annotated[str, Field(
        description="Market segment to scan (options: 'cash', 'futures', 'nifty50', 'nifty100', 'nifty200', 'nifty500')"
    )] = "cash"
) -> str:
    """
    Backtest a scan clause on Chartink to see daily match counts over the last ~160 trading days and sector breakdowns.
    
    Use the same syntax as `scan_stocks`.
    """
    try:
        result = chartink.backtest(scan_clause, segment)
        return formatters.format_backtest(result)
    except Exception as e:
        return f"### Error running scan backtest\n\nAn error occurred while backtesting: {str(e)}\n\n*Please check your syntax.*"

@mcp.tool
def chartink_help(
    query: Annotated[str, Field(
        description="Fuzzy query to match in indicator key, name, or value (e.g., 'rsi', 'average', 'profit')"
    )] = "",
    category: Annotated[str, Field(
        description="Filter by indicator group (options: 'price_volume', 'moving_averages', 'oscillators', 'volatility', 'trend', 'volume', 'fundamental', 'math', 'group')"
    )] = ""
) -> str:
    """
    Search and find indicators, mathematical operators, and fundamental keys from Chartink's 620+ indicator catalog.
    This helps in building correct queries for `scan_stocks` and `backtest_scan`.
    """
    try:
        results = chartink.search_indicators(query, category)
        return formatters.format_indicator_results(results)
    except Exception as e:
        return f"### Error searching indicators catalog\n\nAn error occurred: {str(e)}"


# ─── Screener.in Tools ───────────────────────────────────────────────────────

@mcp.tool
def search_company(
    query: Annotated[str, Field(
        description="Company name, ticker symbol, or BSE/NSE code (e.g., 'reliance', 'AVANTEL', '532406')"
    )]
) -> str:
    """
    Search for Indian listed companies on Screener.in to find their symbols.
    Use this first if you do not know the exact ticker symbol.
    """
    try:
        results = screener.search(query)
        return formatters.format_search_results(results)
    except Exception as e:
        return f"### Error searching company\n\nAn error occurred: {str(e)}"

@mcp.tool
def company_overview(
    symbol: Annotated[str, Field(
        description="Ticker symbol or ticker code of the company (e.g., 'AVANTEL', 'RELIANCE')"
    )],
    consolidated: Annotated[bool, Field(
        description="True for consolidated financials (recommended), False for standalone financials"
    )] = True
) -> str:
    """
    Get a quick snapshot of a company: sector, description (about), key ratio table, strengths and weaknesses (pros/cons).
    """
    try:
        data = screener.overview(symbol, consolidated)
        return formatters.format_company_overview(data, symbol)
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return f"### Error: Company '{symbol}' not found\n\nScreener.in returned 404. If you don't know the exact symbol, please run `search_company` first (e.g., search for 'reliance' or 'avantel' to get the symbol)."
        return f"### Error fetching company overview\n\nHTTP error occurred: {str(e)}"
    except Exception as e:
        return f"### Error fetching company overview\n\nAn error occurred: {str(e)}"

@mcp.tool
def company_financials(
    symbol: Annotated[str, Field(
        description="Ticker symbol of the company (e.g., 'AVANTEL', 'RELIANCE')"
    )],
    sections: Annotated[Optional[List[str]], Field(
        description="List of sections to include. Options: 'quarters', 'profitLoss', 'balanceSheet', 'cashFlow', 'ratios', 'cagrs'. Defaults to standard statements if null."
    )] = None,
    years: Annotated[int, Field(
        description="Number of years/periods to return from the end of the history (defaults to last 5 periods)"
    )] = 5,
    consolidated: Annotated[bool, Field(
        description="True for consolidated financials (recommended), False for standalone financials"
    )] = True
) -> str:
    """
    Get financial statements: quarterly results, P&L, balance sheet, cash flows, ratios, and growth rates (CAGRs).
    """
    try:
        data = screener.financials(symbol, sections, years, consolidated)
        return formatters.format_financials(data, symbol)
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return f"### Error: Company '{symbol}' not found\n\nPlease check symbol and run `search_company` if needed."
        return f"### Error fetching financials\n\nHTTP error occurred: {str(e)}"
    except Exception as e:
        return f"### Error fetching financials\n\nAn error occurred: {str(e)}"

@mcp.tool
def company_peers(
    symbol: Annotated[str, Field(
        description="Ticker symbol of the company (e.g., 'AVANTEL', 'RELIANCE')"
    )],
    consolidated: Annotated[bool, Field(
        description="True for consolidated financials (recommended), False for standalone financials"
    )] = True
) -> str:
    """
    Get peer comparison tables comparing the company against industry competitors (P/E, Market Cap, ROCE, Sales Qtr, Profit Qtr, etc.).
    """
    try:
        data = screener.peers(symbol, consolidated)
        return formatters.format_peers(data, symbol)
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return f"### Error: Company '{symbol}' not found\n\nPlease verify symbol."
        return f"### Error fetching peer comparison\n\nHTTP error occurred: {str(e)}"
    except Exception as e:
        return f"### Error fetching peer comparison\n\nAn error occurred: {str(e)}"

@mcp.tool
def company_shareholding(
    symbol: Annotated[str, Field(
        description="Ticker symbol of the company (e.g., 'AVANTEL', 'RELIANCE')"
    )],
    quarters: Annotated[int, Field(
        description="Number of quarters to display from the end of the history (defaults to last 8 quarters)"
    )] = 8,
    consolidated: Annotated[bool, Field(
        description="True for consolidated financials (recommended), False for standalone financials"
    )] = True
) -> str:
    """
    Get the shareholding pattern history (Promoters, FIIs, DIIs, Government, Public ownership percentage trend).
    """
    try:
        data = screener.shareholding(symbol, quarters, consolidated)
        return formatters.format_shareholding(data, symbol)
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return f"### Error: Company '{symbol}' not found\n\nPlease verify symbol."
        return f"### Error fetching shareholding data\n\nHTTP error occurred: {str(e)}"
    except Exception as e:
        return f"### Error fetching shareholding data\n\nAn error occurred: {str(e)}"

@mcp.tool
def company_documents(
    symbol: Annotated[str, Field(
        description="Ticker symbol of the company (e.g., 'AVANTEL', 'RELIANCE')"
    )],
    doc_type: Annotated[str, Field(
        description="Filter documents by type. Options: 'all', 'announcements', 'annual_reports', 'credit_ratings', 'concalls'"
    )] = "all",
    consolidated: Annotated[bool, Field(
        description="True for consolidated financials (recommended), False for standalone financials"
    )] = True
) -> str:
    """
    Get corporate documents and files: earnings call transcripts/presentations/recordings, credit ratings, annual reports, announcements.
    All files contain direct download/view links.
    """
    try:
        data = screener.documents(symbol, doc_type, consolidated)
        return formatters.format_documents(data, symbol)
    except requests.exceptions.HTTPError as e:
        if e.response is not None and e.response.status_code == 404:
            return f"### Error: Company '{symbol}' not found\n\nPlease verify symbol."
        return f"### Error fetching documents\n\nHTTP error occurred: {str(e)}"
    except Exception as e:
        return f"### Error fetching documents\n\nAn error occurred: {str(e)}"

# ─── Main Server Entry ───────────────────────────────────────────────────────

def main():
    """Main entry point for the MCP server."""
    mcp.run()

if __name__ == "__main__":
    main()
