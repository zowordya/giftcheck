"""Logging configuration for the application."""

import sys
from pathlib import Path


def setup_logging(log_level: str = "INFO", log_file: Path | None = None) -> None:
    """
    Configure logging for the application.
    
    Tries to use loguru if available, falls back to standard logging.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional file path for log output
    """
    try:
        # Try to use loguru for better formatting and colors
        from loguru import logger
        
        # Remove default handler
        logger.remove()
        
        # Add console handler with colors
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
            level=log_level,
            colorize=True
        )
        
        # Add file handler if specified
        if log_file:
            logger.add(
                log_file,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
                level=log_level,
                rotation="10 MB"
            )
        
        logger.info("Logging configured with loguru")
        
    except ImportError:
        # Fall back to standard logging
        import logging
        
        # Create formatter
        formatter = logging.Formatter(
            fmt='%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setFormatter(formatter)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, log_level.upper()))
        root_logger.addHandler(console_handler)
        
        # File handler if specified
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
        
        logging.info("Logging configured with standard logging module")


def get_logger(name: str):
    """
    Get a logger instance.
    
    Returns loguru logger if available, otherwise standard logger.
    
    Args:
        name: Logger name (typically __name__)
    
    Returns:
        Logger instance
    """
    try:
        from loguru import logger
        return logger.bind(name=name)
    except ImportError:
        import logging
        return logging.getLogger(name)
