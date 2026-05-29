from typing import Dict, List, Any, Optional
from core.chartink.scanner import ScanResult, BacktestResult

def format_indian_number(val: Any) -> str:
    """Format numeric values to Indian numbering system (e.g., 1,23,456.78)."""
    if isinstance(val, (int, float)):
        if val == 0:
            return "0"
        is_negative = val < 0
        val = abs(val)
        
        if isinstance(val, float):
            if val.is_integer():
                int_part = str(int(val))
                dec_part = ""
            else:
                s = f"{val:.2f}"
                parts = s.split(".")
                int_part = parts[0]
                dec_part = f".{parts[1]}"
        else:
            int_part = str(val)
            dec_part = ""
            
        if len(int_part) <= 3:
            res = int_part
        else:
            last_three = int_part[-3:]
            remaining = int_part[:-3]
            groups = []
            while remaining:
                groups.append(remaining[-2:])
                remaining = remaining[:-2]
            groups.reverse()
            res = ",".join(groups) + "," + last_three
            
        if is_negative:
            res = "-" + res
        return res + dec_part
    return str(val)

def _dict_to_md_table(headers: List[str], data_dict: Dict[str, Dict[str, Any]]) -> str:
    """Convert a parsed data table dictionary to markdown."""
    if not headers or not data_dict:
        return "*No data available.*"
        
    lines = []
    # Header row
    lines.append("| Metric | " + " | ".join(headers) + " |")
    lines.append("| :--- | " + " | ".join([":---" for _ in headers]) + " |")
    
    # Data rows
    for row_label, col_values in data_dict.items():
        row_cells = [row_label]
        for h in headers:
            val = col_values.get(h, "")
            if val == "":
                row_cells.append("-")
            else:
                row_cells.append(format_indian_number(val))
        lines.append("| " + " | ".join(row_cells) + " |")
        
    return "\n".join(lines)

def format_scan_results(result: ScanResult) -> str:
    """Format scan results as markdown table."""
    md = [f"## Scan Results — {result.count} stocks found"]
    if result.data_time:
        md.append(f"*Data refreshed at: {result.data_time}*")
    md.append("")
    
    if not result.stocks:
        md.append("No stocks matched the scan criteria.")
        return "\n".join(md)
        
    md.append("| # | NSE Code | BSE Code | Company Name | Close (₹) | % Change | Volume |")
    md.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
    
    for idx, s in enumerate(result.stocks, 1):
        close_fmt = format_indian_number(s['close'])
        pchange_fmt = f"{s['pchange']:+.2f}%" if s['pchange'] != 0 else "0.00%"
        vol_fmt = format_indian_number(s['volume'])
        nse = s['nse_code'] or "-"
        bse = s['bse_code'] or "-"
        md.append(f"| {idx} | **{nse}** | {bse} | {s['name']} | {close_fmt} | {pchange_fmt} | {vol_fmt} |")
        
    return "\n".join(md)

def format_backtest(result: BacktestResult) -> str:
    """Format backtest result with stats summary and truncated tables."""
    md = ["## Backtest Results"]
    
    sum_stats = result.summary
    if sum_stats:
        avg_fmt = f"{sum_stats.get('avg', 0):.2f}"
        peak_fmt = format_indian_number(sum_stats.get('peak', 0))
        trough_fmt = format_indian_number(sum_stats.get('trough', 0))
        md.append(f"- **Average Daily Matches:** {avg_fmt} stocks")
        md.append(f"- **Peak Matches:** {peak_fmt} stocks on {sum_stats.get('peak_date')}")
        md.append(f"- **Trough Matches:** {trough_fmt} stocks on {sum_stats.get('trough_date')}")
        md.append(f"- **Total Trading Days Evaluated:** {result.total_bars}")
    else:
        md.append("No backtest stats available.")
        
    md.append("")
    
    # 1. Sector Breakdown
    if result.sector_breakdown:
        md.append("### Sector Breakdown")
        md.append("| Sector | Match Count |")
        md.append("| :--- | :--- |")
        # Sort sectors by count descending
        sorted_sectors = sorted(result.sector_breakdown, key=lambda x: x.get("count", 0), reverse=True)
        for s in sorted_sectors[:15]:  # Top 15 sectors
            md.append(f"| {s['sector']} | {format_indian_number(s['count'])} |")
        if len(sorted_sectors) > 15:
            md.append(f"| *... and {len(sorted_sectors) - 15} more sectors* | |")
        md.append("")
        
    # 2. Daily Counts (truncated to last 15 days)
    if result.daily_counts:
        md.append("### Daily Match History (Last 15 Trading Days)")
        md.append("| Date | Match Count |")
        md.append("| :--- | :--- |")
        # Daily counts are usually in reverse chronological order
        for d in result.daily_counts[:15]:
            md.append(f"| {d['date']} | {format_indian_number(d['count'])} |")
        if len(result.daily_counts) > 15:
            md.append(f"| *... showing last 15 days out of {len(result.daily_counts)} days* | |")
            
    return "\n".join(md)

