from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from core.session import chartink_session

@dataclass
class ScanResult:
    stocks: List[Dict[str, Any]]
    count: int
    data_time: str

@dataclass
class BacktestResult:
    daily_counts: List[Dict[str, Any]]
    sector_breakdown: List[Dict[str, Any]]
    total_bars: int
    summary: Dict[str, Any]

def _build_scan_clause(clause: str, segment: str = "cash") -> str:
    """Wrap user's natural clause into Chartink's expected format."""
    # Ensure clause is enclosed correctly
    clause = clause.strip()
    if not clause.startswith("("):
        clause = f"( {clause} )"
    # Wrap in segment
    return f"( {{{segment}}} {clause} )"

def scan(scan_clause: str, segment: str = "cash") -> ScanResult:
    """
    Scan the Indian stock market using technical and fundamental conditions.
    
    Parameters:
      - scan_clause: e.g. "latest close > latest sma( close, 200 )"
      - segment: e.g. "cash", "futures", "nifty50"
    """
    full_clause = _build_scan_clause(scan_clause, segment)
    
    response = chartink_session.post(
        chartink_session.SCAN_URL,
        data={"scan_clause": full_clause}
    )
    
    stocks_data = response.get("data", [])
    count = len(stocks_data)
    
    # Extract timestamp/time if available
    data_time = response.get("time", "")
    if not data_time and "meta" in response:
         # Try to get time from meta if present
         data_time = response["meta"].get("time", "")
         
    # Return formatted stock objects
    stocks = []
    for s in stocks_data:
        stocks.append({
            "symbol": s.get("nsecode") or s.get("bsecode") or s.get("stock_name", ""),
            "name": s.get("name") or s.get("stock_name") or "",
            "bse_code": s.get("bsecode") or "",
            "nse_code": s.get("nsecode") or "",
            "close": s.get("close", 0.0),
            "pchange": s.get("per_chg", 0.0),
            "volume": s.get("volume", 0),
        })
        
    return ScanResult(stocks=stocks, count=count, data_time=data_time)

def backtest(scan_clause: str, segment: str = "cash") -> BacktestResult:
    """
    Backtest a scan to see daily match counts over ~160 trading days.
    
    Parameters:
      - scan_clause: e.g. "latest close > latest sma( close, 200 )"
      - segment: e.g. "cash", "futures"
    """
    full_clause = _build_scan_clause(scan_clause, segment)
    
    response = chartink_session.post(
        chartink_session.BACKTEST_URL,
        data={
            "max_rows": 160,
            "scan_clause": full_clause
        }
    )
    
    # The backtest response contains:
    # - metaData (usually has count of items, scan clause details, etc.)
    # - aggregatedStockList: list of daily counts: [{'date': 'YYYY-MM-DD', 'count': int}, ...]
    # - groups: list of group breakdowns
    # - groupData: list of sector stats, etc.
    # - time/baseTime: execution details
    
    daily_raw = response.get("aggregatedStockList", [])
    daily_counts = [{"date": d.get("date"), "count": d.get("count", 0)} for d in daily_raw]
    
    # Process sector breakdown from groupData / groups if available
    sector_breakdown = []
    groups = response.get("groups", [])
    group_data = response.get("groupData", [])
    
    # We can match groups and group_data to find sector breakdown
    # Typically, groups is a list of group names, and groupData has corresponding lists
    # Let's extract any sector information we can find
    if len(groups) > 0 and len(group_data) > 0:
        for idx, g in enumerate(groups):
            if idx < len(group_data):
                gdata = group_data[idx]
                if isinstance(gdata, dict) and "name" in gdata:
                    sector_breakdown.append({
                        "sector": gdata.get("name"),
                        "count": len(gdata.get("stocks", []))
                    })
                    
    total_bars = len(daily_counts)
    
    # Compute summary stats
    summary = {}
    if daily_counts:
        counts = [d["count"] for d in daily_counts if d["count"] is not None]
        if counts:
            summary["avg"] = sum(counts) / len(counts)
            summary["peak"] = max(counts)
            summary["peak_date"] = next((d["date"] for d in daily_counts if d["count"] == summary["peak"]), "")
            summary["trough"] = min(counts)
            summary["trough_date"] = next((d["date"] for d in daily_counts if d["count"] == summary["trough"]), "")
            
    return BacktestResult(
        daily_counts=daily_counts,
        sector_breakdown=sector_breakdown,
        total_bars=total_bars,
        summary=summary
    )
