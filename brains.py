"""Brain connectors: Claude / ChatGPT / Gemini (and friends) behind Aanvi.

Your own API key, stored only on this device (0600 file, never
shown back, never in code/chat/sync). When you tap **Ask smarter**,
Aanvi sends your question: plus, if you allow it, her persona and
the memories that match: to the brain you chose, then answers in
her own warm voice. Nothing is sent at any other time.

Honest cost (checked Dec 2026, verify on the provider page):
API billing is separate from ChatGPT Plus / Claude Pro / Gemini
Advanced subscriptions: those do not include API use. Small
models are fractions of a cent per ask; a daily cap you control
stops surprises. Free routes stay: local Ollama/LM Studio, Gemini
free tier, Groq free tier, OpenRouter free models.
"""

import base64
import datetime
import json
import os
import secrets
import urllib.error
import urllib.request

PROVIDERS = {
    "openai": {
        "name": "ChatGPT (OpenAI)", "icon": "🟢",
        "default_model": "gpt-4o-mini",
        "console": "https://platform.openai.com/api-keys",
        "cost": "About $0.0003 per ask, checked Dec 2026. Plus does not include API billing.",
        "rate_in": 0.15, "rate_out": 0.60, "kind": "openai",
        "url": "https://api.openai.com/v1/chat/completions",
    },
    "anthropic": {
        "name": "Claude (Anthropic)", "icon": "🟠",
        "default_model": "claude-haiku-4-5",
        "console": "https://console.anthropic.com/settings/keys",
        "cost": "About $0.002 per ask, checked Dec 2026. Pro does not include API billing.",
        "rate_in": 1.00, "rate_out": 5.00, "kind": "anthropic",
        "url": "https://api.anthropic.com/v1/messages",
    },
    "gemini": {
        "name": "Gemini (Google)", "icon": "🔵",
        "default_model": "gemini-2.5-flash-lite",
        "console": "https://aistudio.google.com/apikey",
        "cost": "Free tier, checked Dec 2026. Advanced does not include API billing.",
        "rate_in": 0.10, "rate_out": 0.40, "kind": "gemini",
        "url": "https://generativelanguage.googleapis.com/v1beta/"
               "models/{model}:generateContent",
    },
    "groq": {
        "name": "Groq", "icon": "⚡",
        "default_model": "openai/gpt-oss-20b",
        "console": "https://console.groq.com/keys",
        "cost": "Free tier with daily limits, checked Dec 2026.",
        "rate_in": 0.075, "rate_out": 0.30, "kind": "openai",
        "url": "https://api.groq.com/openai/v1/chat/completions",
    },
    "openrouter": {
        "name": "OpenRouter", "icon": "🧭",
        "default_model": "openrouter/free",
        "console": "https://openrouter.ai/keys",
        "cost": "Some models free, checked Dec 2026. Others bill per token.",
        "rate_in": 0.0, "rate_out": 0.0, "kind": "openai",
        "url": "https://openrouter.ai/api/v1/chat/completions",
    },
}

MAX_TOKENS = 700
TIMEOUT = 30
# Groq retired these for free/developer accounts 16 Aug 2026; a stored
# old model returns 403 model access, which looked like a bad key.
RETIRED_MODELS = {
    "groq": {"llama-3.3-70b-versatile": "openai/gpt-oss-20b",
             "llama-3.1-8b-instant": "openai/gpt-oss-20b"},
}


def clean_key(key):
    """Paste-safe key: drop whitespace and wrapping quotes."""
    if not isinstance(key, str):
        return ""
    return key.strip().strip('"').strip("'").strip().replace(
        " ", "").replace("\n", "").replace("\r", "").replace("\t", "")


