"""Brain connectors: Claude / ChatGPT / Gemini (and friends) behind Aanvi.

Your own API key, stored only on this device (0600 file, never
shown back, never in code/chat/sync). When you tap **Ask smarter**,
Aanvi sends your question — plus, if you allow it, her persona and
the memories that match — to the brain you chose, then answers in
her own warm voice. Nothing is sent at any other time.

Honest cost (checked Dec 2026, verify on the provider page):
API billing is separate from ChatGPT Plus / Claude Pro / Gemini
Advanced subscriptions — those do not include API use. Small
models are fractions of a cent per ask; a daily cap you control
stops surprises. Free routes stay: local Ollama/LM Studio, Gemini
free tier, Groq free tier, OpenRouter free models.
"""

import datetime
import json
import os
import urllib.error
import urllib.request

PROVIDERS = {
    "openai": {
        "name": "ChatGPT (OpenAI)", "icon": "🟢",
        "default_model": "gpt-4o-mini",
        "console": "https://platform.openai.com/api-keys",
        "cost": "gpt-4o-mini ≈ $0.15 in / $0.60 out per 1M tokens "
                "(Dec 2026) — a typical ask is ~$0.0003. "
                "ChatGPT Plus does not include API billing.",
        "rate_in": 0.15, "rate_out": 0.60, "kind": "openai",
        "url": "https://api.openai.com/v1/chat/completions",
    },
    "anthropic": {
        "name": "Claude (Anthropic)", "icon": "🟠",
        "default_model": "claude-haiku-4-5",
        "console": "https://console.anthropic.com/settings/keys",
        "cost": "Claude Haiku 4.5 ≈ $1 in / $5 out per 1M tokens "
                "(Dec 2026) — a typical ask is ~$0.002. "
                "Claude Pro does not include API billing; "
                "no free API tier.",
        "rate_in": 1.00, "rate_out": 5.00, "kind": "anthropic",
        "url": "https://api.anthropic.com/v1/messages",
    },
    "gemini": {
        "name": "Gemini (Google)", "icon": "🔵",
        "default_model": "gemini-2.5-flash-lite",
        "console": "https://aistudio.google.com/apikey",
        "cost": "Gemini Flash-Lite has a free tier; paid ≈ $0.10 in "
                "/ $0.40 out per 1M tokens (Dec 2026). "
                "Gemini Advanced does not include API billing.",
        "rate_in": 0.10, "rate_out": 0.40, "kind": "gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/"
               "models/{model}:generateContent",
    },
    "groq": {
        "name": "Groq (fast, free tier)", "icon": "⚡",
        "default_model": "llama-3.3-70b-versatile",
        "console": "https://console.groq.com/keys",
        "cost": "Free tier with daily limits; paid use is cheap. "
                "Great first brain if you want $0.",
        "rate_in": 0.59, "rate_out": 0.79, "kind": "openai",
        "url": "https://api.groq.com/openai/v1/chat/completions",
    },
    "openrouter": {
        "name": "OpenRouter (many models, one key)", "icon": "🧭",
        "default_model": "openrouter/free",
        "console": "https://openrouter.ai/keys",
        "cost": "Some models are free (rate-limited); others bill "
                "per token at the model's price. One key, "
                "Claude/GPT/Gemini and more behind it.",
        "rate_in": 0.0, "rate_out": 0.0, "kind": "openai",
        "url": "https://openrouter.ai/api/v1/chat/completions",
    },
}

MAX_TOKENS = 700
TIMEOUT = 30


