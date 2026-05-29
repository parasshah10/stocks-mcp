import re
from bs4 import BeautifulSoup
from typing import Dict, List, Any, Optional

def parse_top_ratios(soup: BeautifulSoup) -> Dict[str, str]:
    """Parse the #top-ratios section → {name: value}"""
    top_ratios = {}
    top_ratios_ul = soup.find(id="top-ratios")
    if top_ratios_ul:
        for li in top_ratios_ul.find_all("li", class_="flex"):
            name_span = li.find("span", class_="name")
            value_span = li.find("span", class_="value")
            if name_span and value_span:
                name = name_span.get_text(strip=True)
                # Get clean text
                value_text = value_span.get_text(separator=" ", strip=True)
                value_text = re.sub(r'\s+', ' ', value_text)
                top_ratios[name] = value_text
    return top_ratios

def parse_about(soup: BeautifulSoup) -> str:
    """Extract company description/profile from the page."""
    about = soup.find("div", class_="about")
    if about:
        return about.get_text(strip=True)
        
    desc = soup.find(class_="company-description")
    if desc:
        return desc.get_text(strip=True)
        
    # Fallback to scanning paragraph texts
    paras = []
    for p in soup.find_all("p")[:3]:
        text = p.get_text(strip=True)
        # Filter out short menu or footer items
        if text and len(text) > 30:
            paras.append(text)
    return " ".join(paras)

def parse_analysis(soup: BeautifulSoup) -> Dict[str, List[str]]:
    """Parse pros and cons → {"pros": [...], "cons": [...]}"""
    analysis = {"pros": [], "cons": []}
    analysis_sec = soup.find(id="analysis")
    if analysis_sec:
        pros_sec = analysis_sec.find(class_="pros")
        if pros_sec:
            analysis["pros"] = [li.get_text(strip=True) for li in pros_sec.find_all("li")]
        cons_sec = analysis_sec.find(class_="cons")
        if cons_sec:
            analysis["cons"] = [li.get_text(strip=True) for li in cons_sec.find_all("li")]
    return analysis

def parse_sector(soup: BeautifulSoup) -> str:
    """Extract sector breadcrumb."""
    company_info = soup.find("div", class_="company-info")
    if company_info:
        return company_info.get_text(separator=" | ", strip=True)
        
    profile = soup.find(id="company-profile")
    if profile:
        return profile.get_text(separator=" | ", strip=True)
        
    return ""

def parse_data_table(soup: BeautifulSoup, section_id: str) -> Dict[str, Any]:
    """Generic parser for Screener's data tables → {"headers": [...], "data": {...}}"""
    section = soup.find(id=section_id)
    if not section:
        return {}
        
    table = section.find("table", class_="data-table")
    if not table:
        return {}

    # Extract headers from thead
    headers = []
    thead = table.find("thead")
    if thead:
        for th in thead.find_all("th"):
            headers.append(th.get_text(separator=" ", strip=True))

    # If headers are empty, try first row in table
    if not headers:
        first_row = table.find("tr")
        if first_row:
            for th in first_row.find_all(["th", "td"]):
                headers.append(th.get_text(separator=" ", strip=True))

    if not headers:
        return {}

    # Extract data rows
    data = {}
    tbody = table.find("tbody")
    rows = tbody.find_all("tr") if tbody else table.find_all("tr")

    for row in rows:
        tds = row.find_all("td")
        if not tds:
            continue

        # First cell is the label
        first_cell = tds[0]
        
        # Check for button (expandable rows)
        button = first_cell.find("button")
        if button:
            # Text inside button excluding child elements
            row_label = "".join([t for t in button.contents if isinstance(t, str)]).strip()
        else:
            row_label = first_cell.get_text(strip=True)

        if not row_label or row_label == "Raw PDF":
            continue

        # Skip header rows that are inside tbody
        if row.get("class") and "header" in row.get("class"):
            continue

        row_values = {}
        for idx, td in enumerate(tds[1:]):
            if idx + 1 < len(headers):
                header = headers[idx + 1]
            else:
                header = f"Col_{idx + 1}"
            
            text = td.get_text(strip=True)
            if text:
                if text.endswith("%"):
                    row_values[header] = text
                else:
                    clean_text = text.replace(",", "")
                    try:
                        # Parse as number if possible
                        if "." in clean_text:
                            row_values[header] = float(clean_text)
                        else:
                            row_values[header] = int(clean_text)
                    except ValueError:
                        row_values[header] = text

        if row_values:
            data[row_label] = row_values

    return {
        "headers": headers[1:],
        "data": data
    }

def parse_cagrs(soup: BeautifulSoup) -> Dict[str, Dict[str, str]]:
    """Parse CAGR tables from the P&L section → {"Compounded Sales Growth": {"10 Years": "x%", ...}}"""
    cagrs = {}
    pnl_sec = soup.find(id="profit-loss")
    if pnl_sec:
        for table in pnl_sec.find_all("table", class_="ranges-table"):
            th = table.find("th")
            if not th:
                continue
            title = th.get_text(strip=True)
            
            table_data = {}
            for row in table.find_all("tr"):
                tds = row.find_all("td")
                if len(tds) >= 2:
                    period = tds[0].get_text(strip=True).replace(":", "")
                    val = tds[1].get_text(strip=True)
                    if period and val:
                        table_data[period] = val
            if table_data:
                cagrs[title] = table_data
    return cagrs

