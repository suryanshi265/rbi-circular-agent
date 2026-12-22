"""Minimal LLM client. Default: Google Gemini API (free tier). Optional: Anthropic Claude.

Set environment variables:
    LLM_PROVIDER = gemini | anthropic      (default gemini)
    GEMINI_API_KEY / ANTHROPIC_API_KEY
    LLM_MODEL    = model id copied from Google AI Studio / Anthropic console
"""
import json
import os
import time
import requests


class LLMError(RuntimeError):
    pass


def _gemini(prompt: str, model: str, key: str) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    r = requests.post(url, params={"key": key}, json=body, timeout=120)
    if r.status_code == 429:
        raise LLMError("rate_limited")
    if not r.ok:
        raise LLMError(f"Gemini error {r.status_code}: {r.text[:300]}")
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _anthropic(prompt: str, model: str, key: str) -> str:
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=120,
                      headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                      json={"model": model, "max_tokens": 4000, "temperature": 0,
                            "messages": [{"role": "user", "content": prompt}]})
    if r.status_code == 429:
        raise LLMError("rate_limited")
    if not r.ok:
        raise LLMError(f"Anthropic error {r.status_code}: {r.text[:300]}")
    return r.json()["content"][0]["text"]


def complete_json(prompt: str, retries: int = 4) -> dict:
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    model = os.getenv("LLM_MODEL")
    if not model:
        raise LLMError("Set LLM_MODEL to a model id from your provider's console.")
    key = os.getenv("GEMINI_API_KEY" if provider == "gemini" else "ANTHROPIC_API_KEY")
    if not key:
        raise LLMError(f"Missing API key for {provider}.")
    call = _gemini if provider == "gemini" else _anthropic
    for attempt in range(retries):
        try:
            raw = call(prompt, model, key)
            return parse_json(raw)
        except LLMError as e:
            if str(e) == "rate_limited" and attempt < retries - 1:
                time.sleep(15 * (attempt + 1))      # free tier: back off and retry
                continue
            raise
        except ValueError:
            if attempt == retries - 1:
                raise
    raise LLMError("No response")


def parse_json(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[raw.find("{"):]
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model output")
    return json.loads(raw[start:end + 1])
