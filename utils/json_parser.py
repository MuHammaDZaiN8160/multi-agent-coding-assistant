import re
import json

from core.logger import logger


def extract_json(text: str):
    """Extract a JSON object or array from LLM output with multiple fallback strategies."""
    # 1. Direct parse
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass

    # 2. ```json ... ``` block
    m = re.search(r"```json\s*([\s\S]*?)```", text, re.IGNORECASE)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 3. Any ``` ... ``` block
    m = re.search(r"```\w*\s*([\s\S]*?)```", text)
    if m:
        try:
            return json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 4. First JSON object
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass

    # 5. First JSON array
    m = re.search(r"\[[\s\S]*\]", text)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass

    logger.warning(f"JSON extraction failed. Preview: {text[:300]!r}")
    return None


def extract_code(text: str, filename: str = "") -> str:
    """Strip markdown fences from LLM code output."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext:
        m = re.search(
            rf"```(?:{re.escape(ext)}|python|javascript|typescript|html|css|bash|sh|sql|yaml|json)?\s*([\s\S]*?)```",
            text,
            re.IGNORECASE,
        )
        if m:
            return m.group(1).strip()

    m = re.search(r"```[\w]*\n?([\s\S]*?)```", text)
    if m:
        return m.group(1).strip()

    return text.strip()