class BrainStore:
    """Per-profile brain keys + settings; keys never leave the file."""

    def __init__(self, path=None):
        self.path = path
        self.data = {"brains": {}, "active": None,
                     "share_memories": True, "daily_cap": 100,
                     "usage": {}}
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as handle:
                    saved = json.load(handle)
                if isinstance(saved, dict):
                    self.data.update(saved)
            except (OSError, ValueError):
                pass

    def save(self):
        if not self.path:
            return
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle)
        os.chmod(tmp, 0o600)
        os.replace(tmp, self.path)

    def status(self):
        today = datetime.date.today().isoformat()
        return {
            "active": self.data.get("active"),
            "share_memories": bool(self.data.get("share_memories")),
            "daily_cap": self.data.get("daily_cap", 100),
            "asks_today": self.data.get("usage", {}).get(today, 0),
            "providers": [{
                "id": pid, "name": p["name"], "icon": p["icon"],
                "default_model": p["default_model"],
                "console": p["console"], "cost": p["cost"],
                "connected": pid in self.data["brains"],
                "model": (self.data["brains"].get(pid) or {})
                         .get("model"),
            } for pid, p in PROVIDERS.items()],
        }

    def connect(self, provider, key, model=None):
        if provider not in PROVIDERS:
            raise ValueError(f"unknown brain {provider!r}")
        if not isinstance(key, str) or len(key.strip()) < 12:
            raise ValueError("that does not look like an API key")
        self.data["brains"][provider] = {
            "key": key.strip(),
            "model": (model or PROVIDERS[provider]["default_model"])
                     .strip(),
            "connected": datetime.date.today().isoformat()}
        if not self.data.get("active"):
            self.data["active"] = provider
        self.save()
        return self.status()

    def disconnect(self, provider):
        self.data["brains"].pop(provider, None)
        if self.data.get("active") == provider:
            self.data["active"] = next(
                iter(self.data["brains"]), None)
        self.save()
        return self.status()

    def select(self, provider):
        if provider is not None and provider not in self.data["brains"]:
            raise ValueError("connect that brain first")
        self.data["active"] = provider
        self.save()
        return self.status()

    def settings(self, share_memories=None, daily_cap=None):
        if share_memories is not None:
            self.data["share_memories"] = bool(share_memories)
        if daily_cap is not None:
            cap = int(daily_cap)
            if not 1 <= cap <= 10000:
                raise ValueError("daily cap must be 1-10000")
            self.data["daily_cap"] = cap
        self.save()
        return self.status()

    def active_brain(self):
        provider = self.data.get("active")
        if provider and provider in self.data["brains"]:
            return provider, self.data["brains"][provider]
        return None, None

    def _count_ask(self):
        today = datetime.date.today().isoformat()
        usage = self.data.setdefault("usage", {})
        if usage.get(today, 0) >= self.data.get("daily_cap", 100):
            raise ValueError(
                "daily brain cap reached — raise it in PROFILE "
                "if you meant to spend more")
        usage[today] = usage.get(today, 0) + 1
        self.save()

    def chat(self, system, user, transport=None):
        """One smarter answer; returns reply + usage + est. cost."""
        provider, brain = self.active_brain()
        if not provider:
            raise ValueError("no brain connected")
        self._count_ask()
        spec = PROVIDERS[provider]
        model, key = brain["model"], brain["key"]
        send = transport or _post_json
        if spec["kind"] == "anthropic":
            payload = {"model": model, "max_tokens": MAX_TOKENS,
                       "system": system,
                       "messages": [{"role": "user",
                                     "content": user}]}
            headers = {"x-api-key": key,
                       "anthropic-version": "2023-06-01"}
            data = send(spec["url"], payload, headers)
            reply = "".join(block.get("text", "")
                            for block in data.get("content", [])
                            if block.get("type") == "text")
            usage = data.get("usage") or {}
            tokens_in = usage.get("input_tokens", 0)
            tokens_out = usage.get("output_tokens", 0)
        elif spec["kind"] == "gemini":
            payload = {
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"parts": [{"text": user}]}],
                "generationConfig": {"maxOutputTokens": MAX_TOKENS}}
            headers = {"x-goog-api-key": key}
            data = send(spec["url"].format(model=model),
                        payload, headers)
            candidates = data.get("candidates") or [{}]
            parts = ((candidates[0].get("content") or {})
                     .get("parts") or [])
            reply = "".join(part.get("text", "") for part in parts)
            usage = data.get("usageMetadata") or {}
            tokens_in = usage.get("promptTokenCount", 0)
            tokens_out = usage.get("candidatesTokenCount", 0)
        else:  # OpenAI-compatible: OpenAI, Groq, OpenRouter
            payload = {"model": model, "max_tokens": MAX_TOKENS,
                       "messages": [
                           {"role": "system", "content": system},
                           {"role": "user", "content": user}]}
            headers = {"Authorization": f"Bearer {key}"}
            data = send(spec["url"], payload, headers)
            choices = data.get("choices") or [{}]
            reply = ((choices[0].get("message") or {})
                     .get("content") or "")
            usage = data.get("usage") or {}
            tokens_in = usage.get("prompt_tokens", 0)
            tokens_out = usage.get("completion_tokens", 0)
        if not reply.strip():
            raise ValueError(f"{spec['name']} sent an empty answer")
        cost = (tokens_in * spec["rate_in"]
                + tokens_out * spec["rate_out"]) / 1_000_000
        return {"reply": reply.strip(), "brain": spec["name"],
                "provider": provider, "model": model,
                "tokens_in": tokens_in, "tokens_out": tokens_out,
                "est_cost_usd": round(cost, 6)}


def _post_json(url, payload, headers):
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST")
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            body = json.loads(exc.read().decode("utf-8", "replace"))
            detail = str((body.get("error") or {}).get(
                "message") or "")[:160]
        except Exception:
            pass
        if exc.code in (401, 403):
            raise ValueError("the brain refused that key — "
                             "check it and try again")
        if exc.code == 429:
            raise ValueError("the brain says rate limit or billing "
                             "limit — check your provider account")
        raise ValueError(f"the brain answered {exc.code}"
                         + (f": {detail}" if detail else ""))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"could not reach the brain ({exc})")
