import os
import re
import time

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

load_dotenv()

LLM_TIMEOUT = 90
RETRY_WAIT = float(os.getenv("LLM_RETRY_WAIT", "3"))     # seconds between the two attempts; 0 in tests
COOLDOWN = 600                                           # seconds to skip a provider after a quota error
MAX_WAIT = 30                                            # wait for a provider's own 'try again in Ns' hint up to this
_RETRY_IN = re.compile(r"try again in (?:(\d+)m)?(\d+(?:\.\d+)?)(ms|s)")
_cool_until = {}                                         # provider name -> time when we try it again

def _gemini():
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
                                  timeout=LLM_TIMEOUT, max_retries=1)

def _groq():
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
                    timeout=LLM_TIMEOUT, max_retries=1)

_MAKERS = {"gemini": ("GOOGLE_API_KEY", _gemini), "groq": ("GROQ_API_KEY", _groq)}

def _providers():
    """Order comes from LLM_ORDER (default 'gemini,groq'); only providers with a key are used."""
    order = [x.strip() for x in os.getenv("LLM_ORDER", "gemini,groq").split(",")]
    ps = [(n, _MAKERS[n][1]) for n in order if n in _MAKERS and os.getenv(_MAKERS[n][0])]
    if not ps:
        raise RuntimeError("No LLM key found: set GOOGLE_API_KEY and/or GROQ_API_KEY in .env")
    return ps

def _is_quota(e):
    s = str(e).lower()
    return "resource_exhausted" in s or "429" in s or "quota" in s or "rate limit" in s

def _retry_after(e):
    """Seconds the provider says to wait ('Please try again in 4.5s'), or None if it gives no short hint."""
    m = _RETRY_IN.search(str(e))
    if not m:
        return None
    return int(m.group(1) or 0) * 60 + float(m.group(2)) / (1000 if m.group(3) == "ms" else 1)

def invoke_with_fallback(configure, messages):
    """Try providers in order; each gets 2 attempts, except a quota/rate-limit error, which moves on at
    once and parks that provider (tried last, never skipped) for COOLDOWN seconds. Returns (result, provider_name, failure_notes)."""
    failures = []
    now = time.time()
    ps = sorted(_providers(), key=lambda p: _cool_until.get(p[0], 0) > now)   # healthy first, parked last
    for name, make in ps:
        for attempt in (1, 2):
            try:
                return configure(make()).invoke(messages), name, failures
            except Exception as e:                   # rate limit, timeout, 5xx, bad request...
                quota = _is_quota(e)
                wait = _retry_after(e) if quota else None
                if quota:
                    why = "rate limit/quota exceeded" + (f" (provider says retry in {wait:.0f}s)" if wait is not None else "")
                else:
                    why = f"{type(e).__name__}: {str(e)[:250]}"
                failures.append(f"{name} attempt {attempt} failed: {why}")
                if quota and attempt == 1 and wait is not None and wait <= MAX_WAIT:
                    time.sleep(wait + 1)             # short per-minute limit: wait it out, same provider
                    continue
                if quota:                            # daily quota or repeated limit: park, move on
                    _cool_until[name] = time.time() + COOLDOWN
                    break
                if attempt == 1:
                    time.sleep(RETRY_WAIT)
    raise RuntimeError("All LLM providers failed: " + " | ".join(failures))

def _structured(schema):
    def configure(m):
        # Groq's default (tool calling) makes gpt-oss answer in plain text and fail with a 400;
        # its json_schema mode is built for structured output.
        kw = {"method": "json_schema"} if type(m).__name__ == "ChatGroq" else {}
        return m.with_structured_output(schema, include_raw=True, **kw)
    return configure

def call_structured(schema, messages, retries=1):
    """Returns (parsed_object, provider, failure_notes). Invalid output is retried with feedback."""
    msgs, all_failures = list(messages), []
    for _ in range(retries + 1):
        out, provider, failures = invoke_with_fallback(_structured(schema), msgs)
        all_failures += failures
        if out.get("parsed") is not None:
            return out["parsed"], provider, all_failures
        msgs = list(messages) + [HumanMessage(
            f"Your previous answer was invalid ({out.get('parsing_error')}). "
            "Answer again with data that matches the schema exactly.")]
    raise ValueError("LLM returned invalid structured output after retry")