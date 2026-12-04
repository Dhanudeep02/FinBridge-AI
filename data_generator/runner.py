"""CLI runner streaming synthetic events to FinBridge AI with safe stop handling."""

import argparse
import logging
import os
import signal
import threading
from typing import Callable
from uuid import UUID

import httpx

from data_generator.config import GeneratorConfig
from data_generator.generator import SyntheticEventGenerator

logger = logging.getLogger("finbridge.data_generator")


def run_generator_loop(
    config: GeneratorConfig,
    *,
    access_token: str,
    stop_event: threading.Event,
    transport: httpx.BaseTransport | None = None,
    on_event_sent: Callable[[dict, int], None] | None = None,
) -> int:
    """Continuously emit synthetic events until max_events is reached or stop_event is set."""
    generator = SyntheticEventGenerator(config)
    sent_count = 0
    ingest_url = f"{config.api_base_url.rstrip('/')}/events/ingest"

    with httpx.Client(timeout=10.0, transport=transport) as client:
        while not stop_event.is_set():
            if config.max_events is not None and sent_count >= config.max_events:
                break

            payload = generator.next_event()
            try:
                response = client.post(
                    ingest_url,
                    json=payload,
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                sent_count += 1
                if on_event_sent is not None:
                    on_event_sent(payload, response.status_code)
                logger.info(
                    "Sent synthetic event_id=%s type=%s status=%s",
                    payload["event_id"],
                    payload["event_type"],
                    response.status_code,
                )
            except httpx.HTTPError as exc:
                logger.warning("Failed to deliver synthetic event: %s", type(exc).__name__)

            if config.max_events is not None and sent_count >= config.max_events:
                break

            # Interruptible sleep allows immediate safe shutdown on Ctrl+C / SIGTERM.
            if stop_event.wait(timeout=max(0.05, config.interval_seconds)):
                break

    return sent_count


def main() -> None:
    """CLI entrypoint for continuous synthetic financial event streaming."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description="FinBridge AI Synthetic Event Generator")
    parser.add_argument("--api-url", default=os.getenv("FINBRIDGE_API_URL", "http://127.0.0.1:8081/api/v1"))
    parser.add_argument("--user-id", required=True, help="Target user UUID")
    parser.add_argument("--org-id", default=None, help="Optional organization UUID")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between events")
    parser.add_argument("--max-events", type=int, default=None, help="Stop after N events")
    parser.add_argument("--token", default=os.getenv("FINBRIDGE_ACCESS_TOKEN", ""), help="Bearer JWT token")
    args = parser.parse_args()

    if not args.token:
        raise SystemExit("Provide --token or set FINBRIDGE_ACCESS_TOKEN environment variable.")

    stop_event = threading.Event()

    def _handle_signal(_signum: int, _frame: object) -> None:
        logger.info("Stop signal received; shutting down synthetic generator safely.")
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    cfg = GeneratorConfig(
        user_id=UUID(args.user_id),
        organization_id=UUID(args.org_id) if args.org_id else None,
        api_base_url=args.api_url,
        interval_seconds=args.interval,
        max_events=args.max_events,
    )
    total = run_generator_loop(cfg, access_token=args.token, stop_event=stop_event)
    logger.info("Synthetic generator stopped cleanly after %d event(s).", total)


if __name__ == "__main__":
    main()

