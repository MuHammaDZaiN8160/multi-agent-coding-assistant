import os
import py_compile
import tempfile

from core.logger import logger


def check_python_syntax(code: str) -> tuple[bool, str]:
    """
    Validate Python syntax using py_compile.
    Returns (is_valid, error_message).
    """
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as f:
            f.write(code)
            tmp_path = f.name

        py_compile.compile(tmp_path, doraise=True)
        return True, ""

    except py_compile.PyCompileError as exc:
        # Strip the temp path from the error so the message is clean
        msg = str(exc).replace(tmp_path, "<generated>") if tmp_path else str(exc)
        return False, msg

    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def is_python_file(path: str) -> bool:
    return path.endswith(".py")
