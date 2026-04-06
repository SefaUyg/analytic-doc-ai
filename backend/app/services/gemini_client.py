"""Async helpers for Google Gemini (Generative Language API)."""
import asyncio
import json
import logging
import re
from typing import Any

import google.generativeai as genai

from app.config import Settings

logger = logging.getLogger(__name__)


def configure_gemini(settings: Settings) -> None:
    genai.configure(api_key=settings.gemini_api_key)


def _extract_text(response: Any) -> str:
    try:
        t = response.text
        if t:
            return t.strip()
    except ValueError:
        pass
    parts: list[str] = []
    for cand in getattr(response, "candidates", None) or []:
        content = getattr(cand, "content", None)
        if not content:
            continue
        for p in getattr(content, "parts", None) or []:
            if getattr(p, "text", None):
                parts.append(p.text)
    return "".join(parts).strip()


def _total_tokens(response: Any) -> int | None:
    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return None
    return getattr(meta, "total_token_count", None)


async def generate_text(
    settings: Settings,
    *,
    system_instruction: str,
    user_message: str,
    model: str | None = None,
    temperature: float = 0.2,
) -> tuple[str, int | None]:
    name = model or settings.gemini_model
    m = genai.GenerativeModel(
        model_name=name,
        system_instruction=system_instruction,
    )
    gen_cfg = {"temperature": temperature}
    if hasattr(m, "generate_content_async"):
        response = await m.generate_content_async(user_message, generation_config=gen_cfg)
    else:
        response = await asyncio.to_thread(
            m.generate_content,
            user_message,
            generation_config=gen_cfg,
        )
    text = _extract_text(response)
    if not text:
        logger.warning("Gemini returned empty text (safety or no candidates).")
    return text, _total_tokens(response)


def strip_markdown_code_fence(text: str) -> str:
    s = text.strip()
    if not s.startswith("```"):
        return s
    lines = s.split("\n")
    if lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def parse_json_loose(text: str) -> dict[str, Any]:
    raw = strip_markdown_code_fence(text)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            return json.loads(match.group())
        raise
