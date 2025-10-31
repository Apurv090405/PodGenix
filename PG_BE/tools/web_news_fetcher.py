from langchain_core.tools import tool
from typing import List, Dict, Any
import requests
from bs4 import BeautifulSoup
import time
import random
from urllib.parse import quote_plus, urljoin
import re

@tool
def web_news_fetch(topic: str, location: str) -> List[Dict[str, str]]:
    """
    Returns an empty JSON array if no results or errors occur.
    """
    try:
        print(f"🔍 Searching for news about '{topic}' in {location}...")
        
        # Try multiple news sources
        all_articles = []
        
        # 1. Try Google News first
        google_articles = _fetch_google_news(topic, location)
        all_articles.extend(google_articles)
        
        # 2. Try Bing News
        bing_articles = _fetch_bing_news(topic, location)
        all_articles.extend(bing_articles)
        
        # 3. Try BBC News
        bbc_articles = _fetch_bbc_news(topic, location)
        all_articles.extend(bbc_articles)
        
        # 4. Try Reuters
        reuters_articles = _fetch_reuters_news(topic, location)
        all_articles.extend(reuters_articles)
        
        # 5. Try CNN
        cnn_articles = _fetch_cnn_news(topic, location)
        all_articles.extend(cnn_articles)
        
        # Remove duplicates and limit to 20 articles
        unique_articles = _remove_duplicates(all_articles)
        final_articles = unique_articles[:20]
        
        print(f"✅ Found {len(final_articles)} unique news articles")
        return final_articles
        
    except Exception as e:
        print(f"❌ Web news fetch failed: {e}")
        return []

def _fetch_google_news(topic: str, location: str) -> List[Dict[str, str]]:
    """Fetch news from Google News with improved scraping"""
    try:
        # Create search query
        query = f"{topic} {location} news"
        encoded_query = quote_plus(query)
        
        # Google News URL
        url = f"https://news.google.com/search?q={encoded_query}&hl=en&gl=US&ceid=US:en"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        articles = []
        
        # Multiple selectors for Google News articles
        selectors = [
            'article[jslog] a',
            'div[jslog] a[href*="/articles/"]',
            'a[href*="/articles/"]',
            'h3 a',
            'h4 a'
        ]
        
        for selector in selectors:
            article_links = soup.select(selector)
            for link in article_links[:15]:  # Get more articles
                try:
                    title = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    if title and len(title) > 15 and href:  # Better filtering
                        # Clean up Google News URLs
                        if href.startswith('./'):
                            href = href[2:]
                        if not href.startswith('http'):
                            href = f"https://news.google.com/{href}"
                            
                        articles.append({
                            "title": title,
                            "description": f"Latest news about {topic} from Google News",
                            "link": href,
                            "source": "Google News"
                        })
                except Exception:
                    continue
            
            if articles:  # If we found articles with this selector, break
                break
        
        print(f"📰 Google News: Found {len(articles)} articles")
        return articles[:10]  # Limit to 10
        
    except Exception as e:
        print(f"⚠️  Google News fetch failed: {e}")
        return []

def _fetch_bing_news(topic: str, location: str) -> List[Dict[str, str]]:
    """Fetch news from Bing News"""
    try:
        query = f"{topic} {location} news"
        encoded_query = quote_plus(query)
        
        # Bing News URL
        url = f"https://www.bing.com/news/search?q={encoded_query}&FORM=HDRSC6"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        articles = []
        
        # Bing News selectors
        selectors = [
            'div[class*="news-card"] a',
            'div[class*="newsitem"] a',
            'a[href*="bing.com/news"]',
            'h2 a',
            'h3 a'
        ]
        
        for selector in selectors:
            article_links = soup.select(selector)
            for link in article_links[:10]:
                try:
                    title = link.get_text(strip=True)
                    href = link.get('href', '')
                    
                    if title and len(title) > 15 and href:
                        articles.append({
                            "title": title,
                            "description": f"Latest news about {topic} from Bing News",
                            "link": href,
                            "source": "Bing News"
                        })
                except Exception:
                    continue
            
            if articles:
                break
        
        print(f"📰 Bing News: Found {len(articles)} articles")
        return articles[:8]  # Limit to 8
        
    except Exception as e:
        print(f"⚠️  Bing News fetch failed: {e}")
        return []

