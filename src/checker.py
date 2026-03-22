"""Main gift link checker orchestrator."""

import asyncio
import re
from pathlib import Path

from src.models import Config, ValidationResults, LinkStatus
from src.botasaurus_validator import BotasaurusValidator
from src.result_writer import ResultWriter
from src.logging_config import get_logger

logger = get_logger(__name__)


class GiftLinkChecker:
    """Main orchestrator for gift link validation."""

    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.result_writer = ResultWriter(base_dir=Path("valid"))

    async def run(self) -> None:
        """Main entry point — validate links using Botasaurus directly."""
        logger.info("Starting Claude Gift Link Checker")

        # Check if links file exists
        if not self.config.links_file.exists():
            logger.error(f"Links file not found: {self.config.links_file}")
            logger.error("Create links.txt with gift links (one per line)")
            return

        # Read links
        links = self.read_links_file(self.config.links_file)
        if not links:
            logger.warning("No valid links found in file")
            return
        logger.info(f"Found {len(links)} links to validate")

        # Extract codes
        codes = [self.extract_code(link) for link in links]

        # Validate using Botasaurus (bypasses Cloudflare automatically)
        validator = BotasaurusValidator(headless=self.config.browser_headless)
        logger.info(f"Processing {len(codes)} links using Botasaurus...")
        results_list = await validator.validate_codes(codes)

        results = ValidationResults(results=results_list)

        # Log each result
        for i, result in enumerate(results_list, 1):
            self._log_validation_result(result, i, len(results_list))

        # Write valid links organized by tier
        valid_results = results.get_valid()
        if valid_results:
            tier_counts = self.result_writer.write_valid_links_by_tier(valid_results)
            logger.info(f"Wrote {len(valid_results)} valid links organized by tier:")
            for tier_name, count in tier_counts.items():
                logger.info(f"  {tier_name}: {count} link(s) -> valid/{tier_name}/valid.txt")
        else:
            logger.info("No valid links found")

        self._display_statistics(results)
        logger.info("Validation complete!")

    def read_links_file(self, filepath: Path) -> list[str]:
        """Read and parse links from input file, skipping empty lines."""
        links = []
        with filepath.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    links.append(line)
        return links

    def extract_code(self, link: str) -> str:
        """Extract gift code from URL or return raw code."""
        query_match = re.match(
            r"https://claude\.ai/gift/redeem\?code=([a-zA-Z0-9_-]+)", link
        )
        if query_match:
            return query_match.group(1)

        url_match = re.match(r"https://claude\.ai/gift/([a-zA-Z0-9_-]+)", link)
        if url_match:
            return url_match.group(1)

        return link

    def _log_validation_result(self, result, current: int, total: int) -> None:
        progress = f"[{current}/{total}]"
        status_map = {
            LinkStatus.VALID: ("INFO", "VALID"),
            LinkStatus.ALREADY_REDEEMED: ("WARNING", "Already Redeemed"),
            LinkStatus.INVALID: ("WARNING", "Invalid"),
            LinkStatus.CLOUDFLARE_BLOCKED: ("ERROR", "Cloudflare Blocked"),
            LinkStatus.RATE_LIMITED: ("WARNING", "Rate Limited"),
            LinkStatus.ERROR: ("ERROR", f"Error - {result.message}"),
        }
        level, msg = status_map.get(result.status, ("ERROR", "Unknown"))
        log_fn = getattr(logger, level.lower(), logger.info)
        log_fn(f"{progress} {result.code}: {msg}")

    def _display_statistics(self, results: ValidationResults) -> None:
        stats = results.get_statistics()
        logger.info("=" * 50)
        logger.info("Validation Statistics:")
        logger.info(f"  Valid: {stats[LinkStatus.VALID]}")
        logger.info(f"  Already Redeemed: {stats[LinkStatus.ALREADY_REDEEMED]}")
        logger.info(f"  Invalid: {stats[LinkStatus.INVALID]}")
        logger.info(f"  Errors: {stats[LinkStatus.ERROR]}")
        logger.info(f"  Cloudflare Blocked: {stats[LinkStatus.CLOUDFLARE_BLOCKED]}")
        logger.info(f"  Rate Limited: {stats[LinkStatus.RATE_LIMITED]}")
        logger.info(f"  Total: {len(results.results)}")
        logger.info("=" * 50)
