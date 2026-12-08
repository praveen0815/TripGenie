import json
import re
from abc import ABC, abstractmethod
from typing import Protocol

import httpx

from app.core.config import Settings


class LLMProvider(Protocol):
    name: str
    model: str

    def generate_json(self, system_prompt: str, messages: list[dict], response_schema: dict) -> dict:
        ...


class MockLLMProvider:
    name = "mock"
    model = "mock-deterministic-v1"

    def generate_json(self, system_prompt: str, messages: list[dict], response_schema: dict) -> dict:
        text = "\n".join(
            message["content"] for message in messages if message["role"] in ("user", "assistant")
        )
        lower = text.lower()

        destination = None
        for candidate in (
            "tokyo", "paris", "london", "dubai", "singapore", "new york",
            "bali", "rome", "sydney", "goa", "kerala", "agra",
        ):
            if candidate in lower:
                destination = candidate.title()
                break

        duration_match = re.search(r"\b(\d{1,3})\s*(?:day|days)\b", lower)
        if not duration_match:
            duration_match = re.search(r"\b(\d{1,3})\s*(?:week|weeks)\b", lower)
            duration_days = int(duration_match.group(1)) * 7 if duration_match else None
        else:
            duration_days = int(duration_match.group(1))

        traveler_match = re.search(r"\b(\d{1,2})\s*(?:traveler|travellers|people|persons|adults)\b", lower)
        travelers = int(traveler_match.group(1)) if traveler_match else (2 if "couple" in lower or "honeymoon" in lower else None)

        budget_match = re.search(r"(?:[$€£]\s*(\d[\d,.]*)|\b(\d[\d,.]*)\s*(usd|eur|gbp|inr)\b)", lower)
        amount = None
        currency = None
        if budget_match:
            raw = budget_match.group(1) or budget_match.group(2)
            amount = float(raw.replace(",", "")) if raw else None
            if "$" in lower:
                currency = "USD"
            elif "€" in lower:
                currency = "EUR"
            elif "£" in lower:
                currency = "GBP"
            elif budget_match.group(3):
                currency = budget_match.group(3).upper()

        interests = []
        for interest in ("food", "history", "culture", "nature", "beach", "adventure", "shopping", "art"):
            if interest in lower:
                interests.append(interest)

        return {
            "destination": destination,
            "destinations": [destination] if destination else [],
            "budget": {"amount": amount, "currency": currency},
            "duration_days": duration_days,
            "travellers": travelers,
            "travelers": travelers,
            "interests": interests,
            "pace": "balanced",
            "accommodation_type": "any",
            "transportation": [],
            "dietary_requirements": [],
            "missing_fields": [],
        }


def _extract_json_text(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


class GeminiProvider:
    name = "gemini"

    def __init__(self, settings: Settings) -> None:
        self.model = settings.llm_model
        self.api_key = settings.llm_api_key
        base = settings.llm_api_base_url.rstrip("/") or "https://generativelanguage.googleapis.com/v1beta"
        self.url = f"{base}/models/{self.model}:generateContent"
        self.timeout = settings.llm_timeout_seconds

    def generate_json(self, system_prompt: str, messages: list[dict], response_schema: dict) -> dict:
        if not self.api_key:
            raise RuntimeError("Gemini provider is not configured.")
        contents = [
            {"role": "user" if message["role"] != "assistant" else "model", "parts": [{"text": message["content"]}]}
            for message in messages
        ]
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": response_schema,
            },
        }
        response = httpx.post(
            self.url,
            params={"key": self.api_key},
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json_text(text)


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(self, settings: Settings) -> None:
        self.model = settings.llm_model
        self.api_key = settings.llm_api_key
        self.base_url = settings.llm_api_base_url.rstrip("/") or "https://api.openai.com/v1"
        self.timeout = settings.llm_timeout_seconds

    def generate_json(self, system_prompt: str, messages: list[dict], response_schema: dict) -> dict:
        if not self.api_key:
            raise RuntimeError("OpenAI-compatible provider is not configured.")
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }
        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        return _extract_json_text(text)


def create_llm_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider.strip().lower()
    if provider in ("mock", ""):
        return MockLLMProvider()
    if provider in ("gemini", "google"):
        return GeminiProvider(settings)
    if provider in ("openai", "openai-compatible", "openai_compatible"):
        return OpenAICompatibleProvider(settings)
    raise RuntimeError("Unsupported LLM provider.")
