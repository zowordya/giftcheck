#!/usr/bin/env python3
"""Main entry point for Claude Gift Link Checker."""

import argparse
import asyncio
import sys
from pathlib import Path

from src.checker import GiftLinkChecker
from src.models import Config
from src.logging_config import get_logger

logger = get_logger(__name__)


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Claude Gift Link Checker - Validate Claude.ai gift links",
    )
    parser.add_argument(
        "--links-file", type=Path, default=Path("links.txt"),
        help="Path to input file with gift links (default: links.txt)",
    )
    parser.add_argument(
        "--headless", action="store_true",
        help="Run browser in headless mode (not recommended for Cloudflare)",
    )
    parser.add_argument(
        "--concurrency", type=int, default=5,
        help="Number of concurrent API workers (default: 5)",
    )
    args = parser.parse_args()

    config = Config(
        links_file=args.links_file,
        browser_headless=args.headless,
        concurrency=args.concurrency,
    )

    checker = GiftLinkChecker(config=config)
    try:
        await checker.run()
    except KeyboardInterrupt:
        logger.warning("Interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(0)