def format_company_overview(data: Dict[str, Any], symbol: str) -> str:
    """Format overview: key ratios, description, strengths & weaknesses."""
    md = [f"## {symbol.upper()} — Company Overview"]
    
    if data.get("sector"):
        md.append(f"**Sector/Industry:** {data['sector']}")
        md.append("")
        
    if data.get("about"):
        md.append("### About")
        md.append(data["about"])
        md.append("")
        
    if data.get("top_ratios"):
        md.append("### Key Ratios")
        # Top ratios are rendered as a neat key-value grid using markdown tables
        ratios = list(data["top_ratios"].items())
        # Let's render them in 2 columns to save vertical space
        md.append("| Ratio | Value | Ratio | Value |")
        md.append("| :--- | :--- | :--- | :--- |")
        for i in range(0, len(ratios), 2):
            r1_name, r1_val = ratios[i]
            r2_name, r2_val = ratios[i+1] if i+1 < len(ratios) else ("", "")
            md.append(f"| {r1_name} | **{r1_val}** | {r2_name} | **{r2_val}** |")
        md.append("")
        
    analysis = data.get("analysis", {})
    if analysis.get("pros") or analysis.get("cons"):
        md.append("### Strengths & Weaknesses (Pros / Cons)")
        
        if analysis.get("pros"):
            md.append("#### Strengths (Pros)")
            for pro in analysis["pros"]:
                md.append(f"- {pro}")
            md.append("")
            
        if analysis.get("cons"):
            md.append("#### Weaknesses (Cons)")
            for con in analysis["cons"]:
                md.append(f"- {con}")
            md.append("")
            
    return "\n".join(md)

def format_financials(data: Dict[str, Any], symbol: str) -> str:
    """Format financial statements (P&L, Balance Sheet, Cash Flow, CAGRs) as markdown."""
    md = [f"## {symbol.upper()} — Financial Statements"]
    
    section_titles = {
        "quarters": "Quarterly Results (in ₹ Crores)",
        "profitLoss": "Profit & Loss Account (in ₹ Crores)",
        "balanceSheet": "Balance Sheet (in ₹ Crores)",
        "cashFlow": "Cash Flow Statement (in ₹ Crores)",
        "ratios": "Key Ratios"
    }
    
    for section_key, section_data in data.items():
        if section_key == "cagrs":
            # CAGRs formatted separately
            if section_data:
                md.append("### Compounded Growth Rates")
                for cagr_title, cagr_values in section_data.items():
                    md.append(f"#### {cagr_title}")
                    md.append("| Period | Growth Rate |")
                    md.append("| :--- | :--- |")
                    for period, val in cagr_values.items():
                        md.append(f"| {period} | **{val}** |")
                    md.append("")
            continue
            
        title = section_titles.get(section_key, f"{section_key.capitalize()} Statement")
        md.append(f"### {title}")
        
        if section_data and "headers" in section_data and "data" in section_data:
            md.append(_dict_to_md_table(section_data["headers"], section_data["data"]))
        else:
            md.append("*No data found for this section.*")
        md.append("")
        
    return "\n".join(md)

