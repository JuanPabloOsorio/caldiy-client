import inspect
import os

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.log")


class _Logger:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls, *args, **kwargs)
        return cls._instance

    def _log(self, tag, message):
        frame = inspect.currentframe().f_back.f_back # type: ignore
        filename = os.path.basename(frame.f_code.co_filename) # type: ignore
        lineno = frame.f_lineno # type: ignore
        with open(LOG_FILE, "a") as f:
            f.write(f"[{tag}] {filename}:{lineno} | {message}\n")

    def error(self, message):
        self._log("ERROR", message)

    def warning(self, message):
        self._log("WARN", message)

    def info(self, message):
        self._log("INFO", message)

    def debug(self, message):
        self._log("DEBUG", message)


logger = _Logger()
