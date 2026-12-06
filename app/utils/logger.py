import logging

from colorlog import ColoredFormatter


class Logger:
    """Coloured console logger with the usual convenience methods."""

    def __init__(self, name: str = "AI Flow Builder", level: int = logging.INFO):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.logger.propagate = False
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(
                ColoredFormatter(
                    "%(green)s%(name)s%(reset)s | %(blue)s%(asctime)s%(reset)s | "
                    "%(log_color)s%(levelname)-8s%(reset)s | %(message)s"
                )
            )
            self.logger.addHandler(handler)

    def set_level(self, level: str) -> None:
        self.logger.setLevel(level.upper())

    def debug(self, message: str) -> None:
        self.logger.debug(message)

    def info(self, message: str) -> None:
        self.logger.info(message)

    def warning(self, message: str) -> None:
        self.logger.warning(message)

    def error(self, message: str) -> None:
        self.logger.error(message)


logger = Logger()
