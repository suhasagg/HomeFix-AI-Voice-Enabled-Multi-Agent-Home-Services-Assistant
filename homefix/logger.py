"""Central logger; deliberately avoids recording query text, emails and transcripts."""
import logging

def setup_logger(name: str):
    logger = logging.getLogger(name)
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    return logger
