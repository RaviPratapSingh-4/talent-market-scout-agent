import os

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

load_dotenv()

def _gemini():
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
                                  timeout=60, max_retries=1)

def _groq():
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
                    timeout=60, max_retries=1)

def _providers():
    ps = []
    if os.getenv("GOOGLE_API_KEY"):
        ps.append(("gemini", _gemini))
    if os.getenv("GROQ_API_KEY"):
        ps.append(("groq", _groq))
    if not ps:
        raise RuntimeError("No LLM key found: set GOOGLE_API_KEY and/or GROQ_API_KEY in .env")
    return ps

def invoke_with_fallback(configure, messages):
    """Try providers in order. Returns (result, provider_name, failure_notes)."""
    failures = []
    for name, make in _providers():
        try:
            return configure(make()).invoke(messages), name, failures
        except Exception as e:                       # rate limit, timeout, 5xx, bad request...
            failures.append(f"{name} failed: {type(e).__name__}: {str(e)[:150]}")
    raise RuntimeError("All LLM providers failed: " + " | ".join(failures))

def call_structured(schema, messages, retries=1):
    """Returns (parsed_object, provider, failure_notes). Invalid output is retried with feedback."""
    msgs, all_failures = list(messages), []
    for _ in range(retries + 1):
        out, provider, failures = invoke_with_fallback(
            lambda m: m.with_structured_output(schema, include_raw=True), msgs)
        all_failures += failures
        if out.get("parsed") is not None:
            return out["parsed"], provider, all_failures
        msgs = list(messages) + [HumanMessage(
            f"Your previous answer was invalid ({out.get('parsing_error')}). "
            "Answer again with data that matches the schema exactly.")]
    raise ValueError("LLM returned invalid structured output after retry")