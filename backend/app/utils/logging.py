import logging
import sys

# central logging format definition
DEFAULT_FORMAT = "%(asctime)s - %(levelname)s - [%(name)s] - [%(filename)s:%(lineno)d] - %(message)s"

def setup_logging(level: str = "INFO", json_format: bool = False) -> None:
    """
    Configures application-wide logging with support for structured JSON logging in production
    and human-readable console logging in development.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Remove any pre-existing handlers (e.g. from third-party libraries) to avoid duplicate logs
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        
    handler = logging.StreamHandler(sys.stdout)
    
    if json_format:
        try:
            from pythonjsonlogger import jsonlogger
            # JSON formatter for cloud logging architectures (ELK, Stackdriver, etc.)
            formatter = jsonlogger.JsonFormatter(
                fmt="%(asctime)s %(levelname)s %(name)s %(filename)s %(lineno)d %(message)s"
            )
        except ImportError:
            # Fallback to default if python-json-logger is missing
            formatter = logging.Formatter(DEFAULT_FORMAT)
    else:
        formatter = logging.Formatter(DEFAULT_FORMAT)
        
    handler.setFormatter(formatter)
    root_logger.addHandler(handler)
    
    # Adjust thresholds for external noisy dependencies
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    root_logger.info("Logging configured successfully. Level: %s", level)

def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger instance.
    """
    return logging.getLogger(name)
