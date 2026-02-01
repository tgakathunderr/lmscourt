import aiohttp
import json
import logging

logger = logging.getLogger(__name__)

async def search_wikipedia(query):
    # Use Wikipedia API via aiohttp for async fetching
    url = f"https://en.wikipedia.org/w/api.php?action=query&format=json&prop=extracts&exintro&explaintext&redirects=1&titles={query}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    pages = data.get('query', {}).get('pages', {})
                    if not pages:
                        return "No Wikipedia results found."
                    page = next(iter(pages.values()))
                    return page.get('extract', 'No introductory text available.')[:1000]
                return f"Wikipedia API error: {response.status}"
    except Exception as e:
        return f"Wikipedia async error: {str(e)}"

async def search_duckduckgo(query):
    # DuckDuckGo-Search library isn't naturally async, so we'll do a simple direct query or wrap it
    # For now, let's use a simple direct search or re-wrap the library if possible
    # Actually, we can use a thread-pool for the library call if needed, but direct fetching is cleaner for async
    url = f"https://api.duckduckgo.com/?q={query}&format=json"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    abstract = data.get('AbstractText', '')
                    if abstract:
                        return abstract
                    return "No DuckDuckGo abstract found."
                return f"DuckDuckGo API error: {response.status}"
    except Exception as e:
        return f"DuckDuckGo async error: {str(e)}"

TOOLS = {
    "wikipedia": search_wikipedia,
    "duckduckgo": search_duckduckgo
}
