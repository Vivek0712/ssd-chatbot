"""
Web Scraper Tool for AWS SCD Event Website
Uses trafilatura and BeautifulSoup for intelligent content extraction
"""

import requests
import logging
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import trafilatura
from trafilatura.settings import use_config
import time
import hashlib

# Configure logging
logger = logging.getLogger(__name__)


class WebScraperTool:
    """
    Web scraping tool with domain restrictions and intelligent content extraction
    """
    
    def __init__(
        self,
        allowed_domains: List[str],
        user_agent: str = "AWS-SCD-Assistant/1.0 (Event Information Bot)",
        cache_ttl: int = 3600,  # 1 hour cache
        rate_limit_delay: float = 1.0  # seconds between requests
    ):
        self.allowed_domains = allowed_domains
        self.user_agent = user_agent
        self.cache_ttl = cache_ttl
        self.rate_limit_delay = rate_limit_delay
        self.last_request_time = 0
        
        # Simple in-memory cache (use Redis in production)
        self._cache: Dict[str, Dict] = {}
        
        # Configure trafilatura for better extraction
        self.trafilatura_config = use_config()
        self.trafilatura_config.set("DEFAULT", "EXTRACTION_TIMEOUT", "30")
        
        logger.info(f"WebScraperTool initialized with domains: {allowed_domains}")
    
    def is_allowed_domain(self, url: str) -> bool:
        """Check if URL is from an allowed domain"""
        try:
            parsed = urlparse(url)
            hostname = parsed.netloc.lower()
            return any(domain.lower() in hostname for domain in self.allowed_domains)
        except Exception as e:
            logger.error(f"Error parsing URL {url}: {e}")
            return False
    
    def _get_cache_key(self, url: str, query: str = "") -> str:
        """Generate cache key"""
        content = f"{url}:{query}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[Dict]:
        """Get cached content if not expired"""
        if cache_key in self._cache:
            cached = self._cache[cache_key]
            if time.time() - cached['timestamp'] < self.cache_ttl:
                logger.info(f"Cache hit for key: {cache_key}")
                return cached['data']
            else:
                # Expired cache
                del self._cache[cache_key]
        return None
    
    def _set_cache(self, cache_key: str, data: Dict):
        """Cache the data"""
        self._cache[cache_key] = {
            'data': data,
            'timestamp': time.time()
        }
    
    def _rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - time_since_last
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)
        self.last_request_time = time.time()
    
    def fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch a single page with error handling
        
        Args:
            url: URL to fetch
            
        Returns:
            HTML content or None if error
        """
        if not self.is_allowed_domain(url):
            logger.warning(f"Blocked URL not in allowed domains: {url}")
            return None
        
        # Check cache
        cache_key = self._get_cache_key(url)
        cached = self._get_from_cache(cache_key)
        if cached:
            return cached
        
        # Rate limiting
        self._rate_limit()
        
        try:
            headers = {
                'User-Agent': self.user_agent,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            response = requests.get(
                url,
                headers=headers,
                timeout=10,
                allow_redirects=True
            )
            response.raise_for_status()
            
            html_content = response.text
            
            # Cache the content
            self._set_cache(cache_key, html_content)
            
            logger.info(f"Successfully fetched: {url}")
            return html_content
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching {url}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching {url}: {e}")
        
        return None
    
    def extract_content(self, html: str, url: str) -> Dict[str, any]:
        """
        Extract main content from HTML using trafilatura
        
        Args:
            html: HTML content
            url: Source URL for context
            
        Returns:
            Dictionary with extracted content and metadata
        """
        try:
            # Extract with trafilatura (best for article content)
            extracted = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                include_links=True,
                config=self.trafilatura_config,
                output_format='txt'
            )
            
            if extracted:
                # Also extract title and metadata
                soup = BeautifulSoup(html, 'lxml')
                title = soup.find('title')
                title_text = title.get_text(strip=True) if title else ""
                
                # Extract meta description
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                description = meta_desc.get('content', '') if meta_desc else ""
                
                return {
                    'content': extracted,
                    'title': title_text,
                    'description': description,
                    'url': url,
                    'extraction_method': 'trafilatura'
                }
            else:
                # Fallback to BeautifulSoup extraction
                return self._fallback_extraction(html, url)
                
        except Exception as e:
            logger.error(f"Extraction error for {url}: {e}")
            return self._fallback_extraction(html, url)
    
    def _fallback_extraction(self, html: str, url: str) -> Dict[str, any]:
        """Fallback extraction using BeautifulSoup"""
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header"]):
                script.decompose()
            
            # Get title
            title = soup.find('title')
            title_text = title.get_text(strip=True) if title else ""
            
            # Try to find main content areas
            main_content = (
                soup.find('main') or 
                soup.find('article') or 
                soup.find('div', class_=['content', 'main-content', 'post-content']) or
                soup.find('body')
            )
            
            if main_content:
                text = main_content.get_text(separator='\n', strip=True)
            else:
                text = soup.get_text(separator='\n', strip=True)
            
            # Clean up whitespace
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            content = '\n'.join(lines)
            
            return {
                'content': content,
                'title': title_text,
                'description': '',
                'url': url,
                'extraction_method': 'beautifulsoup'
            }
            
        except Exception as e:
            logger.error(f"Fallback extraction error for {url}: {e}")
            return {
                'content': '',
                'title': '',
                'description': '',
                'url': url,
                'extraction_method': 'failed'
            }
    
    def search(
        self,
        query: str,
        max_results: int = 3,
        base_url: Optional[str] = None
    ) -> List[Dict[str, str]]:
        """
        Search for content matching the query
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            base_url: Optional base URL to start from
            
        Returns:
            List of dictionaries with content and metadata
        """
        if not base_url and self.allowed_domains:
            base_url = f"https://{self.allowed_domains[0]}"
        
        logger.info(f"Searching for: '{query}' on {base_url}")
        
        results = []
        
        try:
            # Fetch main page
            html = self.fetch_page(base_url)
            if not html:
                return results
            
            # Extract content
            extracted = self.extract_content(html, base_url)
            
            # Simple keyword matching (can be improved with embeddings)
            query_lower = query.lower()
            query_terms = query_lower.split()
            
            content = extracted['content'].lower()
            
            # Check if query matches
            relevance_score = sum(1 for term in query_terms if term in content)
            
            if relevance_score > 0:
                # Find relevant excerpt
                excerpt = self._find_relevant_excerpt(
                    extracted['content'],
                    query,
                    max_length=500
                )
                
                results.append({
                    'content': excerpt,
                    'url': base_url,
                    'title': extracted['title'],
                    'relevance': relevance_score
                })
            
            # Also try to scrape common subpages
            soup = BeautifulSoup(html, 'lxml')
            links = soup.find_all('a', href=True)
            
            # Common event page patterns
            target_pages = [
                'schedule', 'agenda', 'venue', 'speakers', 'register',
                'registration', 'tickets', 'about', 'contact', 'sponsors'
            ]
            
            scraped_urls = {base_url}
            
            for link in links:
                if len(results) >= max_results:
                    break
                
                href = link.get('href', '')
                full_url = urljoin(base_url, href)
                
                # Skip if already scraped
                if full_url in scraped_urls:
                    continue
                
                # Check if relevant to query
                link_text = link.get_text(strip=True).lower()
                if any(term in link_text or term in href.lower() for term in query_terms):
                    # Scrape this page
                    sub_html = self.fetch_page(full_url)
                    if sub_html:
                        sub_extracted = self.extract_content(sub_html, full_url)
                        sub_content = sub_extracted['content'].lower()
                        
                        sub_relevance = sum(1 for term in query_terms if term in sub_content)
                        
                        if sub_relevance > 0:
                            excerpt = self._find_relevant_excerpt(
                                sub_extracted['content'],
                                query,
                                max_length=500
                            )
                            
                            results.append({
                                'content': excerpt,
                                'url': full_url,
                                'title': sub_extracted['title'],
                                'relevance': sub_relevance
                            })
                            
                            scraped_urls.add(full_url)
            
            # Sort by relevance
            results.sort(key=lambda x: x['relevance'], reverse=True)
            
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            return results
    
    def _find_relevant_excerpt(
        self,
        content: str,
        query: str,
        max_length: int = 500
    ) -> str:
        """
        Find the most relevant excerpt from content
        
        Args:
            content: Full content text
            query: Search query
            max_length: Maximum length of excerpt
            
        Returns:
            Relevant excerpt
        """
        query_terms = query.lower().split()
        content_lower = content.lower()
        
        # Find first occurrence of any query term
        first_match = len(content)
        for term in query_terms:
            idx = content_lower.find(term)
            if idx != -1 and idx < first_match:
                first_match = idx
        
        if first_match == len(content):
            # No match found, return beginning
            return content[:max_length] + ("..." if len(content) > max_length else "")
        
        # Extract context around the match
        start = max(0, first_match - 100)
        end = min(len(content), first_match + max_length - 100)
        
        excerpt = content[start:end].strip()
        
        # Add ellipsis
        if start > 0:
            excerpt = "..." + excerpt
        if end < len(content):
            excerpt = excerpt + "..."
        
        return excerpt
    
    def clear_cache(self):
        """Clear the cache"""
        self._cache.clear()
        logger.info("Cache cleared")

