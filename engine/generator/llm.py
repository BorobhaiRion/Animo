"""Start and talk to a local llama.cpp server."""

from __future__ import annotations

import contextlib
import http.client
import json
import os
import secrets
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from .process import Cancel, Child

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = Path(os.environ.get("CLAW_RUNTIME") or ROOT / ".runtime")  # comes with the app: Python, Manim, llama.cpp
DATA = Path(os.environ.get("CLAW_DATA") or RUNTIME)  # belongs to the user: models, settings, logs. An update never touches it
REGISTRY = ROOT / "models/registry.json"


@dataclass
class Reply:
    text: str
    seconds: float
    prompt_tokens: int
    tokens: int
    finished: bool


class LocalModel:
    """A llama.cpp server on a private port. Use it as a context manager."""

    def __init__(self, model_id: str, gpu: bool = False, log: Path | None = None):
        from .models import find

        self.info = find(model_id)
        self.id = model_id
        self.gpu = gpu
        self.key = secrets.token_hex(16)
        self.log = log or DATA / "logs" / f"{model_id}.log"
        self.process: Child | None = None
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]

    def __enter__(self) -> "LocalModel":
        path = DATA / "models" / self.info["file"]
        if not path.exists():
            raise FileNotFoundError(f"{path.name} is not downloaded. Run: python tools/setup_engine.py model {self.id}")
        self.log.parent.mkdir(parents=True, exist_ok=True)
        cores = max(2, (os.cpu_count() or 4) // 2)
        command = [
            RUNTIME / "llama/llama-server.exe", "--model", path, "--host", "127.0.0.1", "--port", self.port,
            "--ctx-size", self.info["context"], "--parallel", 1, "--threads", cores,
            "--gpu-layers", "auto" if self.gpu else 0, "--jinja", "--no-webui",
            # Repairs mostly repeat the earlier code, so guess it from the conversation.
            "--spec-type", "ngram-simple",
        ]
        environment = {**os.environ, "LLAMA_API_KEY": self.key}  # not on the command line, where others can read it
        self._log_handle = self.log.open("w", encoding="utf-8")
        self.process = Child(command, self._log_handle, env=environment).__enter__()
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f"llama-server stopped while loading. See {self.log}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2) as r:
                    if r.status == 200:
                        return self
            except (urllib.error.URLError, ConnectionError, TimeoutError):
                time.sleep(0.5)
        self.__exit__()
        raise TimeoutError("The model took more than 3 minutes to load.")

    def __exit__(self, *_) -> None:
        if self.process:
            self.process.__exit__()
            self._log_handle.close()
            self.process = None

    def chat(self, messages: list[dict], seed: int = 0, temperature: float = 0.3, max_tokens: int = 2200,
             schema: dict | None = None, timeout: float = 900, cancel: Cancel | None = None,
             on_text: Callable[[str], None] | None = None) -> Reply:
        """Send a conversation. ``on_text`` receives the whole reply so far each time it grows."""
        body = {
            "messages": messages, "seed": seed, "temperature": temperature, "top_p": 0.95, "max_tokens": max_tokens,
            "cache_prompt": True, "stream": True, "stream_options": {"include_usage": True},
        }
        if self.info.get("thinking_switch"):  # models without this switch return an empty answer
            body["chat_template_kwargs"] = {"enable_thinking": False}
        if schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "plan", "schema": schema}}
        started = time.monotonic()
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        text, usage, reason = "", {}, None
        try:
            # Closing the connection is how llama.cpp learns that it should stop writing.
            with cancel.on_cancel(connection.close) if cancel else contextlib.nullcontext():
                connection.request("POST", "/v1/chat/completions", json.dumps(body),
                                   {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
                response = connection.getresponse()
                if response.status != 200:
                    raise RuntimeError(f"The model answered with an error: {response.read()[:300].decode('utf-8', 'replace')}")
                for line in response:
                    if cancel:
                        cancel.check()
                    if not line.startswith(b"data: ") or line.strip() == b"data: [DONE]":
                        continue
                    chunk = json.loads(line[6:])
                    usage = chunk.get("usage") or usage
                    for choice in chunk.get("choices", []):
                        reason = choice.get("finish_reason") or reason
                        if piece := choice.get("delta", {}).get("content"):
                            text += piece
                            if on_text:
                                on_text(text)
        except (OSError, http.client.HTTPException, AttributeError, ValueError):
            if cancel:
                cancel.check()  # a closed connection after cancel is not an error
            raise
        finally:
            connection.close()
        return Reply(text, time.monotonic() - started, usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0), reason == "stop")
