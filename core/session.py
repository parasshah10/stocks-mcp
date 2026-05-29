import re
import requests
from datetime import datetime
from bs4 import BeautifulSoup
from dataclasses import dataclass
from typing import Dict, Any, List, Optional

@dataclass
class CachedPage:
    soup: Optional[BeautifulSoup] = None
    warehouse_id: Optional[int] = None
    fetched_at: Optional[datetime] = None

class ChartinkSession:
    """Manages Chartink HTTP session with automatic CSRF token handling."""
    
    BASE_URL = "https://chartink.com"
    SCAN_URL = f"{BASE_URL}/screener/process"
    BACKTEST_URL = f"{BASE_URL}/backtest/process"
    
    def __init__(self):
        self._session: Optional[requests.Session] = None
        self._csrf_token: Optional[str] = None
    
    def _ensure_session(self):
        """Lazy init: GET any page → extract CSRF from <meta> tag → store cookies."""
        if self._session and self._csrf_token:
            return
        
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "X-Requested-With": "XMLHttpRequest",
        })
        
        # Get CSRF from a generic public screener page
        r = self._session.get(f"{self.BASE_URL}/screener/profit-jump-by-200", timeout=15)
        r.raise_for_status()
        
        match = re.search(r'name="csrf-token"\s+content="([^"]+)"', r.text)
        if not match:
            # Try alternate pattern if the spaces vary
            match = re.search(r'content="([^"]+)"\s+name="csrf-token"', r.text)
            
        if not match:
            raise RuntimeError("Failed to extract CSRF token from Chartink page")
            
        self._csrf_token = match.group(1)
        self._session.headers["X-CSRF-TOKEN"] = self._csrf_token
    
    def post(self, url: str, data: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """POST with auto-retry on 419 (CSRF expired)."""
        self._ensure_session()
        assert self._session is not None
        
        r = self._session.post(url, data=data, timeout=20, **kwargs)
        if r.status_code == 419:
            # Token expired or session invalid — refresh and retry once
            self._csrf_token = None
            self._session = None
            self._ensure_session()
            assert self._session is not None
            r = self._session.post(url, data=data, timeout=20, **kwargs)
            
        r.raise_for_status()
        return r.json()

class ScreenerSession:
    """Manages Screener.in HTTP session with page caching."""
    
    BASE_URL = "https://www.screener.in"
    SEARCH_URL = f"{BASE_URL}/api/company/search/"
    
    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        })
        self._page_cache: Dict[str, CachedPage] = {}  # symbol_key -> CachedPage
        
    def get_company_page(self, symbol: str, consolidated: bool = True) -> BeautifulSoup:
        """Fetch and cache a company page. Returns parsed BeautifulSoup."""
        clean_symbol = symbol.upper().strip()
        cache_key = f"{clean_symbol}:{'c' if consolidated else 's'}"
        
        if cache_key in self._page_cache:
            cached = self._page_cache[cache_key]
            # 1hr cache (3600 seconds)
            if cached.fetched_at and (datetime.now() - cached.fetched_at).total_seconds() < 3600:
                assert cached.soup is not None
                return cached.soup
        
        path = f"/company/{clean_symbol}/consolidated/" if consolidated else f"/company/{clean_symbol}/"
        r = self._session.get(f"{self.BASE_URL}{path}", timeout=20)
        r.raise_for_status()
        
        soup = BeautifulSoup(r.text, "lxml")
        
        # Extract warehouse_id for peers API
        warehouse_id = None
        wh_match = re.search(r'data-warehouse-id="(\d+)"', r.text)
        if wh_match:
            warehouse_id = int(wh_match.group(1))
            
        self._page_cache[cache_key] = CachedPage(
            soup=soup,
            warehouse_id=warehouse_id,
            fetched_at=datetime.now()
        )
        return soup
        
    def get_warehouse_id(self, symbol: str, consolidated: bool = True) -> Optional[int]:
        """Get warehouse_id (needed for peers API). Fetches page if not cached."""
        clean_symbol = symbol.upper().strip()
        cache_key = f"{clean_symbol}:{'c' if consolidated else 's'}"
        if cache_key not in self._page_cache:
            try:
                self.get_company_page(clean_symbol, consolidated)
            except Exception:
                return None
        return self._page_cache[cache_key].warehouse_id
        
    def search(self, query: str) -> List[Dict[str, Any]]:
        """Search companies via Screener's internal API."""
        r = self._session.get(self.SEARCH_URL, params={"q": query}, timeout=15)
        r.raise_for_status()
        return r.json()

chartink_session = ChartinkSession()
screener_session = ScreenerSession()

