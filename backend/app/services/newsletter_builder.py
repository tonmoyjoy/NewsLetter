from __future__ import annotations

from datetime import datetime
from html import escape
from urllib.parse import quote
from app.core.config import settings

def build_newsletter_html(title: str, intro: str, articles, issue_type: str, subscriber_email: str, newsletter_id: int, subscriber_id: int, premium: bool) -> str:
    email_q = quote(subscriber_email)
    open_pixel = f"{settings.APP_BASE_URL}/t/open/{newsletter_id}.png?email={email_q}"
    body = [f"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{escape(title)}</title>
</head>
<body style="margin:0;background:#f6f7fb;font-family:Inter,Arial,sans-serif;color:#111;">
  <div style="max-width:680px;margin:0 auto;padding:32px 20px;">
    <div style="background:linear-gradient(135deg,#0f172a,#1d4ed8);color:#fff;border-radius:24px;padding:28px 24px;margin-bottom:20px;">
      <div style="font-size:13px;opacity:0.85;text-transform:uppercase;letter-spacing:.14em;">AI Newsletter Platform</div>
      <h1 style="margin:10px 0 0;font-size:30px;line-height:1.15;">{escape(title)}</h1>
      <p style="margin:12px 0 0;opacity:0.92;">{escape(issue_type.title())} edition • {datetime.utcnow().strftime('%d %b %Y')}</p>
    </div>

    <div style="background:#fff;border:1px solid #e5e7eb;border-radius:20px;padding:22px 20px;margin-bottom:18px;">
      <p style="margin:0;font-size:16px;line-height:1.7;color:#374151;">{escape(intro)}</p>
    </div>
"""]

    if premium:
        body.append("""
    <div style="background:#111827;color:#fff;border-radius:20px;padding:16px 20px;margin-bottom:18px;">
      <strong>Premium signal:</strong> This issue includes a higher-priority selection and deeper editorial framing for premium readers.
    </div>
""")

    for idx, article in enumerate(articles, start=1):
        read_url = f"{settings.APP_BASE_URL}/t/click?url={quote(article.url, safe='')}&newsletter_id={newsletter_id}&email={email_q}"
        body.append(f"""
    <div style="background:#fff;border:1px solid #e5e7eb;border-radius:20px;padding:22px 20px;margin-bottom:16px;box-shadow:0 4px 16px rgba(15,23,42,.04);">
      <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.12em;color:#2563eb;margin-bottom:10px;">{escape(article.category)}</div>
      <h2 style="margin:0 0 10px;font-size:21px;line-height:1.35;">{escape(article.headline or article.title)}</h2>
      <p style="margin:0 0 12px;line-height:1.7;color:#374151;">{escape(article.summary or '')}</p>
      <p style="margin:0 0 14px;line-height:1.7;color:#111827;"><strong>Why it matters:</strong> {escape(article.insight or '')}</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;">
        <a href="{read_url}" style="display:inline-block;background:#111827;color:#fff;text-decoration:none;padding:10px 14px;border-radius:999px;font-size:14px;">Read source</a>
        <span style="font-size:13px;color:#6b7280;">Source: {escape(article.source_name)}</span>
      </div>
    </div>
""")

    body.append(f"""
    <div style="background:#eef2ff;border:1px solid #c7d2fe;border-radius:20px;padding:18px 20px;margin-top:20px;">
      <p style="margin:0 0 8px;font-weight:700;">Sponsor slot</p>
      <p style="margin:0;line-height:1.65;color:#3730a3;">
        This block is ready for a sponsor or affiliate placement.
      </p>
    </div>

    <img src="{open_pixel}" width="1" height="1" alt="" style="display:block;border:0;outline:none;margin-top:12px;"/>

    <p style="font-size:12px;color:#9ca3af;line-height:1.6;margin-top:16px;">
      You are receiving this because you subscribed with {escape(subscriber_email)}.
    </p>
  </div>
</body>
</html>
""")
    return "".join(body)

def build_newsletter_text(title: str, intro: str, articles, issue_type: str) -> str:
    lines = [title, "", intro, ""]
    for article in articles:
        lines.extend([
            f"[{article.category}] {article.headline or article.title}",
            article.summary or "",
            f"Why it matters: {article.insight or ''}",
            f"Source: {article.source_name}",
            f"URL: {article.url}",
            "",
        ])
    return "\n".join(lines)