def parse_documents(soup: BeautifulSoup) -> Dict[str, List[Dict[str, str]]]:
    """Parse all document types → {"announcements": [...], "concalls": [...], ...}"""
    documents = {
        "announcements": [],
        "annual_reports": [],
        "credit_ratings": [],
        "concalls": []
    }
    docs_sec = soup.find(id="documents")
    if docs_sec:
        # Announcements (in .documents but not annual-reports, credit-ratings, or concalls)
        ann_divs = docs_sec.select(".documents:not(.annual-reports):not(.credit-ratings):not(.concalls)")
        for div in ann_divs:
            for a in div.select("ul.list-links li a"):
                link = a.get("href", "")
                title = ""
                description = ""
                for child in a.contents:
                    if isinstance(child, str):
                        title += child
                    elif child.name == "div":
                        description = child.get_text(strip=True)
                title = title.strip()
                if title:
                    documents["announcements"].append({
                        "title": title,
                        "description": description,
                        "link": link
                    })

        # Annual Reports
        for a in docs_sec.select(".annual-reports ul.list-links li a"):
            link = a.get("href", "")
            year = ""
            source = ""
            for child in a.contents:
                if isinstance(child, str):
                    year += child
                elif child.name == "div":
                    source = child.get_text(strip=True)
            documents["annual_reports"].append({
                "year": year.strip(),
                "source": source,
                "link": link
            })

        # Credit Ratings
        for a in docs_sec.select(".credit-ratings ul.list-links li a"):
            link = a.get("href", "")
            title = ""
            date_source = ""
            for child in a.contents:
                if isinstance(child, str):
                    title += child
                elif child.name == "div":
                    date_source = child.get_text(strip=True)
            
            # Parse "30 Oct 2025 from crisil" format
            match = re.search(r"(.+?)\s+from\s+(.+)", date_source, re.IGNORECASE)
            if match:
                date = match.group(1).strip()
                src = match.group(2).strip()
            else:
                date = date_source.strip()
                src = ""
            
            documents["credit_ratings"].append({
                "title": title.strip(),
                "date": date,
                "source": src,
                "link": link
            })

        # Concalls
        for li in docs_sec.select(".concalls ul.list-links li"):
            month_div = li.find("div")
            month = month_div.get_text(strip=True) if month_div else ""
            
            entry = {"month": month, "transcript": "", "ppt": "", "recording": ""}
            for a in li.find_all("a"):
                href = a.get("href", "")
                text = a.get_text(strip=True).lower()
                if "transcript" in text:
                    entry["transcript"] = href
                elif text == "ppt":
                    entry["ppt"] = href
                elif text == "rec":
                    entry["recording"] = href
            
            if entry["month"]:
                documents["concalls"].append(entry)
                
    return documents

def parse_peers_table(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """Parse the peers API HTML response table into a list of dicts."""
    table = soup.find("table")
    if not table:
        return []
        
    headers = []
    thead = table.find("thead")
    if thead:
        headers = [th.get_text(separator=" ", strip=True) for th in thead.find_all("th")]
    if not headers:
        # fallback to first tr
        first_row = table.find("tr")
        if first_row:
            headers = [th.get_text(separator=" ", strip=True) for th in first_row.find_all(["th", "td"])]
            
    if not headers:
        return []
        
    clean_headers = [h.strip() for h in headers]
    
    rows_data = []
    tbody = table.find("tbody")
    rows = tbody.find_all("tr") if tbody else table.find_all("tr")[1:]
    
    for row in rows:
        tds = row.find_all("td")
        if not tds:
            continue
            
        row_dict = {}
        for idx, td in enumerate(tds):
            if idx < len(clean_headers):
                header = clean_headers[idx]
                if not header:
                    continue
                # Clean up text
                val_text = td.get_text(strip=True)
                # Check if it has a link (like company symbol)
                a_tag = td.find("a")
                if a_tag and a_tag.get("href"):
                    # Extract symbol from href: e.g. /company/AVANTEL/consolidated/
                    href = a_tag.get("href")
                    parts = [p for p in href.split("/") if p]
                    if len(parts) >= 2 and parts[0] == "company":
                        row_dict["Symbol"] = parts[1]
                
                # Try to parse numeric value
                clean_val = val_text.replace(",", "")
                if clean_val.endswith("%"):
                    clean_val = clean_val[:-1]
                try:
                    if "." in clean_val:
                        row_dict[header] = float(clean_val)
                    else:
                        row_dict[header] = int(clean_val)
                except ValueError:
                    row_dict[header] = val_text
                    
        if row_dict:
            rows_data.append(row_dict)
            
    return rows_data
