"""
Utility Functions - Common helpers used across ProxyForge modules
"""

import os
import re
import sys
import json
import time
import socket
from datetime import datetime
from urllib.parse import urlparse, urlunparse


# ANSI color codes
class Colors:
    """Terminal color codes."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"


def colorize(text, color):
    """Apply color to text if terminal supports it."""
    if sys.stdout.isatty() and os.environ.get("NO_COLOR") is None:
        return f"{color}{text}{Colors.RESET}"
    return text


def print_banner():
    """Print ProxyForge startup banner."""
    banner = f"""
{colorize('╔══════════════════════════════════════════════════════════════╗', Colors.CYAN)}
{colorize('║', Colors.CYAN)}                                                              {colorize('║', Colors.CYAN)}
{colorize('║', Colors.CYAN)}   {colorize('🌐 ProxyForge', Colors.BOLD + Colors.CYAN)} - Lightweight Intelligent Web Proxy Engine        {colorize('║', Colors.CYAN)}
{colorize('║', Colors.CYAN)}   {colorize('   轻量级智能Web代理引擎CLI工具', Colors.DIM)}                            {colorize('║', Colors.CYAN)}
{colorize('║', Colors.CYAN)}                                                              {colorize('║', Colors.CYAN)}
{colorize('║', Colors.CYAN)}   {colorize('Zero Dependencies', Colors.GREEN)}  │  {colorize('Regex Rules', Colors.GREEN)}  │  {colorize('Pipeline', Colors.GREEN)}  │  {colorize('Recorder', Colors.GREEN)}  {colorize('║', Colors.CYAN)}
{colorize('║', Colors.CYAN)}                                                              {colorize('║', Colors.CYAN)}
{colorize('╚══════════════════════════════════════════════════════════════╝', Colors.CYAN)}
"""
    print(banner)


def print_info(msg):
    """Print info message."""
    print(f"  ℹ️  {colorize(msg, Colors.BLUE)}")


def print_success(msg):
    """Print success message."""
    print(f"  ✅ {colorize(msg, Colors.GREEN)}")


def print_warning(msg):
    """Print warning message."""
    print(f"  ⚠️  {colorize(msg, Colors.YELLOW)}")


def print_error(msg):
    """Print error message."""
    print(f"  ❌ {colorize(msg, Colors.RED)}")


def format_timestamp(ts=None):
    """Format timestamp for display."""
    if ts is None:
        ts = datetime.now()
    if isinstance(ts, str):
        try:
            ts = datetime.fromisoformat(ts)
        except ValueError:
            return ts
    return ts.strftime("%Y-%m-%d %H:%M:%S")


def format_bytes(size):
    """Format bytes to human-readable string."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def format_duration(seconds):
    """Format duration in human-readable format."""
    if seconds < 0.001:
        return f"{seconds*1000000:.0f}μs"
    elif seconds < 1:
        return f"{seconds*1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    else:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.0f}s"


def is_binary_content(content_type):
    """Check if content type indicates binary content."""
    binary_types = [
        "image/", "video/", "audio/", "application/octet-stream",
        "application/pdf", "application/zip", "application/x-gzip",
        "font/", "application/font", "application/wasm",
    ]
    return any(ct in content_type.lower() for ct in binary_types)


def should_record(content_type, filter_extensions=None):
    """Check if a request should be recorded based on content type."""
    if filter_extensions is None:
        return True
    binary_types = ["image/", "font/", "application/octet-stream", "application/x-font"]
    return not any(ct in content_type.lower() for ct in binary_types)


def find_available_port(host="127.0.0.1", start=8080, end=9000):
    """Find an available port in the given range."""
    for port in range(start, end):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.1)
                result = s.connect_ex((host, port))
                if result != 0:
                    return port
        except OSError:
            continue
    return None


def normalize_url(url):
    """Normalize a URL for consistent handling."""
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    return url


def extract_domain(url):
    """Extract domain from URL."""
    parsed = urlparse(url)
    return parsed.hostname or ""


def truncate_string(s, max_length=80, suffix="..."):
    """Truncate a string to max length."""
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix


def get_terminal_size():
    """Get terminal size (width, height)."""
    try:
        size = os.get_terminal_size()
        return size.columns, size.lines
    except OSError:
        return 80, 24