def live_model(provider, model):
    model = str(model or "").strip()
    return RETIRED_MODELS.get(provider, {}).get(
        model, model or PROVIDERS[provider]["default_model"])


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
                for pid, brain in (self.data.get("brains")
                                   or {}).items():
                    if pid in PROVIDERS and isinstance(brain, dict):
                        brain["model"] = live_model(
                            pid, brain.get("model"))
                        brain["key"] = clean_key(brain.get("key"))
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

    def connect(self, provider, key, model=None, validate=False,
                transport=None):
        if provider not in PROVIDERS:
            raise ValueError(f"unknown brain {provider!r}")
        key = clean_key(key)
        if len(key) < 12:
            raise ValueError("that does not look like an API key")
        if provider == "groq" and not key.startswith("gsk_"):
            raise ValueError(
                "that does not look like a Groq key: Groq keys "
                "start with gsk_ . Copy it again from Groq console")
        previous = self.data["brains"].get(provider)
        previous_active = self.data.get("active")
        self.data["brains"][provider] = {
            "key": key,
            "model": live_model(provider, model),
            "connected": datetime.date.today().isoformat()}
        self.data["active"] = provider
        if validate:
            try:
                self.chat("You are Aanvi. Reply with one word.",
                          "Say hello.", transport=transport)
            except Exception:
                # Never leave a refused key saved as connected.
                if previous:
                    self.data["brains"][provider] = previous
                else:
                    self.data["brains"].pop(provider, None)
                self.data["active"] = previous_active
                self.save()
                raise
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
                "daily brain cap reached: raise it in PROFILE "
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
        model, key = live_model(provider, brain.get("model")), clean_key(brain.get("key"))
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

    def transcribe(self, audio, mime_type="audio/mp4", language=None,
                   transport=None):
        """Transcribe a short recording with a connected brain.

        iPhone Safari does not reliably expose SpeechRecognition in an
        installed web app, so Talk records instead. Groq is preferred
        (free tier Whisper), then OpenAI Whisper, then Gemini audio.
        Audio goes only to that chosen provider, never stored here.
        """
        if not audio:
            raise ValueError("recording was empty: tap Talk and speak")
        if len(audio) > 5 * 1024 * 1024:
            raise ValueError("recording too long: keep it under a minute")
        mime = str(mime_type or "audio/mp4").split(";")[0].strip()
        provider = next((pid for pid in ("groq", "openai", "gemini")
                         if pid in self.data["brains"]), None)
        if not provider:
            raise ValueError(
                "iPhone listening needs a free Groq key: connect Groq "
                "in PROFILE, then tap Talk again. Typing works now.")
        self._count_ask()
        brain = self.data["brains"][provider]
        key = brain["key"]
        lang = str(language or "")[:2].lower()
        if provider == "gemini":
            model = brain.get("model") or PROVIDERS[provider]["default_model"]
            payload = {"contents": [{"parts": [
                {"text": "Transcribe this speech exactly. "
                         "Return only the words spoken."},
                {"inline_data": {"mime_type": mime,
                                 "data": base64.b64encode(audio).decode()}}]}],
                "generationConfig": {"maxOutputTokens": 500}}
            send = transport or _post_json
            data = send(PROVIDERS[provider]["url"].format(model=model),
                        payload, {"x-goog-api-key": key})
            candidates = data.get("candidates") or [{}]
            parts = ((candidates[0].get("content") or {}).get("parts")
                     or [])
            text = "".join(part.get("text", "") for part in parts)
        else:
            model = ("whisper-large-v3-turbo" if provider == "groq"
                     else "whisper-1")
            url = ("https://api.groq.com/openai/v1/audio/transcriptions"
                   if provider == "groq" else
                   "https://api.openai.com/v1/audio/transcriptions")
            ext = {"audio/mp4": "m4a", "audio/mpeg": "mp3",
                   "audio/wav": "wav", "audio/x-wav": "wav",
                   "audio/webm": "webm", "audio/ogg": "ogg"}.get(mime, "m4a")
            fields = {"model": model, "response_format": "json"}
            if lang:
                fields["language"] = lang
            send = transport or _post_multipart
            data = send(url, fields, "file", f"talk.{ext}", audio, mime,
                        {"Authorization": f"Bearer {key}"})
            text = data.get("text", "")
        if not str(text).strip():
            raise ValueError("I did not hear words: tap Talk and try again")
        return {"text": str(text).strip(), "provider": provider,
                "brain": PROVIDERS[provider]["name"]}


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
            raise ValueError(
                "the brain refused that key or model"
                + (f": {detail}" if detail else
                   ": check the key and model, then try again"))
        if exc.code == 429:
            raise ValueError("the brain says rate limit or billing "
                             "limit: check your provider account")
        raise ValueError(f"the brain answered {exc.code}"
                         + (f": {detail}" if detail else ""))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"could not reach the brain ({exc})")


def _post_multipart(url, fields, file_field, filename, data, mime, headers):
    boundary = "aanvi-" + secrets.token_hex(16)
    chunks = []
    for name, value in fields.items():
        chunks.append(
            f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="{name}"\r\n\r\n{value}\r\n'.encode())
    chunks.append(
        f"--{boundary}\r\nContent-Disposition: form-data; "
        f'name="{file_field}"; filename="{filename}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode())
    chunks.append(data)
    chunks.append(f"\r\n--{boundary}--\r\n".encode())
    request = urllib.request.Request(
        url, data=b"".join(chunks),
        headers={"Content-Type":
                 f"multipart/form-data; boundary={boundary}", **headers},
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
            raise ValueError(
                "the listening brain refused that key"
                + (f": {detail}" if detail else ": check it in PROFILE"))
        if exc.code == 429:
            raise ValueError("listening limit reached: try again later "
                             "or type instead")
        raise ValueError(f"listening failed ({exc.code}): type instead")
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ValueError(f"could not reach listening service ({exc})")
