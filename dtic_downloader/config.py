"""Configuration management — YAML config with CLI overrides."""

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class Config:
    output_dir: str = "output"
    database_path: str = "theses.db"
    download_concurrency: int = 5
    rate_limit_delay: float = 1.5  # seconds between requests
    user_agent: str = "DTICThesisCollector/1.0 (research)"
    max_retries: int = 3
    retry_backoff: float = 2.0
    log_level: str = "INFO"
    search_base_url: str = "https://discover.dtic.mil"
    apps_base_url: str = "https://apps.dtic.mil"
    request_timeout: int = 30

    @classmethod
    def load(cls, config_path: str | None = None) -> "Config":
        """Load config from YAML file, falling back to defaults."""
        data = {}
        paths_to_try = [
            config_path,
            os.environ.get("DTIC_CONFIG"),
            "config.yaml",
            str(Path.home() / ".dtic_downloader" / "config.yaml"),
        ]
        for p in paths_to_try:
            if p and os.path.isfile(p):
                with open(p) as f:
                    data = yaml.safe_load(f) or {}
                break
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})

    def save(self, config_path: str = "config.yaml"):
        """Save current config to YAML."""
        from dataclasses import asdict

        with open(config_path, "w") as f:
            yaml.dump(asdict(self), f, default_flow_style=False)
