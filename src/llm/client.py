"""LLM client for calling Ollama or OpenAI APIs."""
import json
from typing import Optional

import requests

from src.config import get_settings


class LLMClient:
    """Client for interacting with LLM providers (Ollama/OpenAI)."""

    def __init__(self, provider: Optional[str] = None, model: Optional[str] = None):
        """Initialize LLM client.

        Args:
            provider: LLM provider ('ollama' or 'openai'). Defaults to settings.
            model: Model name. Defaults to settings.
        """
        s = get_settings()
        self.provider = provider or s.llm_provider
        self.model = model or (s.ollama_model if self.provider == "ollama" else s.openai_model)

        if self.provider == "ollama":
            self.base_url = s.ollama_base_url
        else:
            self.base_url = s.openai_base_url
            self.api_key = s.openai_api_key

    def generate(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        """Generate text from LLM.

        Args:
            prompt: User prompt
            system: System prompt (optional)
            **kwargs: Additional parameters (temperature, max_tokens, etc.)

        Returns:
            Generated text response
        """
        if self.provider == "ollama":
            return self._call_ollama(prompt, system, **kwargs)
        else:
            return self._call_openai(prompt, system, **kwargs)

    def _call_ollama(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        """Call Ollama API."""
        url = f"{self.base_url}/api/generate"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }
        if system:
            payload["system"] = system
        if "temperature" in kwargs:
            payload["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            payload["options"] = {"num_predict": kwargs["max_tokens"]}

        try:
            response = requests.post(url, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result.get("response", "")
        except requests.RequestException as e:
            raise RuntimeError(f"Ollama API call failed: {e}")

    def _call_openai(self, prompt: str, system: Optional[str] = None, **kwargs) -> str:
        """Call OpenAI API."""
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
        }
        if "temperature" in kwargs:
            payload["temperature"] = kwargs["temperature"]
        if "max_tokens" in kwargs:
            payload["max_tokens"] = kwargs["max_tokens"]

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except requests.RequestException as e:
            raise RuntimeError(f"OpenAI API call failed: {e}")

    def is_available(self) -> bool:
        """Check if LLM service is available."""
        if self.provider == "ollama":
            try:
                response = requests.get(f"{self.base_url}/api/tags", timeout=5)
                return response.status_code == 200
            except requests.RequestException:
                return False
        else:
            return self.api_key is not None