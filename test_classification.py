import sys
import os

# Add backend to sys.path
sys.path.append(os.path.abspath("backend"))

from app.services.classification import classify_article

title = "Apple announces new AI features in iOS 18"
content = "Apple has officially announced its integration of artificial intelligence across iOS 18, bringing powerful new LLMs directly to the iPhone to compete with Google and OpenAI."
source = "TechCrunch"

result = classify_article(title, content, source)

print("Title:", title)
print("Source:", source)
print("Classification Result:")
for k, v in result.items():
    print(f"  {k}: {v}")
