"""Extract structured bid listings from raw page text using Azure OpenAI."""

import json
import logging
import os
import re

from dotenv import load_dotenv
from openai import AzureOpenAI

logger = logging.getLogger(__name__)

load_dotenv()

SYSTEM_PROMPT = (
    "Extract government procurement/bid listings from this page text. "
    'Respond ONLY with a JSON array: [{"title", "agency", "due_date" '
    '(ISO 8601 or null), "url" (or null), "description" (one sentence)}]. '
    "No markdown fences, no commentary. If no listings, return []."
)

# Keep prompts within a safe context window for typical deployments.
MAX_INPUT_CHARS = 60_000

_client = None


def _get_client() -> AzureOpenAI:
    global _client
    if _client is None:
        _client = AzureOpenAI(
            azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
            api_key=os.environ["AZURE_OPENAI_API_KEY"],
            api_version=os.environ["AZURE_OPENAI_API_VERSION"],
        )
    return _client


def _strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def extract_listings(site_name: str, raw_text: str) -> list:
    """Send one site's raw text to the model and return a list of listing dicts."""
    if not raw_text or not raw_text.strip():
        return []

    deployment = os.environ["AZURE_OPENAI_DEPLOYMENT"]

    try:
        response = _get_client().chat.completions.create(
            model=deployment,
            temperature=0,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"Page text from {site_name}:\n\n"
                        f"{raw_text[:MAX_INPUT_CHARS]}"
                    ),
                },
            ],
        )
        content = response.choices[0].message.content or ""
    except Exception:
        logger.exception("Azure OpenAI request failed for %s", site_name)
        return []

    try:
        listings = json.loads(_strip_fences(content))
    except json.JSONDecodeError:
        logger.error(
            "Could not parse model output for %s: %.300s", site_name, content
        )
        return []

    if not isinstance(listings, list):
        logger.error("Model returned non-list for %s: %.300s", site_name, content)
        return []

    cleaned = []
    for item in listings:
        if not isinstance(item, dict) or not item.get("title"):
            continue
        cleaned.append(
            {
                "title": str(item.get("title", "")).strip(),
                "agency": str(item.get("agency") or site_name).strip(),
                "due_date": item.get("due_date"),
                "url": item.get("url"),
                "description": str(item.get("description") or "").strip(),
            }
        )
    return cleaned


def extract_all(scraped: dict) -> dict:
    """Run extraction for every site. Returns {site_name: [listing, ...]}."""
    return {name: extract_listings(name, text) for name, text in scraped.items()}
