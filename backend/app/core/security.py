from hashlib import sha256

def make_url_fingerprint(url: str) -> str:
    return sha256(url.strip().lower().encode("utf-8")).hexdigest()

def make_text_fingerprint(text: str) -> str:
    normalized = " ".join(text.lower().split())
    return sha256(normalized.encode("utf-8")).hexdigest()
