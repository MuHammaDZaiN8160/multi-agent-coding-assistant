import os
import re
import time

from groq import Groq
from dotenv import load_dotenv

from core.logger import logger

load_dotenv()

try:
    import streamlit as _st
    _STREAMLIT_AVAILABLE = True
except ImportError:
    _STREAMLIT_AVAILABLE = False


def _get_secret(key: str, default: str = "") -> str:
    """Read from st.secrets (Streamlit Cloud) then fall back to env vars."""
    if _STREAMLIT_AVAILABLE:
        try:
            return _st.secrets.get(key, os.getenv(key, default))
        except Exception:
            pass
    return os.getenv(key, default)


client = Groq(api_key=_get_secret("GROQ_API_KEY"))
DEFAULT_MODEL = _get_secret("GROQ_MODEL", "llama-3.3-70b-versatile")
_MAX_RETRIES = 5


def call_llm(
    prompt: str,
    system: str | None = None,
    temperature: float = 0.3,
    model: str | None = None,
    max_tokens: int = 4096,
) -> str:
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    chosen_model = model or DEFAULT_MODEL

    for attempt in range(_MAX_RETRIES):
        try:
            logger.debug(f"LLM → {chosen_model} (attempt {attempt + 1}/{_MAX_RETRIES})")
            response = client.chat.completions.create(
                model=chosen_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            text = response.choices[0].message.content
            logger.debug(f"LLM ← {len(text)} chars")
            return text

        except Exception as exc:
            err = str(exc)
            is_rate_limit = "429" in err or "rate_limit" in err.lower()

            wait = _parse_retry_after(err) if is_rate_limit else 2 ** attempt

            if attempt < _MAX_RETRIES - 1:
                logger.warning(
                    f"LLM call failed (attempt {attempt + 1}/{_MAX_RETRIES}): "
                    f"{'rate limit' if is_rate_limit else 'error'} — "
                    f"waiting {wait:.1f}s before retry"
                )
                time.sleep(wait)
            else:
                raise RuntimeError(
                    f"LLM failed after {_MAX_RETRIES} attempts: {exc}"
                ) from exc


def _parse_retry_after(error_text: str) -> float:
    """Extract the suggested wait time from a 429 error message, with a 1s buffer."""
    m = re.search(r"try again in ([\d.]+)s", error_text, re.IGNORECASE)
    if m:
        return float(m.group(1)) + 1.0
    # Fall back to 10s if we can't parse it
    return 10.0