def _fetch_bbc_news(topic: str, location: str) -> List[Dict[str, str]]:
    """Fetch news from BBC News"""
    try:
        query = f"{topic} {location}"
        encoded_query = quote_plus(query)
        
        # BBC News search URL
        url = f"https://www.bbc.com/search?q={encoded_query}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        articles = []
        
        # Find BBC article links
        article_links = soup.find_all('a', href=re.compile(r'/news/'))
        
        for link in article_links[:5]:  # Limit to 5 from BBC
            title = link.get_text(strip=True)
            if title and len(title) > 10:
                articles.append({
                    "title": title,
                    "description": f"BBC News article about {topic}",
                    "link": urljoin("https://www.bbc.com", link.get('href', '')),
                    "source": "BBC News"
                })
        
        print(f"📰 BBC News: Found {len(articles)} articles")
        return articles
        
    except Exception as e:
        print(f"⚠️  BBC News fetch failed: {e}")
        return []

def _fetch_reuters_news(topic: str, location: str) -> List[Dict[str, str]]:
    """Fetch news from Reuters"""
    try:
        query = f"{topic} {location}"
        encoded_query = quote_plus(query)
        
        # Reuters search URL
        url = f"https://www.reuters.com/search/news?blob={encoded_query}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        articles = []
        
        # Find Reuters article links
        article_links = soup.find_all('a', href=re.compile(r'/article/'))
        
        for link in article_links[:5]:  # Limit to 5 from Reuters
            title = link.get_text(strip=True)
            if title and len(title) > 10:
                articles.append({
                    "title": title,
                    "description": f"Reuters article about {topic}",
                    "link": urljoin("https://www.reuters.com", link.get('href', '')),
                    "source": "Reuters"
                })
        
        print(f"📰 Reuters: Found {len(articles)} articles")
        return articles
        
    except Exception as e:
        print(f"⚠️  Reuters fetch failed: {e}")
        return []

def _fetch_cnn_news(topic: str, location: str) -> List[Dict[str, str]]:
    """Fetch news from CNN"""
    try:
        query = f"{topic} {location}"
        encoded_query = quote_plus(query)
        
        # CNN search URL
        url = f"https://www.cnn.com/search?q={encoded_query}"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        articles = []
        
        # Find CNN article links
        article_links = soup.find_all('a', href=re.compile(r'/2024/|/2023/'))
        
        for link in article_links[:5]:  # Limit to 5 from CNN
            title = link.get_text(strip=True)
            if title and len(title) > 10:
                articles.append({
                    "title": title,
                    "description": f"CNN article about {topic}",
                    "link": urljoin("https://www.cnn.com", link.get('href', '')),
                    "source": "CNN"
                })
        
        print(f"📰 CNN: Found {len(articles)} articles")
        return articles
        
    except Exception as e:
        print(f"⚠️  CNN fetch failed: {e}")
        return []

def _remove_duplicates(articles: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Remove duplicate articles based on title similarity"""
    unique_articles = []
    seen_titles = set()
    
    for article in articles:
        title = article.get('title', '').lower().strip()
        if title and title not in seen_titles:
            seen_titles.add(title)
            unique_articles.append(article)
    
    return unique_articles

def _get_random_delay():
    """Get a random delay between requests to avoid being blocked"""
    return random.uniform(1, 3)

# Alternative function for more advanced scraping with Selenium
@tool
def advanced_web_news_fetch(topic: str, location: str) -> List[Dict[str, str]]:
    """
    Advanced news fetching using Selenium for JavaScript-heavy sites.
    Requires selenium and webdriver. Falls back to basic scraping if not available.
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        
        print(f"🔍 Advanced search for news about '{topic}' in {location}...")
        
        # Setup Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        articles = []
        
        try:
            # Initialize Chrome driver
            driver = webdriver.Chrome(options=chrome_options)
            
            # Search Google News
            query = f"{topic} {location} news"
            encoded_query = quote_plus(query)
            url = f"https://news.google.com/search?q={encoded_query}&hl=en&gl=US&ceid=US:en"
            
            driver.get(url)
            time.sleep(3)  # Wait for page to load
            
            # Find article elements
            article_elements = driver.find_elements(By.CSS_SELECTOR, 'a[href*="/articles/"]')
            
            for element in article_elements[:10]:
                try:
                    title = element.text.strip()
                    if title and len(title) > 10:
                        link = element.get_attribute('href')
                        articles.append({
                            "title": title,
                            "description": f"News article about {topic}",
                            "link": link or "",
                            "source": "Google News (Selenium)"
                        })
                except Exception as e:
                    continue
            
            driver.quit()
            
        except Exception as e:
            print(f"⚠️  Selenium failed, falling back to basic scraping: {e}")
            return web_news_fetch(topic, location)
        
        print(f"✅ Advanced search found {len(articles)} articles")
        return articles[:20]
        
    except ImportError:
        print("⚠️  Selenium not available, using basic scraping")
        return web_news_fetch(topic, location)
    except Exception as e:
        print(f"❌ Advanced news fetch failed: {e}")
        return web_news_fetch(topic, location)
