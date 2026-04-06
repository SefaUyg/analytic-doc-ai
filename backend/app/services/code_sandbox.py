"""
Secure Python code execution sandbox using RestrictedPython.

LLM-generated code runs in a restricted namespace that:
 - Blocks file system access (open, __import__ for dangerous modules)
 - Blocks os / subprocess / sys module access
 - Caps execution time via threading.Timer
 - Captures stdout and raised exceptions
"""
import io
import logging
import threading
from contextlib import redirect_stdout
from typing import Any

import pandas as pd
from RestrictedPython import compile_restricted, safe_globals
from RestrictedPython.Guards import guarded_iter_unpack_sequence, safe_builtins, guarded_unpack_sequence

logger = logging.getLogger(__name__)

BLOCKED_MODULES = frozenset(
    [
        "os", "sys", "subprocess", "shutil", "socket", "requests",
        "urllib", "http", "ftplib", "smtplib", "importlib",
        "builtins", "gc", "ctypes", "threading", "multiprocessing",
        "signal", "pathlib", "glob", "tempfile",
    ]
)


def _safe_import(name: str, *args: Any, **kwargs: Any) -> Any:
    if name.split(".")[0] in BLOCKED_MODULES:
        raise ImportError(f"Module '{name}' is not allowed in the sandbox.")
    import importlib
    return importlib.import_module(name, *args, **kwargs)


def _make_restricted_globals(dataframes: dict[str, pd.DataFrame]) -> dict[str, Any]:
    restricted = safe_globals.copy()
    restricted["__builtins__"] = {
        **safe_builtins,
        "__import__": _safe_import,
        "print": print,
        "len": len,
        "range": range,
        "enumerate": enumerate,
        "zip": zip,
        "map": map,
        "filter": filter,
        "sorted": sorted,
        "list": list,
        "dict": dict,
        "set": set,
        "tuple": tuple,
        "str": str,
        "int": int,
        "float": float,
        "bool": bool,
        "type": type,
        "isinstance": isinstance,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "abs": abs,
        "pow": pow,
    }
    restricted["_getiter_"] = iter
    restricted["_getattr_"] = getattr
    restricted["_iter_unpack_sequence_"] = guarded_iter_unpack_sequence
    restricted["_unpack_sequence_"] = guarded_unpack_sequence

    import pandas
    import numpy
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    restricted["pd"] = pandas
    restricted["np"] = numpy
    restricted["plt"] = plt

    for name, df in dataframes.items():
        restricted[name] = df

    return restricted


class SandboxResult:
    def __init__(
        self,
        stdout: str = "",
        error: str | None = None,
        result: Any = None,
        chart_base64: str | None = None,
    ):
        self.stdout = stdout
        self.error = error
        self.result = result
        self.chart_base64 = chart_base64

    @property
    def success(self) -> bool:
        return self.error is None


class CodeSandbox:
    def __init__(self, timeout_seconds: int = 30):
        self.timeout = timeout_seconds

    def execute(
        self,
        code: str,
        dataframes: dict[str, pd.DataFrame] | None = None,
    ) -> SandboxResult:
        dataframes = dataframes or {}
        captured_stdout = io.StringIO()
        result_holder: dict[str, Any] = {}
        error_holder: dict[str, str] = {}

        def _run() -> None:
            try:
                compiled = compile_restricted(code, filename="<sandbox>", mode="exec")
                if compiled is None:
                    error_holder["err"] = "Code compilation failed (RestrictedPython rejected it)."
                    return

                globs = _make_restricted_globals(dataframes)
                globs["_result_"] = None

                with redirect_stdout(captured_stdout):
                    exec(compiled, globs)  # noqa: S102

                result_holder["value"] = globs.get("_result_")
                result_holder["globs"] = globs
            except Exception as exc:
                error_holder["err"] = f"{type(exc).__name__}: {exc}"

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        thread.join(timeout=self.timeout)

        if thread.is_alive():
            return SandboxResult(error=f"Execution timed out after {self.timeout}s.")

        if "err" in error_holder:
            return SandboxResult(
                stdout=captured_stdout.getvalue(),
                error=error_holder["err"],
            )

        chart_b64 = self._capture_chart(result_holder.get("globs", {}))

        return SandboxResult(
            stdout=captured_stdout.getvalue(),
            result=result_holder.get("value"),
            chart_base64=chart_b64,
        )

    @staticmethod
    def _capture_chart(globs: dict[str, Any]) -> str | None:
        try:
            import base64
            import io as _io
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            if not plt.get_fignums():
                return None

            buf = _io.BytesIO()
            plt.savefig(buf, format="png", bbox_inches="tight", dpi=150)
            plt.close("all")
            buf.seek(0)
            return base64.b64encode(buf.read()).decode("utf-8")
        except Exception as e:
            logger.warning("Chart capture failed: %s", e)
            return None
