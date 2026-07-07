import logging

from .core.config import Settings, get_settings
from .core.logging import get_logger


def get_app_settings() -> Settings:
    return get_settings()


def get_request_logger() -> logging.Logger:
    return get_logger("bid_copilot.api")