def format_peers(peers_list: List[Dict[str, Any]], symbol: str) -> str:
    """Format peer comparison table with median stats if possible."""
    md = [f"## {symbol.upper()} — Peer Comparison"]
    
    if not peers_list:
        md.append("No peer comparison data available.")
        return "\n".join(md)
        
    # Get columns dynamically from the first item
    # Put Symbol and Name first if available
    all_keys = list(peers_list[0].keys())
    
    # We want columns in a standard order
    preferred = ["S.No.", "Symbol", "Name", "CMP Rs.", "P/E", "Mar Cap Rs.Cr.", "Div Yld %", "NP Qtr Rs.Cr.", "Qtr Profit Var %", "Sales Qtr Rs.Cr.", "Qtr Sales Var %", "ROCE %"]
    columns = [col for col in preferred if col in all_keys]
    # Add any remaining keys
    for k in all_keys:
        if k not in columns and k != "Symbol":
            columns.append(k)
            
    # If symbol is parsed but not in columns, insert after Name
    if "Symbol" in all_keys and "Symbol" not in columns:
        columns.insert(2, "Symbol")
        
    md.append("| " + " | ".join(columns) + " |")
    md.append("| " + " | ".join([":---" for _ in columns]) + " |")
    
    for row in peers_list:
        cells = []
        is_target_company = False
        
        # Check if this row is the queried company
        row_symbol = row.get("Symbol", "").upper()
        if row_symbol == symbol.upper():
            is_target_company = True
            
        for col in columns:
            val = row.get(col, "")
            fmt_val = format_indian_number(val)
            
            # Highlight target company or apply bold to important stats
            if is_target_company:
                if col in ["Name", "Symbol"]:
                    cells.append(f"**{fmt_val} 📌**")
                else:
                    cells.append(f"**{fmt_val}**")
            else:
                if col == "Name" and row.get("Symbol"):
                    # Add clickable link format if it has a symbol
                    cells.append(f"{fmt_val}")
                else:
                    cells.append(fmt_val)
                    
        md.append("| " + " | ".join(cells) + " |")
        
    return "\n".join(md)

def format_shareholding(data: Dict[str, Any], symbol: str) -> str:
    """Format shareholding pattern table."""
    md = [f"## {symbol.upper()} — Shareholding Pattern"]
    
    if data and "headers" in data and "data" in data:
        md.append(_dict_to_md_table(data["headers"], data["data"]))
        md.append("")
        
        # Trend summary helper
        md.append("### Ownership Trends & Summary")
        rows = data["data"]
        headers = data["headers"]
        
        if len(headers) >= 2:
            first_col = headers[0]
            last_col = headers[-1]
            
            trends = []
            for owner in ["Promoters", "FIIs", "DIIs", "Government", "Public"]:
                # Match row labels (sometimes slightly different names)
                matched_label = next((k for k in rows.keys() if owner.lower() in k.lower()), None)
                if matched_label:
                    first_val = rows[matched_label].get(first_col)
                    last_val = rows[matched_label].get(last_col)
                    
                    if isinstance(first_val, (int, float)) and isinstance(last_val, (int, float)):
                        diff = last_val - first_val
                        change_str = f"{diff:+.2f}%" if diff != 0 else "Unchanged"
                        trends.append(f"- **{owner}:** changed from **{first_val}%** ({first_col}) to **{last_val}%** ({last_col}) [Change: **{change_str}**]")
                        
            if trends:
                md.extend(trends)
            else:
                md.append("No clear trend metrics computed.")
        else:
            md.append("Not enough periods to compute trends.")
    else:
        md.append("No shareholding pattern details found.")
        
    return "\n".join(md)

