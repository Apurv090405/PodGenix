from langchain_core.tools import tool
import requests
from typing import List, Dict, Any
import time

@tool
def news_fetch(topic: str, location: str) -> List[Dict[str, str]]:
    """
    Fetch top 20 news articles relevant to the topic and location using Google Custom Search API.
    Returns an empty JSON array if no results or errors occur.
    """
    api_key = "AIzaSyB1xiMBbyXX-cwO9HDjOx6tVY-tpoFbRFI"  # Replace with your Google Custom Search API key
    cse_id = "your_custom_search_engine_id"  # Replace with your Custom Search Engine ID
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": api_key,
        "cx": cse_id,
        "q": f"{topic} {location} news",
        "num": 10,  # Max per request; make up to 2 calls for 20 results
        "sort": "date",
    }
    
    try:
        results = []
        for start in [1, 11]:  # Paginate to get up to 20 results
            params["start"] = start
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            items = data.get("items", [])
            for item in items:
                results.append({
                    "title": item.get("title", "No title"),
                    "description": item.get("snippet", "No description"),
                    "link": item.get("link", "No link")
                })
            if len(results) >= 20:
                break
            
            # Wait 10 seconds between API calls to prevent rate limiting
            if start == 1:  # Only wait after first call, not after second
                print("Waiting 10 seconds after news API call...")
                time.sleep(10)
                
        return results[:20]  # Return up to 20 results
    except requests.RequestException:
        return []  # Return empty JSON array on error