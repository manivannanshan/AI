"""
Ollama Client - Handles communication with Ollama local models
"""

import requests
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class ChatResponse:
    """Represents a response from the model"""
    content: str
    model: str
    done: bool
    tool_calls: Optional[List[Dict]] = None


class OllamaClient:
    """Client for interacting with Ollama API"""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3"):
        self.base_url = base_url
        self.model = model
        self.session = requests.Session()

    def chat(self, messages: List[Dict], temperature: float = 0.7, stream: bool = False, tools: Optional[List[Dict]] = None) -> ChatResponse:
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model, 
            "messages": messages, 
            "stream": False,
            "temperature": temperature
        }
        if tools:
            payload["tools"] = tools
        try:
            response = self.session.post(url, json=payload, timeout=300)
            if response.status_code == 404:
                # Try with older /api/generate endpoint
                prompt = self._messages_to_prompt(messages)
                return self._generate_with_fallback(prompt, temperature)
            response.raise_for_status()
            data = response.json()
            return ChatResponse(content=data.get("message", {}).get("content", ""), model=data.get("model", self.model), done=data.get("done", True), tool_calls=data.get("message", {}).get("tool_calls", None))
        except requests.exceptions.ReadTimeout:
            raise Exception("Request timed out. The model may be loading. Please try again.")
        except requests.exceptions.HTTPError as e:
            raise

    def _messages_to_prompt(self, messages: List[Dict]) -> str:
        """Convert messages to a simple prompt string for fallback"""
        prompt = ""
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                prompt += f"System: {content}\n"
            elif role == "user":
                prompt += f"User: {content}\n"
            elif role == "assistant":
                prompt += f"Assistant: {content}\n"
        prompt += "Assistant: "
        return prompt

    def _generate_with_fallback(self, prompt: str, temperature: float) -> ChatResponse:
        """Fallback to /api/generate if /api/chat is not available"""
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": False, "temperature": temperature}
        response = self.session.post(url, json=payload, timeout=120)
        response.raise_for_status()
        data = response.json()
        return ChatResponse(content=data.get("response", ""), model=self.model, done=True)

    def generate(self, prompt: str, temperature: float = 0.7, stream: bool = False) -> str:
        url = f"{self.base_url}/api/generate"
        payload = {"model": self.model, "prompt": prompt, "stream": stream, "temperature": temperature}
        try:
            response = self.session.post(url, json=payload, timeout=300)
            response.raise_for_status()
            return response.json().get("response", "")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 404:
                raise Exception("Ollama API not found. Make sure Ollama is running and up to date. Run 'ollama --version' to check.")
            raise

    def list_models(self) -> List[Dict]:
        response = self.session.get(f"{self.base_url}/api/tags")
        response.raise_for_status()
        return response.json().get("models", [])

    def check_health(self) -> bool:
        try:
            # Try the new API endpoint first
            response = self.session.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                return True
            # Fallback to old endpoint
            response = self.session.get(self.base_url, timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"Warning: Could not connect to Ollama: {e}")
            return False
