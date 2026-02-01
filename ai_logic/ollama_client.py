import aiohttp
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OllamaClient:
    def __init__(self, model="gpt-oss:20b-cloud", base_url="http://localhost:11434"):
        self.model = model
        self.base_url = f"{base_url}/api/generate"
        self._session = None

    async def get_session(self):
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def generate_response(self, prompt, system_prompt=None, stream=False):
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": stream
        }
        if system_prompt:
            payload["system"] = system_prompt

        session = await self.get_session()
        try:
            async with session.post(self.base_url, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"Ollama error {response.status}: {error_text}")
                    if response.status == 404:
                        return f"Error: Model '{self.model}' not found. Please run 'ollama pull {self.model}'."
                    return f"Error: Ollama returned status {response.status}."
                
                if stream:
                    return response
                
                result = await response.json()
                return result.get("response", "")
        except aiohttp.ClientConnectorError:
            logger.error("Could not connect to Ollama server.")
            return "Error: Ollama server is not running."
        except Exception as e:
            logger.error(f"Unexpected exception: {e}")
            return f"Error: {str(e)}"

    async def close(self):
        if self._session:
            await self._session.close()

client = OllamaClient()
