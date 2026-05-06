"""
Configuration Manager - Load, validate, and manage proxy configuration
Supports TOML-like config files (parsed as INI for zero-dependency)
"""

import os
import json
import configparser
from datetime import datetime


DEFAULT_CONFIG = {
    "proxy": {
        "host": "127.0.0.1",
        "port": 8080,
        "timeout": 30,
        "max_retries": 3,
        "buffer_size": 65536,
        "ssl_verify": True,
    },
    "rules": {
        "default_mode": "passthrough",
        "cors_enabled": True,
        "csp_enabled": True,
        "auto_detect": True,
    },
    "headers": {
        "remove_cors": True,
        "remove_csp": True,
        "custom_user_agent": "",
        "forward_for": True,
        "inject_headers": {},
    },
    "recorder": {
        "enabled": False,
        "session_prefix": "session",
        "save_dir": ".proxyforge/sessions",
        "max_sessions": 50,
        "filter_extensions": [".jpg", ".jpeg", ".png", ".gif", ".ico", ".woff", ".woff2", ".ttf"],
    },
    "dashboard": {
        "refresh_interval": 1.0,
        "show_requests": True,
        "show_bandwidth": True,
        "show_errors": True,
    },
    "logging": {
        "level": "INFO",
        "log_file": "",
        "log_format": "%(asctime)s [%(levelname)s] %(message)s",
        "color_enabled": True,
    },
}


class ConfigManager:
    """Manage proxy configuration with file loading and validation."""

    def __init__(self, config_path=None):
        self.config = dict(DEFAULT_CONFIG)
        self.config_path = config_path
        if config_path and os.path.exists(config_path):
            self._load_config(config_path)
        self._ensure_dirs()

    def _load_config(self, path):
        """Load configuration from file (JSON format for zero-dependency)."""
        try:
            with open(path, "r", encoding="utf-8") as f:
                if path.endswith(".json"):
                    user_config = json.load(f)
                else:
                    # Fallback: try JSON parse for any file
                    content = f.read()
                    user_config = json.loads(content)
            self._merge_config(self.config, user_config)
        except (json.JSONDecodeError, IOError) as e:
            print(f"⚠️  Warning: Failed to load config from {path}: {e}")
            print("   Using default configuration.")

    def _merge_config(self, base, override):
        """Deep merge override config into base config."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value

    def _ensure_dirs(self):
        """Ensure required directories exist."""
        save_dir = self.config["recorder"]["save_dir"]
        if not os.path.isabs(save_dir):
            save_dir = os.path.join(os.path.expanduser("~"), save_dir)
        os.makedirs(save_dir, exist_ok=True)
        self.config["recorder"]["save_dir"] = save_dir

    def get(self, section, key, default=None):
        """Get a configuration value."""
        return self.config.get(section, {}).get(key, default)

    def set(self, section, key, value):
        """Set a configuration value."""
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = value

    def save(self, path=None):
        """Save current configuration to file."""
        save_path = path or self.config_path
        if not save_path:
            save_path = os.path.join(os.path.expanduser("~"), ".proxyforge", "config.json")
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        with open(save_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
        return save_path

    def to_dict(self):
        """Return configuration as dictionary."""
        return dict(self.config)

    def validate(self):
        """Validate configuration values."""
        errors = []
        port = self.get("proxy", "port")
        if not isinstance(port, int) or not (1 <= port <= 65535):
            errors.append(f"Invalid port: {port}")

        timeout = self.get("proxy", "timeout")
        if not isinstance(timeout, (int, float)) or timeout <= 0:
            errors.append(f"Invalid timeout: {timeout}")

        return errors

    def __repr__(self):
        return f"ConfigManager(path={self.config_path})"
