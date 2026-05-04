import logging
import os
from datetime import datetime

_instance: logging.Logger | None = None


def get_logger(name: str = "multi_agent_coder") -> logging.Logger:
    global _instance
    if _instance is not None:
        return _instance

    os.makedirs("logs", exist_ok=True)
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    if not logger.handlers:
        log_file = os.path.join(
            "logs", f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        )

        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setLevel(logging.DEBUG)

        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)

        fmt = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(message)s", datefmt="%H:%M:%S"
        )
        fh.setFormatter(fmt)
        ch.setFormatter(fmt)

        logger.addHandler(fh)
        logger.addHandler(ch)

    _instance = logger
    return logger


logger = get_logger()
