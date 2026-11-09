"""Email delivery worker: `python -m app.worker`. Safe to run several replicas."""

from __future__ import annotations

import logging
import signal
import time

from app.core.logging import configure_logging
from app.db import SessionLocal
from app.services.delivery import process_queue

log = logging.getLogger("app.worker")
_running = True


def _stop(*_):
    global _running
    _running = False
    log.info("Shutdown requested; finishing current batch")


def main(idle_sleep: float = 5.0) -> None:
    configure_logging()
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    log.info("Delivery worker started")
    while _running:
        try:
            with SessionLocal() as db:
                counts = process_queue(db)
            if counts:
                log.info("Batch done: %s", counts)
                continue
        except Exception:
            log.exception("Worker loop error")
        time.sleep(idle_sleep)
    log.info("Delivery worker stopped")


if __name__ == "__main__":
    main()
