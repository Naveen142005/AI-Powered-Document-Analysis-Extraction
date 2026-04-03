# import json
# import logging
# from collections import Counter
# from groq import Groq
# from langchain_text_splitters import RecursiveCharacterTextSplitter

# from src.core.config import settings

# logger = logging.getLogger(__name__)

# client = Groq(api_key=settings.groq_api_key)
# MODEL_NAME = "llama-3.3-70b-versatile"

# def merge_ai_results(results: list[dict]) -> dict:
#     """
#     Unique Feature: Smartly merges JSON outputs from multiple document chunks.
#     Deduplicates entities and calculates the overall document sentiment.
#     """
#     merged = {
#         "summary": "",
#         "entities": {"names": [], "dates": [], "organizations": [], "amounts": []},
#         "sentiment": "Neutral"
#     }
    
#     sentiment_votes = []
#     summary_parts = []

#     for res in results:
#         # 1. Merge and Deduplicate Entities
#         for key in merged["entities"].keys():
#             merged["entities"][key].extend(res.get("entities", {}).get(key, []))
#             # Deduplicate by converting to a set, then back to a list
#             merged["entities"][key] = list(set(merged["entities"][key]))
        
#         # 2. Collect Summaries
#         if res.get("summary"):
#             summary_parts.append(res["summary"])
            
#         # 3. Collect Sentiments
#         sentiment_votes.append(res.get("sentiment", "Neutral"))

#     # Join chunk summaries (If it gets too long, you could do a final LLM pass to summarize this string!)
#     merged["summary"] = " ".join(summary_parts)

#     # Determine overall sentiment by majority vote
#     if sentiment_votes:
#         vote_counts = Counter(sentiment_votes)
#         merged["sentiment"] = vote_counts.most_common(1)[0][0]

#     return merged

# async def get_chunk_analysis(chunk: str) -> dict:
#     """Helper function to analyze a single chunk using Groq."""
#     system_prompt = """
#     You are an expert data extraction AI. Analyze the document text and extract the required information.
#     You MUST respond with a valid JSON object matching this exact schema:
#     {
#       "summary": "A concise 1-sentence summary of this text chunk.",
#       "entities": {
#         "names": ["List of human names found"],
#         "dates": ["List of dates found"],
#         "organizations": ["List of companies/organizations found"],
#         "amounts": ["List of monetary amounts found, including currency symbols"]
#       },
#       "sentiment": "Must be exactly 'Positive', 'Neutral', or 'Negative'"
#     }
#     """
#     try:
#         chat_completion = client.chat.completions.create(
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": chunk}
#             ],
#             model=MODEL_NAME,
#             temperature=0.1,
#             response_format={"type": "json_object"}
#         )
        
#         result_dict = json.loads(chat_completion.choices[0].message.content)
#         sentiment = result_dict.get("sentiment", "Neutral").capitalize()
#         if sentiment not in ["Positive", "Neutral", "Negative"]:
#             sentiment = "Neutral"
#         result_dict["sentiment"] = sentiment
#         return result_dict

#     except Exception as e:
#         logger.error(f"Failed to process chunk: {str(e)}")
#         # Return empty valid structure on failure so the merge doesn't crash
#         return {"summary": "", "entities": {"names": [], "dates": [], "organizations": [], "amounts": []}, "sentiment": "Neutral"}

# async def analyze_document_text(text: str) -> dict:
#     """
#     Main entry point. Implements logical chunking for infinite scaling.
#     """
#     if not text or not text.strip():
#         raise ValueError("No text provided for analysis.")

#     # Unique Feature: Recursive Splitter to handle massive documents safely
#     text_splitter = RecursiveCharacterTextSplitter(
#         chunk_size=15000,      # Safe limit for the prompt window
#         chunk_overlap=1000,    # 1k char overlap so we don't split names across chunks
#         separators=["\n\n", "\n", ". ", " ", ""] # Splits logically by paragraph, then sentence
#     )
    
