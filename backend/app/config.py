"""Application settings.

All secrets (API keys) are read from environment variables or a local `.env` file.
Nothing secret is ever hard-coded in the source tree.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MLP_",
        env_file=(BACKEND_DIR / ".env", BACKEND_DIR.parent / ".env"),
        extra="ignore",
    )

    # --- storage -----------------------------------------------------------
    data_dir: Path = BACKEND_DIR / "data"
    database_url: str | None = None  # default: sqlite file inside data_dir

    # --- AI providers ------------------------------------------------------
    # auto: anthropic if ANTHROPIC_API_KEY is set, else openai_compatible if a
    # base URL is set, else mock.
    llm_provider: Literal["auto", "mock", "anthropic", "openai_compatible"] = "auto"

    anthropic_api_key: str | None = Field(
        default=None, validation_alias=AliasChoices("ANTHROPIC_API_KEY", "MLP_ANTHROPIC_API_KEY")
    )
    anthropic_model: str = "claude-opus-5-5"
    anthropic_effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    # Server-side refusal fallback (Anthropic beta). Set to "" to disable.
    anthropic_fallbacks: str = "default"

    # Any OpenAI-compatible chat completions endpoint (Ollama, LM Studio, vLLM ...)
    openai_compat_base_url: str | None = None  # e.g. http://localhost:11434/v1
    openai_compat_api_key: str | None = None
    openai_compat_model: str = "llama3.1"

    llm_timeout_seconds: float = 120.0

    # --- TTS ---------------------------------------------------------------
    # auto: for each language use the first installed engine in `tts_engines`.
    tts_provider: Literal["auto", "piper", "say", "espeak", "none"] = "auto"
    tts_engines: str = "piper,say,espeak"  # preference order for "auto"
    piper_voices_dir: Path | None = None  # default: <data_dir>/piper-voices
    say_binary: str = "say"  # macOS only
    espeak_binary: str = "espeak-ng"
    ffmpeg_binary: str = "ffmpeg"

    # --- HTTP --------------------------------------------------------------
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return f"sqlite:///{(self.data_dir / 'mlp.db').as_posix()}"

    @property
    def resolved_piper_voices_dir(self) -> Path:
        return self.piper_voices_dir or self.data_dir / "piper-voices"

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.data_dir.mkdir(parents=True, exist_ok=True)
    s.audio_dir.mkdir(parents=True, exist_ok=True)
    return s
