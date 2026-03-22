"""Data models for the Claude gift link checker."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class LinkStatus(Enum):
    """Status of a gift link validation."""
    VALID = "valid"
    ALREADY_REDEEMED = "already_redeemed"
    INVALID = "invalid"
    ERROR = "error"
    CLOUDFLARE_BLOCKED = "cloudflare_blocked"
    RATE_LIMITED = "rate_limited"


@dataclass
class ValidationResult:
    """Result of validating a single gift link."""
    code: str
    status: LinkStatus
    message: str
    timestamp: float
    retry_count: int = 0
    tier: str = ""  # e.g., "pro", "max_x5", "max_x20"
    tier_name: str = ""  # e.g., "Claude Pro", "Claude Max X5"

    def to_full_url(self) -> str:
        return f"https://claude.ai/gift/redeem?code={self.code}"


@dataclass
class ValidationResults:
    """Aggregated results from validating multiple links."""
    results: list[ValidationResult] = field(default_factory=list)

    def get_valid(self) -> list[ValidationResult]:
        return [r for r in self.results if r.status == LinkStatus.VALID]

    def get_by_status(self, status: LinkStatus) -> list[ValidationResult]:
        return [r for r in self.results if r.status == status]

    def get_statistics(self) -> dict[LinkStatus, int]:
        stats = {status: 0 for status in LinkStatus}
        for result in self.results:
            stats[result.status] += 1
        return stats


@dataclass
class Config:
    """Application configuration."""
    links_file: Path = Path("links.txt")

    # Browser settings (only used for initial Cloudflare bypass)
    browser_headless: bool = False

    # Rate limiting
    base_delay: float = 0.4
    max_delay_429: float = 60.0
    max_delay_403: float = 90.0

    # Retry and concurrency
    max_retries: int = 3
    concurrency: int = 5