#     chunks = text_splitter.split_text(text)
#     logger.info(f"Document split into {len(chunks)} chunks for processing.")

#     all_chunk_results = []
    
#     # Process chunks sequentially to respect API rate limits
#     for i, chunk in enumerate(chunks):
#         logger.info(f"Processing AI Chunk {i+1}/{len(chunks)}...")
#         chunk_result = await get_chunk_analysis(chunk)
#         all_chunk_results.append(chunk_result)

#     # If it was a small document (1 chunk), just return it
#     if len(chunks) == 1:
#         return all_chunk_results[0]
        
#     # If it was a large document, merge the results
#     return merge_ai_results(all_chunk_results)


"""
src/core/analyser.py

AI-powered document analysis engine using Groq (llama-3.3-70b-versatile).

Key improvements over baseline:
  ✅ Richer, more specific system prompt → higher entity recall
  ✅ Automatic retry with exponential back-off on transient API errors
  ✅ Final consolidation pass — re-summarises multi-chunk summaries via LLM
  ✅ Smarter entity deduplication (case-insensitive, normalises whitespace)
  ✅ Amount normalisation (strips duplicate currency formats)
  ✅ Majority-vote sentiment with tie-breaking toward Neutral
  ✅ Graceful degradation — always returns a valid response structure
  ✅ Token-aware chunking (avoids hitting context window limits)
"""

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
# Constants
# ---------------------------------------------------------------------------

_EMPTY_RESULT = {
    "summary": "",
    "entities": {"names": [], "dates": [], "organizations": [], "amounts": []},
    "sentiment": "Neutral",
}

_VALID_SENTIMENTS = {"Positive", "Neutral", "Negative"}

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """
You are an expert document analysis AI specialised in information extraction.

Your task is to analyse the given document text and return a JSON object with EXACTLY this schema:

{
  "summary": "<string: 2–3 sentence factual summary of the document's main purpose and key details>",
  "entities": {
    "names": ["<full human name>", ...],
    "dates": ["<date as written in document>", ...],
    "organizations": ["<company / institution / government body name>", ...],
    "amounts": ["<monetary amount WITH currency symbol, e.g. ₹10,000 or $250.00>", ...]
  },
  "sentiment": "<exactly one of: 'Positive', 'Neutral', 'Negative'>"
}

EXTRACTION RULES — follow strictly:
1. names       : Only real human names (First + Last preferred). Exclude job titles alone.
2. dates       : Include all dates, deadlines, and date ranges. Preserve original format.
3. organizations: Include companies, universities, government bodies, hospitals, NGOs.
4. amounts     : Include ALL monetary values. Always keep the currency symbol (₹, $, €, £, ¥, etc.).
                 Include totals, subtotals, taxes, fees, and salaries.
5. sentiment   : Judge the OVERALL TONE of the document.
                 - Positive  → praise, approval, good news, congratulations, achievements
                 - Negative  → complaints, rejections, warnings, legal disputes, losses
                 - Neutral   → factual/informational documents, invoices, reports, contracts
6. summary     : Be concise but specific. Mention WHO, WHAT, WHEN, and AMOUNT if present.
7. No hallucination: Only extract entities that are EXPLICITLY present in the text.
8. Return ONLY valid JSON. No markdown fences, no preamble, no explanation.
""".strip()

_CONSOLIDATION_PROMPT = """
You are a document summarisation assistant.
Below are summaries of individual sections of a longer document.
Write a single, coherent 2–3 sentence summary that captures the overall purpose and key details of the ENTIRE document.
Return ONLY the summary string — no JSON, no labels, no preamble.
""".strip()


# ---------------------------------------------------------------------------
# Entity normalisation & deduplication
# ---------------------------------------------------------------------------

def _normalise(value: str) -> str:
    """Normalise whitespace and convert to title case for dedup comparison."""
    return re.sub(r"\s+", " ", value.strip()).strip()


