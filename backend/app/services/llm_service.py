import os
import json
import requests
from typing import Generator

class LLMService:
    def __init__(self):
        self.ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.model = os.getenv("OLLAMA_MODEL")
        if not self.model:
            raise KeyError("OLLAMA_MODEL environment variable is required")
        self.initial_timeout = 10
    
    def generate(self, prompt: str, temperature: float = 0.7, stream: bool = False):
        url = f"{self.ollama_host}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "temperature": temperature,
            "stream": stream
        }
        
        if stream:
            return self._generate_stream(url, payload)
        else:
            return self._generate_sync(url, payload)
    
    def _generate_sync(self, url: str, payload: dict) -> dict:
        response = requests.post(url, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()
    
    def _generate_stream(self, url: str, payload: dict) -> Generator[str, None, None]:
        response = requests.post(url, json=payload, stream=True, timeout=self.initial_timeout)
        response.raise_for_status()
        
        for line in response.iter_lines():
            if line:
                try:
                    data = json.loads(line.decode('utf-8'))
                    if 'response' in data:
                        yield data['response']
                except (json.JSONDecodeError, KeyError):
                    continue
    
    def health_check(self) -> bool:
        try:
            url = f"{self.ollama_host}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if 'models' in data:
                model_names = [m.get('name', '') for m in data['models']]
                return self.model in model_names
            
            return False
        except Exception:
            return False
