import re
import json
from collections import Counter
from typing import Dict, Any, List

STOP_WORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", "yours", 
    "yourself", "yourselves", "he", "him", "his", "himself", "she", "her", "hers", 
    "herself", "it", "its", "itself", "they", "them", "their", "theirs", "themselves", 
    "what", "which", "who", "whom", "this", "that", "these", "those", "am", "is", "are", 
    "was", "were", "be", "been", "being", "have", "has", "had", "having", "do", "does", 
    "did", "doing", "a", "an", "the", "and", "but", "if", "or", "because", "as", "until", 
    "while", "of", "at", "by", "for", "with", "about", "against", "between", "into", 
    "through", "during", "before", "after", "above", "below", "to", "from", "up", "down", 
    "in", "out", "on", "off", "over", "under", "again", "further", "then", "once", "here", 
    "there", "when", "where", "why", "how", "all", "any", "both", "each", "few", "more", 
    "most", "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so", 
    "than", "too", "very", "s", "t", "can", "will", "just", "don", "should", "now"
}

TOPIC_KEYWORDS = {
    "AI": ["ai", "artificial intelligence", "machine learning", "llm", "openai", "chatgpt", "gemini", "neural network", "deep learning"],
    "TECHNOLOGY": ["tech", "software", "hardware", "apple", "google", "microsoft", "cybersecurity", "cloud", "saas", "app"],
    "BUSINESS": ["business", "startup", "funding", "revenue", "market", "economy", "investment", "stock", "ceo", "company", "finance"],
    "POLITICS": ["politics", "government", "election", "president", "policy", "law", "senate", "congress", "vote", "political"],
    "BANGLADESH": ["bangladesh", "dhaka", "bd", "bengali", "hasina", "yunus"],
    "JOBS": ["job", "hiring", "career", "salary", "workplace", "remote work", "layoffs", "employment"]
}

TRUSTED_SOURCES = {
    "techcrunch": 1.5,
    "the verge": 1.5,
    "wired": 1.5,
    "bloomberg": 1.5,
    "reuters": 1.5,
    "hacker news": 1.2,
    "y combinator": 1.2
}

def extract_keywords(text: str, top_n: int = 5) -> List[str]:
    text = str(text).lower()
    words = re.findall(r'\b[a-z]{3,}\b', text)
    filtered_words = [w for w in words if w not in STOP_WORDS]
    counts = Counter(filtered_words)
    return [word for word, count in counts.most_common(top_n)]

def classify_topics(text: str) -> List[str]:
    text = str(text).lower()
    detected_topics = set()
    for topic, keywords in TOPIC_KEYWORDS.items():
        for kw in keywords:
            if kw in text:
                detected_topics.add(topic)
                break
    return list(detected_topics)

def get_source_score(source_name: str) -> float:
    if not source_name:
        return 1.0
    source_lower = source_name.lower()
    for trusted, score in TRUSTED_SOURCES.items():
        if trusted in source_lower:
            return score
    return 1.0

def classify_article(title: str, content: str, source_name: str) -> Dict[str, Any]:
    combined_text = f"{title} {content}"
    
    topics = classify_topics(combined_text)
    if not topics:
        topics = ["GLOBAL"]
        
    keywords = extract_keywords(combined_text, top_n=10)
    source_score = get_source_score(source_name)
    
    return {
        "detected_topics": json.dumps(topics),
        "detected_keywords": json.dumps(keywords),
        "language": "en", # Simplified assumption
        "source_score": source_score,
        "processing_status": "classified",
        "summary_status": "pending"
    }
