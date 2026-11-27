"""Note & CSV importer with optional Gemini API flashcard generation."""

import csv
import io
import json
from typing import Any, Dict, List

import streamlit as st


def parse_delimited_text(raw_text: str, track: str, card_type: str = "flashcard") -> List[Dict[str, Any]]:
    """
    Parse lines formatted as:
      Question | Answer
      Question | Answer | Explanation
    """
    cards: List[Dict[str, Any]] = []
    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 2 and parts[0] and parts[1]:
            cards.append({
                "track": track,
                "card_type": card_type,
                "prompt": parts[0],
                "answer": parts[1],
                "explanation": parts[2] if len(parts) > 2 else "",
                "tags": "imported",
            })
    return cards


def parse_csv_upload(file_bytes: bytes, default_track: str) -> List[Dict[str, Any]]:
    """Parse CSV with columns: prompt, answer, [explanation], [track], [card_type]."""
    text = file_bytes.decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(text))
    cards: List[Dict[str, Any]] = []
    for row in reader:
        prompt = (row.get("prompt") or row.get("question") or "").strip()
        answer = (row.get("answer") or "").strip()
        if not prompt or not answer:
            continue
        cards.append({
            "track": (row.get("track") or default_track).strip(),
            "card_type": (row.get("card_type") or "flashcard").strip().lower(),
            "prompt": prompt,
            "answer": answer,
            "explanation": (row.get("explanation") or "").strip(),
            "tags": (row.get("tags") or "csv-import").strip(),
        })
    return cards


def generate_cards_with_gemini(notes: str, track: str, count: int = 5) -> List[Dict[str, Any]]:
    """Use Gemini API (if GEMINI_API_KEY is set in st.secrets) to extract flashcards from notes."""
    api_key = ""
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass

    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured in .streamlit/secrets.toml.")

    from google import genai
    client = genai.Client(api_key=api_key)
    prompt = f"""
    Extract {count} high-yield intermediate cybersecurity flashcards from the notes below.
    Return ONLY a JSON array of objects with keys: "prompt", "answer", "explanation".
    Notes:
    {notes[:6000]}
    """
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    raw = resp.text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    items = json.loads(raw.strip())
    return [
        {
            "track": track,
            "card_type": "flashcard",
            "prompt": item["prompt"],
            "answer": item["answer"],
            "explanation": item.get("explanation", ""),
            "tags": "ai-generated",
        }
        for item in items
        if item.get("prompt") and item.get("answer")
    ]
