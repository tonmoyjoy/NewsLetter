"""Operator commands: `python -m app.cli <command>`.

hash-password          prompt for a password, print ADMIN_PASSWORD_HASH for .env
gen-secret             print a random SECRET_KEY
ingest                 fetch + process articles now
build <edition>        build today's issue (premium_daily | free_weekly)
send <issue_id>        enqueue an issue for delivery
"""

from __future__ import annotations

import getpass
import json
import secrets
import sys

from app.core.logging import configure_logging
from app.core.security import hash_password


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    cmd, *rest = argv
    if cmd == "hash-password":
        pw = getpass.getpass("Admin password (min 12 chars): ")
        if len(pw) < 12:
            print("Too short.", file=sys.stderr)
            return 1
        if pw != getpass.getpass("Repeat: "):
            print("Passwords differ.", file=sys.stderr)
            return 1
        # Single quotes stop Docker Compose / shells from expanding the `$` in bcrypt hashes.
        print(f"ADMIN_PASSWORD_HASH='{hash_password(pw)}'")
        return 0
    if cmd == "gen-secret":
        print(secrets.token_urlsafe(48))
        return 0

    configure_logging()
    from app.db import SessionLocal
    from app.models import Newsletter
    from app.services import ingest, issues

    with SessionLocal() as db:
        if cmd == "ingest":
            print(json.dumps(ingest.run_pipeline(db), indent=2, default=str))
        elif cmd == "build" and rest:
            issue = issues.build_issue(db, rest[0])
            print(f"Issue {issue.id}: {issue.subject}")
        elif cmd == "send" and rest:
            issue = db.get(Newsletter, int(rest[0]))
            if not issue:
                print("No such issue", file=sys.stderr)
                return 1
            print(f"Enqueued {issues.enqueue(db, issue)} deliveries")
        else:
            print(__doc__)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
