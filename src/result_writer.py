"""Results output management."""

from pathlib import Path
from src.models import ValidationResult


class ResultWriter:
    """Writes validation results to output files organized by tier."""
    
    def __init__(self, base_dir: Path = Path("valid")):
        """Initialize with base output directory."""
        self.base_dir = base_dir
    
    def write_valid_links_by_tier(self, results: list[ValidationResult]) -> dict[str, int]:
        """Write valid links to files organized by tier.
        
        Args:
            results: List of ValidationResult objects with tier information
            
        Returns:
            Dictionary mapping tier names to count of links written
        """
        # Create base directory if it doesn't exist
        self.base_dir.mkdir(exist_ok=True)
        
        # Group results by tier
        tier_groups = {}
        for result in results:
            tier_name = self._normalize_tier_name(result.tier_name or result.tier)
            if tier_name not in tier_groups:
                tier_groups[tier_name] = []
            tier_groups[tier_name].append(result.to_full_url())
        
        # Write each tier to its own file
        counts = {}
        for tier_name, links in tier_groups.items():
            tier_dir = self.base_dir / tier_name
            tier_dir.mkdir(exist_ok=True)
            
            output_file = tier_dir / "valid.txt"
            with output_file.open('w', encoding='utf-8') as f:
                for link in links:
                    f.write(f"{link}\n")
            
            counts[tier_name] = len(links)
        
        return counts
    
    def _normalize_tier_name(self, tier_name: str) -> str:
        """Normalize tier name for folder naming.
        
        Examples:
            "Claude Pro" -> "Pro"
            "Claude Max X5" -> "Max X5"
            "Claude Max X20" -> "Max X20"
            "pro" -> "Pro"
        """
        if not tier_name:
            return "Unknown"
        
        # Remove "Claude" prefix if present
        tier_name = tier_name.replace("Claude ", "")
        
        # Capitalize first letter
        return tier_name.strip().title()
    
    def write_valid_links(self, links: list[str]) -> None:
        """Legacy method for backward compatibility."""
        # Create base directory
        self.base_dir.mkdir(exist_ok=True)
        output_file = self.base_dir / "all_valid.txt"
        
        with output_file.open('w', encoding='utf-8') as f:
            for link in links:
                f.write(f"{link}\n")
    
    def clear_all(self) -> None:
        """Clear all output files and directories."""
        if self.base_dir.exists():
            import shutil
            shutil.rmtree(self.base_dir)
