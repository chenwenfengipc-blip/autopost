"""
AI-powered caption generation for social media posts.
Supports: OpenAI, Anthropic Claude, Google Gemini, DeepSeek, OpenRouter, Groq.
API keys are stored in config and never exposed to the frontend.
"""

import asyncio
import logging
from typing import Literal

logger = logging.getLogger(__name__)

Provider = Literal["openai", "claude", "gemini", "deepseek", "openrouter", "groq"]


def build_prompt(post: dict, custom_prompt: str | None = None) -> str:
    """Build the prompt for caption generation."""
    platform = post.get("platform", "social media")
    media_type = post.get("media_type", "post")
    original_caption = post.get("caption", "").strip()

    if custom_prompt and "{caption}" in custom_prompt:
        prompt = custom_prompt.replace("{caption}", original_caption)
        prompt = prompt.replace("{platform}", platform)
        prompt = prompt.replace("{media_type}", media_type)
        return prompt

    prompt = f"Write an engaging {platform} {media_type} caption."
    if original_caption:
        prompt += f" Use this as inspiration:\n\n{original_caption}"
    prompt += (
        "\n\nRequirements:\n"
        "- Start with a catchy first line (like a title)\n"
        "- Keep it under 2000 characters\n"
        "- Include 3-5 relevant hashtags at the end\n"
        "- Write in a friendly, authentic tone\n"
        "- Return ONLY the caption text, no explanations"
    )
    return prompt


async def generate_caption(
    post: dict,
    provider: Provider,
    api_key: str,
    custom_prompt: str | None = None,
) -> str:
    """Generate a social media caption using the configured AI provider."""
    if not api_key:
        return "⚠️ API key not configured. Set it in Settings → AI Caption."

    prompt = build_prompt(post, custom_prompt)

    try:
        if provider == "openai":
            return await _call_openai(prompt, api_key)
        elif provider == "gemini":
            return await _call_gemini(prompt, api_key)
        elif provider == "claude":
            return await _call_claude(prompt, api_key)
        elif provider == "deepseek":
            return await _call_openai_compat(
                prompt, api_key,
                "https://api.deepseek.com/v1/chat/completions",
                "deepseek-chat",
            )
        elif provider == "openrouter":
            return await _call_openai_compat(
                prompt, api_key,
                "https://openrouter.ai/api/v1/chat/completions",
                "openrouter/auto",
                extra_headers={"HTTP-Referer": "https://github.com/autopost", "X-Title": "Autopost"},
            )
        elif provider == "groq":
            return await _call_openai_compat(
                prompt, api_key,
                "https://api.groq.com/openai/v1/chat/completions",
                "mixtral-8x7b-32768",
            )
        else:
            return "⚠️ Unknown AI provider. Choose OpenAI, Gemini, Claude, DeepSeek, OpenRouter, or Groq in Settings."
    except Exception as e:
        logger.exception("AI caption generation failed")
        return f"⚠️ AI generation failed: {e}"


async def _call_openai(prompt: str, api_key: str) -> str:
    """Call OpenAI GPT-3.5-turbo or GPT-4o mini."""
    import requests

    def _req():
        return requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "gpt-3.5-turbo",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a social media manager writing engaging captions.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 500,
                "temperature": 0.8,
            },
            timeout=30,
        )

    resp = await asyncio.to_thread(_req)
    if resp.ok:
        return resp.json()["choices"][0]["message"]["content"].strip()
    raise RuntimeError(f"OpenAI API error: {resp.status_code} {resp.text[:200]}")


async def _call_openai_compat(
    prompt: str,
    api_key: str,
    endpoint: str,
    model: str,
    extra_headers: dict | None = None,
) -> str:
    """Call any OpenAI-compatible chat completion API (DeepSeek, OpenRouter, Groq, etc.)."""
    import requests

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)

    def _req():
        return requests.post(
            endpoint,
            headers=headers,
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a social media manager writing engaging captions. Return ONLY the caption text, no explanations."},
                    {"role": "user", "content": prompt},
                ],
                "max_tokens": 500,
                "temperature": 0.8,
            },
            timeout=30,
        )

    resp = await asyncio.to_thread(_req)
    if resp.ok:
        return resp.json()["choices"][0]["message"]["content"].strip()
    raise RuntimeError(f"{model} API error: {resp.status_code} {resp.text[:200]}")


async def _call_gemini(prompt: str, api_key: str) -> str:
    """Call Google Gemini API (free tier)."""
    import requests

    def _req():
        return requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}",
            headers={"Content-Type": "application/json"},
            json={
                "contents": [{
                    "parts": [{"text": prompt}]
                }]
            },
            timeout=30,
        )

    resp = await asyncio.to_thread(_req)
    if resp.ok:
        candidates = resp.json().get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            if parts:
                return parts[0]["text"].strip()
        return "⚠️ Gemini returned no content."
    raise RuntimeError(f"Gemini API error: {resp.status_code} {resp.text[:200]}")


async def _call_claude(prompt: str, api_key: str) -> str:
    """Call Anthropic Claude API."""
    import requests

    def _req():
        return requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            json={
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 500,
                "system": "You are a social media manager writing engaging captions. Return ONLY the caption text, no explanations.",
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=30,
        )

    resp = await asyncio.to_thread(_req)
    if resp.ok:
        content = resp.json().get("content", [])
        if content:
            return content[0]["text"].strip()
        return "⚠️ Claude returned no content."
    raise RuntimeError(f"Claude API error: {resp.status_code} {resp.text[:200]}")
