"""Shared helpers: talk to the local Ollama model and pull code out of its reply."""
import json
import re
import time
import urllib.request

MODEL = "qwen3.5:4b"
URL = "http://localhost:11434/api/chat"  # native Ollama API, so we can set the context size
CONTEXT_TOKENS = 16384  # Ollama default is 4096, too small once test errors are fed back
BUG_NAMES = {"sqli": "SQL injection", "xss": "cross-site scripting (XSS)", "cmdi": "OS command injection"}


def ask(messages, model=MODEL, timeout=900):
    """Send a chat (list of {"role", "content"}) to the model. Returns (reply_text, seconds)."""
    body = json.dumps({"model": model, "messages": messages, "stream": False,
                       "options": {"temperature": 0, "num_ctx": CONTEXT_TOKENS}}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    start = time.time()
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        text = json.load(reply)["message"]["content"]
    return text, time.time() - start


def strip_thinking(text):
    """Drop the model's <think>...</think> section, keep the final answer."""
    return text.split("</think>")[-1].strip()


def extract_code(text):
    """Return the last ```python ...``` block in the reply (or the whole reply if there is none)."""
    text = strip_thinking(text)
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text, re.S)
    return (blocks[-1] if blocks else text).strip() + "\n"


def extract_json(text):
    """Return the first {...} object in the reply as a dict, or None."""
    text = strip_thinking(text)
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
