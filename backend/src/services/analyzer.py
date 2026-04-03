import asyncio
import json
import logging
import re
from collections import Counter

from groq import Groq, RateLimitError, APIStatusError
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.core.config import settings

logger = logging.getLogger(__name__)

client     = Groq(api_key=settings.groq_api_key)
MODEL_NAME = "llama-3.3-70b-versatile"

# ---------------------------------------------------------------------------
# Constants & Prompts
# ---------------------------------------------------------------------------

_EMPTY_RESULT = {
    "summary": "",
    "entities": {}, # <-- Now dynamic!
    "sentiment": "Neutral",
}

_VALID_SENTIMENTS = {"Positive", "Neutral", "Negative"}

_SYSTEM_PROMPT = """
You are an expert document analysis AI.

Your task is to analyze the given document and return a JSON object with EXACTLY this schema:

{
  "summary": "<string: 2-3 sentence factual summary>",
  "entities": {
    "<Dynamic Category 1>": ["item 1", "item 2"],
    "<Dynamic Category 2>": ["item 1", "item 2"],
    "<Dynamic Category 3>": ["item 1", "item 2"]
  },
  "sentiment": "<exactly one of: 'Positive', 'Neutral', 'Negative'>"
}

EXTRACTION RULES — follow strictly:
1. DYNAMIC CATEGORIES: You MUST invent 3 to 6 highly relevant category keys for the "entities" object based on the document type.
   - Resume example: "Skills", "Projects", "Experience", "Education"
   - Invoice example: "Line Items", "Amounts", "Dates", "Vendors"
   - Tech Report example: "Tech Companies", "Technologies", "Key Trends"
2. sentiment: Judge the OVERALL TONE of the document.
3. No hallucination: Only extract entities EXPLICITLY present in the text.
4. Output MUST be valid JSON.
""".strip()

_CONSOLIDATION_PROMPT = """
You are a document summarisation assistant.
Below are summaries of individual sections of a longer document.
Write a single, coherent 2–3 sentence summary that captures the overall purpose and key details of the ENTIRE document.
Return ONLY the summary string — no JSON, no labels, no preamble.
""".strip()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).strip()

def _dedup_entities(items: list[str]) -> list[str]:
    seen: dict[str, str] = {}
    for item in items:
        norm = _normalise(item)
        key  = norm.lower()
        if key not in seen or len(norm) > len(seen[key]):
            seen[key] = norm
    return sorted(seen.values())

def _merge_results(results: list[dict]) -> dict:
    merged = {
        "summary": "",
        "entities": {},
        "sentiment": "Neutral",
    }
    summary_parts  = []
    sentiment_votes = []

    for res in results:
        # Dynamically merge all categories
        res_entities = res.get("entities", {})
        if isinstance(res_entities, dict):
            for category, items in res_entities.items():
                # Title-case the category (e.g., "skills" and "Skills" become one)
                clean_category = category.strip().title()
                
                if clean_category not in merged["entities"]:
                    merged["entities"][clean_category] = []
                
                if isinstance(items, list):
                    merged["entities"][clean_category].extend(items)
                elif isinstance(items, str):
                    merged["entities"][clean_category].append(items)

        if res.get("summary"):
            summary_parts.append(res["summary"])
        sentiment_votes.append(res.get("sentiment", "Neutral"))

    # Deduplicate inside every dynamic category
    for key in merged["entities"]:
        merged["entities"][key] = _dedup_entities(merged["entities"][key])

    # Sentiment voting
    if sentiment_votes:
        vote_counts = Counter(sentiment_votes)
        top_count   = vote_counts.most_common(1)[0][1]
        top_sentiments = [s for s, c in vote_counts.items() if c == top_count]
        if len(top_sentiments) == 1:
            merged["sentiment"] = top_sentiments[0]
        elif "Neutral" in top_sentiments:
            merged["sentiment"] = "Neutral"
        else:
            merged["sentiment"] = top_sentiments[0]

    merged["_summary_parts"] = summary_parts
    return merged


async def _call_groq_with_retry(messages: list[dict], max_retries: int = 3, initial_delay: float = 1.0) -> str:
    delay = initial_delay
    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                messages=messages,
                model=MODEL_NAME,
                temperature=0.05,
                max_tokens=1024,
                response_format={"type": "json_object"},
            )
            return response.choices[0].message.content
        except RateLimitError:
            if attempt == max_retries: raise
            await asyncio.sleep(delay)
            delay *= 2
        except APIStatusError as e:
            if e.status_code >= 500 and attempt < max_retries:
                await asyncio.sleep(delay)
                delay *= 2
            else:
                raise
    raise RuntimeError("Groq API call failed after all retries.")

async def _analyse_chunk(chunk: str, chunk_label: str = "") -> dict:
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user",   "content": f"Document text:\n\n{chunk}"},
    ]
    try:
        raw = await _call_groq_with_retry(messages)
        result = json.loads(raw)

        sentiment = str(result.get("sentiment", "Neutral")).capitalize()
        if sentiment not in _VALID_SENTIMENTS:
            sentiment = "Neutral"
        result["sentiment"] = sentiment

        # Bulletproof Entity parsing
        entities = result.get("entities", {})
        if not isinstance(entities, dict):
            entities = {}
            
        clean_entities = {}
        for k, v in entities.items():
            if isinstance(v, list):
                clean_entities[k] = [str(item) for item in v]
            elif isinstance(v, str):
                clean_entities[k] = [v] # Catch string errors
        result["entities"] = clean_entities

        if not isinstance(result.get("summary"), str):
            result["summary"] = ""

        return result
    except Exception as e:
        logger.error(f"[{chunk_label}] LLM call failed: {e}")
        return dict(_EMPTY_RESULT)

async def _consolidate_summaries(summary_parts: list[str]) -> str:
    if len(summary_parts) == 1: return summary_parts[0]
    joined = "\n\n".join(f"Section {i+1}: {s}" for i, s in enumerate(summary_parts))
    messages = [
        {"role": "system", "content": _CONSOLIDATION_PROMPT},
        {"role": "user",   "content": joined},
    ]
    try:
        response = client.chat.completions.create(
            messages=messages, model=MODEL_NAME, temperature=0.1, max_tokens=300,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return " ".join(summary_parts)

async def analyse_document_text(text: str) -> dict:
    if not text or not text.strip():
        raise ValueError("No text provided for analysis.")

    splitter = RecursiveCharacterTextSplitter(chunk_size=15_000, chunk_overlap=1_000)
    chunks = splitter.split_text(text)

    all_results: list[dict] = []
    batch_size = 3

    for batch_start in range(0, len(chunks), batch_size):
        batch = chunks[batch_start: batch_start + batch_size]
        labels = [f"chunk {batch_start + i + 1}/{len(chunks)}" for i in range(len(batch))]
        tasks   = [_analyse_chunk(chunk, label) for chunk, label in zip(batch, labels)]
        results = await asyncio.gather(*tasks)
        all_results.extend(results)
        if batch_start + batch_size < len(chunks):
            await asyncio.sleep(0.5)

    if len(chunks) == 1:
        return all_results[0]

    merged = _merge_results(all_results)
    summary_parts = merged.pop("_summary_parts", [])
    if summary_parts:
        merged["summary"] = await _consolidate_summaries(summary_parts)

    return merged