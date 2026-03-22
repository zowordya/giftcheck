"""Gift link validation using Botasaurus for Cloudflare bypass."""

import time
import json
from concurrent.futures import ThreadPoolExecutor
import asyncio

from botasaurus.browser import browser, Driver
from src.models import LinkStatus, ValidationResult
from src.logging_config import get_logger

logger = get_logger(__name__)


class BotasaurusValidator:
    """Validates gift links using Botasaurus browser to bypass Cloudflare."""
    
    def __init__(self, headless: bool = False):
        self.headless = headless
    
    async def validate_codes(self, codes: list[str]) -> list[ValidationResult]:
        """Validate multiple gift codes using Botasaurus.
        
        Args:
            codes: List of gift codes to validate
            
        Returns:
            List of ValidationResult objects
        """
        # Run in thread pool to avoid blocking event loop
        loop = asyncio.get_running_loop()
        with ThreadPoolExecutor(max_workers=1) as pool:
            return await loop.run_in_executor(pool, self._validate_sync, codes)
    
    def _validate_sync(self, codes: list[str]) -> list[ValidationResult]:
        """Synchronous validation using Botasaurus."""
        headless = self.headless
        
        @browser(
            headless=headless,
            reuse_driver=True,
            wait_for_complete_page_load=False,
            block_images=True,
        )
        def _validate(driver: Driver, code: str):
            url = f"https://claude.ai/api/billing/gift/validate?code={code}"
            
            try:
                # If browser is newly opened, first visit claude.ai to bypass Cloudflare
                if driver.config.is_new:
                    logger.info("First request - visiting claude.ai to bypass Cloudflare...")
                    driver.google_get("https://claude.ai", bypass_cloudflare=True)
                    driver.sleep(10)  # Wait longer for Cloudflare to complete
                
                # Add a small delay between requests to avoid rate limiting
                driver.sleep(2)
                
                # Now use the browser's fetch API to make the API request
                response = driver.requests.get(url)
                
                if response.status_code == 404:
                    logger.info(f"Got 404 for {code} - link is invalid or expired")
                    return {
                        "code": code,
                        "status": LinkStatus.INVALID.value,
                        "message": "404 Not Found - Invalid or expired code",
                        "timestamp": time.time()
                    }
                
                if response.status_code == 403:
                    logger.warning(f"Got 403 for {code}, still blocked by Cloudflare")
                    return {
                        "code": code,
                        "status": LinkStatus.CLOUDFLARE_BLOCKED.value,
                        "message": "403 Forbidden",
                        "timestamp": time.time()
                    }
                
                response.raise_for_status()
                html = response.text
                
                # Try to parse as JSON
                try:
                    data = json.loads(html)
                    
                    # Log full response for debugging
                    logger.debug(f"API response for {code}: {data}")
                    
                    status = self._classify_from_json(data)
                    
                    # Create detailed message from API response
                    if status == LinkStatus.VALID:
                        tier_name = data.get("tier_name", "Unknown")
                        duration = data.get("duration_months", "?")
                        from_name = data.get("from_name", "Unknown")
                        expires_at = data.get("expires_at", "Unknown")
                        message = f"{tier_name} - {duration} month(s) from {from_name}, expires: {expires_at}"
                    elif status == LinkStatus.ALREADY_REDEEMED:
                        message = "Gift already redeemed"
                    elif status == LinkStatus.ERROR:
                        # Show detailed error from API
                        error_msg = data.get("error", "Unknown error")
                        message = f"Error: {error_msg}"
                    elif status == LinkStatus.INVALID:
                        # Check if there's additional info
                        error_msg = data.get("error", "Invalid gift code")
                        message = f"Invalid: {error_msg}"
                    else:
                        message = f"Status: {status.value}"
                        
                except (json.JSONDecodeError, ValueError):
                    # Fallback to text-based detection
                    data = {}
                    status = self._classify_from_text(html)
                    message = html[:200]

                logger.info(f"Validated {code}: {status.value}")

                return {
                    "code": code,
                    "status": status.value,
                    "message": message,
                    "timestamp": time.time(),
                    "tier": data.get("tier", ""),
                    "tier_name": data.get("tier_name", "")
                }
            except Exception as e:
                logger.error(f"Error validating {code}: {e}")
                return {
                    "code": code,
                    "status": LinkStatus.ERROR.value,
                    "message": str(e),
                    "timestamp": time.time()
                }
        
        # Run validation for all codes
        logger.info(f"Starting Botasaurus validation for {len(codes)} codes...")
        results_data = _validate(codes)
        
        # Convert to ValidationResult objects
        results = []
        for data in results_data:
            result = ValidationResult(
                code=data["code"],
                status=LinkStatus(data["status"]),
                message=data["message"],
                timestamp=data["timestamp"],
                retry_count=0,
                tier=data.get("tier", ""),
                tier_name=data.get("tier_name", "")
            )
            results.append(result)
        
        return results
    
    @staticmethod
    def _classify_from_json(data: dict) -> LinkStatus:
        """Classify link status from API JSON response."""
        is_valid = data.get("valid", False)
        is_redeemed = data.get("is_redeemed", False)
        error = data.get("error")
        
        # Check redeemed status first (even if valid=False)
        if is_redeemed:
            return LinkStatus.ALREADY_REDEEMED
        
        # Check if valid and not redeemed
        if is_valid and not is_redeemed:
            return LinkStatus.VALID
        
        # If not valid and has error, it's an error
        if not is_valid and error:
            return LinkStatus.ERROR
        
        # Otherwise invalid
        if not is_valid:
            return LinkStatus.INVALID
        
        return LinkStatus.INVALID
    
    @staticmethod
    def _classify_from_text(body: str) -> LinkStatus:
        """Classify link status from text response (fallback)."""
        body_lower = body.lower()
        
        # Check for common patterns
        if "valid" in body_lower and "true" in body_lower:
            return LinkStatus.VALID
        elif "redeemed" in body_lower or "already" in body_lower:
            return LinkStatus.ALREADY_REDEEMED
        elif "invalid" in body_lower or "not found" in body_lower or "404" in body_lower:
            return LinkStatus.INVALID
        elif "cloudflare" in body_lower or "cf-" in body_lower:
            return LinkStatus.CLOUDFLARE_BLOCKED
        elif "rate" in body_lower and "limit" in body_lower:
            return LinkStatus.RATE_LIMITED
        else:
            return LinkStatus.ERROR
