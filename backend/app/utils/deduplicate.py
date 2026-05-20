from difflib import SequenceMatcher
from app.core.security import make_url_fingerprint, make_text_fingerprint

def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()

def is_duplicate(existing_items, title: str, url: str, threshold: float = 0.84) -> bool:
    url_hash = make_url_fingerprint(url)
    title_hash = make_text_fingerprint(title)

    for item in existing_items:
        if make_url_fingerprint(item.url) == url_hash:
            return True
        if make_text_fingerprint(item.title) == title_hash:
            return True
        if title_similarity(item.title, title) >= threshold:
            return True
    return False
