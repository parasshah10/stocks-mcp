import os
import json
from typing import List, Dict, Any

# Global indicators cache
_INDICATORS: Dict[str, Dict[str, Any]] = {}

def _classify_indicator(key: str, name: str) -> str:
    """Classify an indicator into a category based on its key and name."""
    k = key.lower()
    n = name.lower()
    
    # 1. Fundamental
    if any(x in k for x in ["profit", "revenue", "roce", "roe", "debt", "eps", "pe_ratio", "pb_ratio", "dividend", "sales"]):
        return "fundamental"
    
    # 2. Moving Averages
    if any(x in k for x in ["sma", "ema", "wma", "tma", "rma", "tema", "hma", "vwma"]):
        return "moving_averages"
        
    # 3. Oscillators
    if any(x in k for x in ["rsi", "stoch", "cci", "mfi", "williams", "smi", "macd", "awesome", "momentum", "adx"]):
        return "oscillators"
        
    # 4. Volatility
    if any(x in k for x in ["bb", "bollinger", "supertrend", "atr", "average_true_range", "parabolic", "sar", "keltner", "donchian"]):
        return "volatility"
        
    # 5. Trend
    if any(x in k for x in ["aroon", "ichimoku", "di_", "adx", "dmi", "chande", "vortex"]):
        return "trend"
        
    # 6. Volume
    if any(x in k for x in ["volume", "vwap", "obv", "cmf", "chaikin", "mfi", "money_flow", "force_index", "trade_count"]):
        return "volume"
        
    # 7. Math functions
    if k in ["abs", "ceil", "floor", "round", "square", "log", "sqrt", "min", "max", "count", "bracket", "bracket_open", "bracket_close"]:
        return "math"
        
    # 8. Group operations
    if k.startswith("group"):
        return "group"
        
    # 9. Price / Volume basics
    if k in ["open", "high", "low", "close", "volume", "hl2", "hlc3", "ohlc4"]:
        return "price_volume"
        
    # Default to price_volume if it seems like a core price property
    if any(x in k for x in ["open", "high", "low", "close", "price", "volume"]):
        return "price_volume"
        
    return "other"

def _load_indicators() -> Dict[str, Dict[str, Any]]:
    """Load and classify indicators from the JSON file."""
    global _INDICATORS
    if _INDICATORS:
        return _INDICATORS
        
    json_path = os.path.join(os.path.dirname(__file__), "indicators.json")
    if not os.path.exists(json_path):
        return {}
        
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        # Standardize and classify
        classified = {}
        for key, item in data.items():
            name = item.get("name", key)
            category = _classify_indicator(key, name)
            
            classified[key] = {
                "key": key,
                "name": name,
                "value": item.get("value", key),
                "has_offset": item.get("has_offset", False),
                "parameters": item.get("parameters", []),
                "category": category
            }
        _INDICATORS = classified
    except Exception as e:
        # Fallback empty dict if load fails
        _INDICATORS = {}
        
    return _INDICATORS

def search_indicators(query: str = "", category: str = "") -> List[Dict[str, Any]]:
    """
    Fuzzy search the indicator catalog.
    Matches query against key, name, and value (case-insensitive substring).
    Optionally filters by category.
    """
    indicators = _load_indicators()
    results = []
    
    q = query.lower().strip()
    cat = category.lower().strip()
    
    for key, item in indicators.items():
        # Category filter
        if cat and item["category"] != cat:
            continue
            
        # Text query filter
        if q:
            key_match = q in item["key"].lower()
            name_match = q in item["name"].lower()
            val_match = q in item["value"].lower()
            if not (key_match or name_match or val_match):
                continue
                
        results.append(item)
        
    return results