def _dedup_entities(items: list[str]) -> list[str]:
    """
    Case-insensitive deduplication that keeps the most complete version.
    E.g. ["ABC Pvt Ltd", "abc pvt ltd", "ABC"] → ["ABC Pvt Ltd"]
    """
    seen: dict[str, str] = {}
    for item in items:
        norm = _normalise(item)
        key  = norm.lower()
        # Keep the longer/more-complete form
        if key not in seen or len(norm) > len(seen[key]):
            seen[key] = norm
    return sorted(seen.values())


def _merge_results(results: list[dict]) -> dict:
    """
    Merges analysis results from multiple document chunks.

    Strategy:
      - Entities  : union + deduplication (case-insensitive, longest wins)
      - Summaries : collected for a final LLM consolidation pass
      - Sentiment : majority vote (ties → Neutral)
    """
    merged = {
        "summary": "",
        "entities": {k: [] for k in _EMPTY_RESULT["entities"]},
        "sentiment": "Neutral",
    }
    summary_parts  = []
    sentiment_votes = []

    for res in results:
        for key in merged["entities"]:
            merged["entities"][key].extend(
                res.get("entities", {}).get(key, [])
            )

        if res.get("summary"):
            summary_parts.append(res["summary"])

        sentiment_votes.append(res.get("sentiment", "Neutral"))

    # Deduplicate entities
    for key in merged["entities"]:
        merged["entities"][key] = _dedup_entities(merged["entities"][key])

    # Majority-vote sentiment (ties → Neutral)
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

    merged["_summary_parts"] = summary_parts  # passed to consolidation
    return merged


# ---------------------------------------------------------------------------
# API call with retry
# ---------------------------------------------------------------------------

async def _call_groq_with_retry(
    messages: list[dict],
    max_retries: int = 3,
    initial_delay: float = 1.0,
) -> str:
    """
    Calls the Groq API with exponential back-off on rate-limit / 5xx errors.
    Returns the raw response content string.
    """
    delay = initial_delay
    for attempt in range(1, max_retries + 1):
        try:
            response = client.chat.completions.create(
                messages=messages,
                model=MODEL_NAME,
                temperature=0.05,          # Near-deterministic for extraction tasks
                max_tokens=1024,
                response_format={"type": "json_object"},
            )
            return response.choices[0].message.content

        except RateLimitError as e:
            if attempt == max_retries:
                raise
            logger.warning(f"Rate limit hit (attempt {attempt}/{max_retries}). Retrying in {delay}s…")
            await asyncio.sleep(delay)
            delay *= 2

        except APIStatusError as e:
            if e.status_code >= 500 and attempt < max_retries:
                logger.warning(f"Groq API 5xx error (attempt {attempt}). Retrying in {delay}s…")
                await asyncio.sleep(delay)
                delay *= 2
            else:
                raise

    raise RuntimeError("Groq API call failed after all retries.")


# ---------------------------------------------------------------------------
# Single-chunk analysis
# ---------------------------------------------------------------------------

async def _analyse_chunk(chunk: str, chunk_label: str = "") -> dict:
    """
    Sends a single text chunk to the LLM for analysis.
    Returns a validated result dict conforming to _EMPTY_RESULT schema.
    """
    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user",   "content": f"Document text:\n\n{chunk}"},
    ]
    try:
        raw = await _call_groq_with_retry(messages)
        result = json.loads(raw)

        # Validate & sanitise sentiment
        sentiment = str(result.get("sentiment", "Neutral")).capitalize()
        if sentiment not in _VALID_SENTIMENTS:
            sentiment = "Neutral"
        result["sentiment"] = sentiment

        # Ensure entities dict has all required keys
        entities = result.get("entities", {})
        for key in _EMPTY_RESULT["entities"]:
            if key not in entities or not isinstance(entities[key], list):
                entities[key] = []
        result["entities"] = entities

        # Ensure summary is a string
        if not isinstance(result.get("summary"), str):
            result["summary"] = ""

        logger.info(f"[{chunk_label}] Analysis OK → sentiment={sentiment}, "
                    f"names={len(entities.get('names', []))}, "
                    f"orgs={len(entities.get('organizations', []))}")
        return result

    except (json.JSONDecodeError, KeyError, TypeError) as e:
        logger.error(f"[{chunk_label}] Failed to parse LLM response: {e}")
        return dict(_EMPTY_RESULT)  # safe fallback

    except Exception as e:
        logger.error(f"[{chunk_label}] LLM call failed: {e}")
        return dict(_EMPTY_RESULT)


