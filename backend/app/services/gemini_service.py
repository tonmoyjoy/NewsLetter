import json
from typing import Any, Dict, List
import google.generativeai as genai

from app.core.config import settings

if settings.GEMINI_API_KEY:
    genai.configure(api_key=settings.GEMINI_API_KEY)

def _model():
    if not settings.GEMINI_API_KEY:
        return None
    return genai.GenerativeModel(settings.GEMINI_MODEL)

def summarize_article(title: str, content: str, source_name: str, category: str) -> Dict[str, Any]:
    model = _model()
    if model is None:
        return {
            "summary": f"{title[:140]}",
            "insight": "Configure GEMINI_API_KEY to generate editorial summaries and insights.",
            "headline": title,
            "category": category,
            "score": 5.0,
            "subject_hint": f"Today’s {category.title()} briefing",
        }

    prompt = f"""
You are a senior newsletter editor.

Rewrite this article into a polished, original newsletter item.

Return ONLY valid JSON with these keys:
- headline: short, strong headline
- summary: 2-3 sentence original summary
- insight: 1-2 sentence editorial insight about why it matters
- category: one of [AI, GLOBAL, BD, JOBS]
- score: number from 1 to 10
- subject_hint: a short phrase suitable for a newsletter subject line

Rules:
- Do not copy the source text.
- Keep attribution out of the summary, but preserve the source separately.
- Make it feel human and editorial.
- Avoid hype and fluff.
- Use clear, concise language.

SOURCE:
{source_name}

CATEGORY:
{category}

TITLE:
{title}

CONTENT:
{content[:6000]}
"""
    response = model.generate_content(prompt)
    text = (response.text or "").strip().replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(text)
    except Exception:
        return {
            "summary": text[:500],
            "insight": "Gemini returned a non-JSON response. Review the prompt if this happens often.",
            "headline": title,
            "category": category,
            "score": 5.0,
            "subject_hint": f"{category} update",
        }

def generate_subject_lines(title: str, issue_type: str, items: List[Dict[str, Any]]) -> List[str]:
    model = _model()
    fallback = [
        f"{issue_type.title()} Brief: {title}",
        f"Top {issue_type.title()} stories you should not miss",
    ]
    if model is None:
        return fallback

    compact = "\n".join([f"- {item.get('headline') or item.get('title')}" for item in items[:6]])
    prompt = f"""
Create 3 concise newsletter subject lines for a {issue_type} newsletter.

Theme: {title}

Top items:
{compact}

Rules:
- 45 characters or less if possible
- editorial, not spammy
- no emojis unless very tasteful
Return JSON array of strings only.
"""
    response = model.generate_content(prompt)
    text = (response.text or "").strip().replace("```json", "").replace("```", "").strip()
    try:
        lines = json.loads(text)
        return [str(x) for x in lines][:3]
    except Exception:
        return fallback

def generate_intro(issue_type: str, items: List[Dict[str, Any]], audience_hint: str = "students, job seekers, and tech leaders") -> str:
    model = _model()
    if model is None:
        return f"Here is your {issue_type} briefing, curated for {audience_hint}."

    compact = "\n".join([f"- {item.get('headline') or item.get('title')}: {item.get('insight')}" for item in items[:6]])
    prompt = f"""
Write a warm but concise newsletter intro for {issue_type}.
Audience: {audience_hint}

Stories:
{compact}

Keep it 2-4 sentences.
"""
    response = model.generate_content(prompt)
    return (response.text or "").strip()

def embed_text(text: str) -> List[float]:
    if not settings.GEMINI_API_KEY:
        vec = [0.0] * 32
        for i, ch in enumerate(text.lower()[:1024]):
            vec[i % 32] += (ord(ch) % 31) / 31.0
        return vec

    result = genai.embed_content(
        model=settings.GEMINI_EMBEDDING_MODEL,
        content=text,
    )
    emb = result.get("embedding", [])
    return [float(x) for x in emb]