def format_documents(docs: Dict[str, List[Dict[str, str]]], symbol: str) -> str:
    """Format corporate documents as neat links lists."""
    md = [f"## {symbol.upper()} — Corporate Documents"]
    
    has_docs = False
    
    # 1. Earnings Calls (Concalls)
    concalls = docs.get("concalls", [])
    if concalls:
        has_docs = True
        md.append("### Earnings Conference Call Transcripts & Audio")
        md.append("| Month | Transcript | Presentation | Audio/Rec |")
        md.append("| :--- | :--- | :--- | :--- |")
        for c in concalls:
            t_link = f"[Transcript]({c['transcript']})" if c.get("transcript") else "-"
            p_link = f"[PPT]({c['ppt']})" if c.get("ppt") else "-"
            r_link = f"[Recording]({c['recording']})" if c.get("recording") else "-"
            md.append(f"| {c['month']} | {t_link} | {p_link} | {r_link} |")
        md.append("")
        
    # 2. Credit Ratings
    ratings = docs.get("credit_ratings", [])
    if ratings:
        has_docs = True
        md.append("### Credit Rating Reports")
        md.append("| Date | Agency | Rating Report Link |")
        md.append("| :--- | :--- | :--- |")
        for r in ratings:
            link = f"[{r['title']}]({r['link']})" if r.get("link") else r["title"]
            md.append(f"| {r['date']} | {r['source'].upper()} | {link} |")
        md.append("")
        
    # 3. Annual Reports
    reports = docs.get("annual_reports", [])
    if reports:
        has_docs = True
        md.append("### Annual Reports")
        md.append("| Year | Source | Document Link |")
        md.append("| :--- | :--- | :--- |")
        for r in reports:
            link = f"[Annual Report ({r['year']})]({r['link']})" if r.get("link") else r["year"]
            md.append(f"| {r['year']} | {r['source'].upper()} | {link} |")
        md.append("")
        
    # 4. Announcements
    ann = docs.get("announcements", [])
    if ann:
        has_docs = True
        md.append("### Corporate Announcements")
        md.append("| Title / Event | Description | Link |")
        md.append("| :--- | :--- | :--- |")
        for a in ann[:10]:  # Show top 10 announcements
            link = f"[View Announcement]({a['link']})" if a.get("link") else "-"
            md.append(f"| **{a['title']}** | {a['description']} | {link} |")
        if len(ann) > 10:
            md.append(f"| *... and {len(ann) - 10} more announcements* | | |")
            
    if not has_docs:
        md.append("No documents (concalls, reports, ratings, announcements) found.")
        
    return "\n".join(md)

def format_search_results(results: List[Dict[str, Any]]) -> str:
    """Format search results list."""
    md = ["## Search Results"]
    
    if not results:
        md.append("No companies found matching the query.")
        return "\n".join(md)
        
    md.append("| NSE/BSE Symbol | Company Name | Screener Link |")
    md.append("| :--- | :--- | :--- |")
    for r in results:
        sym = r.get("symbol") or "N/A"
        link = f"[View on Screener]({r['url']})" if r.get("url") else "-"
        md.append(f"| **{sym}** | {r['name']} | {link} |")
        
    return "\n".join(md)

def format_indicator_results(indicators: List[Dict[str, Any]]) -> str:
    """Format indicator search catalog results."""
    md = ["## Chartink Indicators Catalog"]
    
    if not indicators:
        md.append("No indicators matched the query.")
        return "\n".join(md)
        
    md.append(f"Found {len(indicators)} indicators.")
    md.append("")
    md.append("| Indicator Key | Full Name | Category | Syntax / Params |")
    md.append("| :--- | :--- | :--- | :--- |")
    for ind in indicators[:30]:  # Show top 30 indicators to save token budget
        params = ", ".join(ind.get("parameters", []))
        syntax = f"{ind['value']}( {params} )" if params else ind['value']
        md.append(f"| `{ind['key']}` | {ind['name']} | *{ind['category']}* | `{syntax}` |")
        
    if len(indicators) > 30:
        md.append(f"| *... and {len(indicators) - 30} more indicators* | | | |")
        
    return "\n".join(md)