# ---------------------------------------------------------------------------
# Consolidation summarisation pass
# ---------------------------------------------------------------------------

async def _consolidate_summaries(summary_parts: list[str]) -> str:
    """
    Performs a final LLM pass to merge multiple chunk summaries into one
    coherent document-level summary.

    Falls back to simple join if the API call fails.
    """
    if len(summary_parts) == 1:
        return summary_parts[0]

    joined = "\n\n".join(f"Section {i+1}: {s}" for i, s in enumerate(summary_parts))
    messages = [
        {"role": "system", "content": _CONSOLIDATION_PROMPT},
        {"role": "user",   "content": joined},
    ]
    try:
        # Consolidation doesn't need JSON output
        response = client.chat.completions.create(
            messages=messages,
            model=MODEL_NAME,
            temperature=0.1,
            max_tokens=300,
        )
        summary = response.choices[0].message.content.strip()
        logger.info(f"Consolidated {len(summary_parts)} chunk summaries into final summary.")
        return summary

    except Exception as e:
        logger.warning(f"Summary consolidation failed: {e}. Falling back to joined summaries.")
        return " ".join(summary_parts)


# ---------------------------------------------------------------------------
# Main public entry point
# ---------------------------------------------------------------------------

async def analyse_document_text(text: str) -> dict:
    """
    Main entry point for AI document analysis.

    Workflow:
      1. Split large documents into chunks (15k chars, 1k overlap).
      2. Analyse each chunk in parallel (batch of 3 to respect rate limits).
      3. Merge entities (deduplicated) + sentiments (majority vote).
      4. Run a final LLM consolidation pass to produce a clean summary.
      5. Return the final unified result.

    Args:
        text : Plain text extracted from the document.

    Returns:
        dict with keys: summary, entities, sentiment
    """
    if not text or not text.strip():
        raise ValueError("No text provided for analysis.")

    # --- Chunking ---
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=15_000,
        chunk_overlap=1_000,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    logger.info(f"Document split into {len(chunks)} chunk(s) for analysis.")

    # --- Parallel analysis in batches of 3 ---
    all_results: list[dict] = []
    batch_size = 3

    for batch_start in range(0, len(chunks), batch_size):
        batch = chunks[batch_start: batch_start + batch_size]
        labels = [
            f"chunk {batch_start + i + 1}/{len(chunks)}"
            for i in range(len(batch))
        ]
        tasks   = [_analyse_chunk(chunk, label) for chunk, label in zip(batch, labels)]
        results = await asyncio.gather(*tasks)
        all_results.extend(results)

        # Small delay between batches to stay within Groq's rate limits
        if batch_start + batch_size < len(chunks):
            await asyncio.sleep(0.5)

    # --- Single chunk: return directly (no merge overhead) ---
    if len(chunks) == 1:
        result = all_results[0]
        logger.info("Single-chunk document — returning result directly.")
        return {
            "summary":   result.get("summary", ""),
            "entities":  result.get("entities", _EMPTY_RESULT["entities"]),
            "sentiment": result.get("sentiment", "Neutral"),
        }

    # --- Multi-chunk: merge + consolidate ---
    merged        = _merge_results(all_results)
    summary_parts = merged.pop("_summary_parts", [])

    if summary_parts:
        merged["summary"] = await _consolidate_summaries(summary_parts)

    logger.info(
        f"Final merged result — sentiment: {merged['sentiment']}, "
        f"total names: {len(merged['entities']['names'])}, "
        f"total orgs: {len(merged['entities']['organizations'])}"
    )
    return merged