"""
Proxy Server - Core HTTP/HTTPS proxy engine
Handles request forwarding, response modification, and rule application
"""

import os
import sys
import ssl
import socket
import threading
import http.server
import http.client
import urllib.parse
import urllib.error
import time
import json
from datetime import datetime

from .config import ConfigManager
from .rules import RuleEngine
from .pipeline import Pipeline, PipelineContext
from .recorder import RequestRecorder
from .utils import (
    print_banner, print_info, print_success, print_warning, print_error,
    colorize, Colors, format_bytes, format_duration, truncate_string,
    normalize_url, extract_domain, is_binary_content, should_record,
)


class ProxyRequestHandler(http.server.BaseHTTPRequestHandler):
    """Handle incoming proxy requests."""

    # Class-level shared state (set by ProxyServer)
    rule_engine = None
    pipeline = None
    recorder = None
    config = None
    verbose = False
    request_count = 0
    lock = threading.Lock()
    stats = {
        "total_requests": 0,
        "total_bytes": 0,
        "total_errors": 0,
        "start_time": None,
        "blocked": 0,
    }

    def log_message(self, format, *args):
        """Override default logging to use our custom format."""
        if self.verbose:
            timestamp = datetime.now().strftime("%H:%M:%S")
            method = args[1] if len(args) > 1 else "?"
            url = args[2] if len(args) > 2 else "?"
            status = args[0] if args(args) else "?"
            print(f"  {colorize(timestamp, Colors.DIM)} {method} {truncate_string(url, 50)} → {status}")

    def do_CONNECT(self):
        """Handle HTTPS CONNECT tunneling."""
        host_port = self.path.split(":", 1)
        host = host_port[0]
        port = int(host_port[1]) if len(host_port) > 1 else 443

        # Evaluate rules
        url = f"https://{self.path}"
        actions, matched_rules = self.rule_engine.evaluate(url)

        if actions.get("block"):
            self.send_error(403, "Blocked by ProxyForge rules")
            with self.lock:
                self.stats["blocked"] += 1
            return

        try:
            # Connect to remote server
            remote_socket = socket.create_connection((host, port), timeout=self.config.get("proxy", "timeout", 30))

            # Send 200 Connection Established
            self.send_response(200, "Connection Established")
            self.end_headers()

            # Start bidirectional tunneling
            self._tunnel(remote_socket)

        except Exception as e:
            if self.verbose:
                print_error(f"CONNECT tunnel error for {host}:{port}: {e}")
            self.send_error(502, f"Bad Gateway: {e}")
            with self.lock:
                self.stats["total_errors"] += 1

    def _tunnel(self, remote_socket):
        """Handle bidirectional SSL tunneling."""
        # Wrap with SSL
        try:
            ssl_context = ssl.create_default_context()
            if not self.config.get("proxy", "ssl_verify", True):
                ssl_context.check_hostname = False
                ssl_context.verify_mode = ssl.CERT_NONE
            remote_socket = ssl_context.wrap_socket(remote_socket, server_hostname=self.path.split(":")[0])
        except ssl.SSLError:
            pass

        # Bidirectional copy
        sockets = [self.connection, remote_socket]
        timeout = self.config.get("proxy", "timeout", 30)

        while True:
            import select
            readable, _, _ = select.select(sockets, [], [], timeout)
            if not readable:
                break

            for sock in readable:
                try:
                    data = sock.recv(65536)
                    if not data:
                        raise ConnectionError("Connection closed")

                    # Forward to the other socket
                    other = remote_socket if sock is self.connection else self.connection
                    other.sendall(data)

                    with self.lock:
                        self.stats["total_bytes"] += len(data)

                except Exception:
                    remote_socket.close()
                    self.connection.close()
                    return

    def _proxy_request(self):
        """Common logic for proxying HTTP requests."""
        start_time = time.time()

        # Parse target URL
        parsed = urllib.parse.urlparse(self.path)
        if not parsed.netloc:
            # Relative URL, use Host header
            host = self.headers.get("Host", "")
            self.path = f"http://{host}{self.path}"
            parsed = urllib.parse.urlparse(self.path)

        target_host = parsed.hostname
        target_port = parsed.port or 80
        target_path = parsed.path or "/"
        if parsed.query:
            target_path += f"?{parsed.query}"

        url = f"{parsed.scheme}://{parsed.netloc}{target_path}"

        # Evaluate rules
        actions, matched_rules = self.rule_engine.evaluate(url)

        if actions.get("block"):
            self.send_response(403)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"Blocked by ProxyForge rules")
            with self.lock:
                self.stats["blocked"] += 1
                self.stats["total_requests"] += 1
            if self.verbose:
                print(f"  {colorize('⛔', Colors.RED)} BLOCKED {truncate_string(url, 50)}")
            return

        if actions.get("redirect"):
            redirect_url = actions["redirect"]
            self.send_response(302)
            self.send_header("Location", redirect_url)
            self.end_headers()
            with self.lock:
                self.stats["total_requests"] += 1
            if self.verbose:
                print(f"  {colorize('↪️', Colors.YELLOW)} REDIRECT {truncate_string(url, 50)} → {redirect_url}")
            return

        # Read request body
        content_length = int(self.headers.get("Content-Length", 0))
        request_body = self.rfile.read(content_length) if content_length > 0 else b""

        # Build request headers
        request_headers = {}
        for key, value in self.headers.items():
            # Skip hop-by-hop headers
            if key.lower() in ("connection", "keep-alive", "proxy-authenticate",
                               "proxy-authorization", "te", "trailers",
                               "transfer-encoding", "upgrade"):
                continue
            request_headers[key] = value

        # Apply custom user agent
        if actions.get("custom_user_agent"):
            request_headers["User-Agent"] = actions["custom_user_agent"]

        # Forward request
        response_headers = {}
        response_body = b""
        status_code = 200
        error = None

        try:
            conn = http.client.HTTPConnection(target_host, target_port, timeout=self.config.get("proxy", "timeout", 30))
            conn.request(self.command, target_path, body=request_body, headers=request_headers)
            resp = conn.getresponse()

            status_code = resp.status
            response_body = resp.read()

            # Get response headers
            for key, value in resp.getheaders():
                response_headers[key] = value

            conn.close()

        except Exception as e:
            error = str(e)
            status_code = 502
            response_body = f"ProxyForge Error: {e}".encode("utf-8")
            response_headers = {"Content-Type": "text/plain"}
            with self.lock:
                self.stats["total_errors"] += 1

        # Apply response pipeline
        context = PipelineContext(
            url=url,
            method=self.command,
            headers=request_headers,
            response_headers=dict(response_headers),
            response_body=response_body,
            status_code=status_code,
        )
        context = self.pipeline.process_response(context)

        # Send response
        self.send_response(context.status_code)
        for key, value in context.response_headers.items():
            if key.lower() not in ("transfer-encoding", "connection", "keep-alive"):
                self.send_header(key, value)

        # Update content-length after modifications
        if context.modified:
            self.send_header("Content-Length", str(len(context.response_body)))
            # Add ProxyForge marker
            self.send_header("X-ProxyForge", "active")
        self.end_headers()
        self.wfile.write(context.response_body)

        # Update stats
        elapsed = time.time() - start_time
        with self.lock:
            self.stats["total_requests"] += 1
            self.stats["total_bytes"] += len(request_body) + len(context.response_body)
            if not self.stats["start_time"]:
                self.stats["start_time"] = datetime.now().isoformat()

        # Record if enabled
        if self.recorder:
            content_type = context.response_headers.get("content-type", "")
            filter_ext = self.config.get("recorder", "filter_extensions", [])
            if should_record(content_type, filter_ext):
                self.recorder.record(
                    url=url,
                    method=self.command,
                    request_headers=request_headers,
                    response_headers=context.response_headers,
                    status_code=context.status_code,
                    request_body=request_body,
                    response_body=context.response_body,
                    elapsed=elapsed,
                    error=error,
                )

        # Log
        if self.verbose:
            emoji = "✅" if str(status_code).startswith("2") else "⚠️" if str(status_code).startswith("3") else "❌"
            color = Colors.GREEN if str(status_code).startswith("2") else Colors.YELLOW if str(status_code).startswith("3") else Colors.RED
            print(f"  {emoji} {self.command} {truncate_string(url, 45)} → {colorize(str(status_code), color)} {format_duration(elapsed)}")
            if context.metadata.get("processors_applied"):
                procs = ", ".join(context.metadata["processors_applied"])
                print(f"     {colorize(f'Pipeline: {procs}', Colors.DIM)}")

    def do_GET(self):
        self._proxy_request()

    def do_POST(self):
        self._proxy_request()

    def do_PUT(self):
        self._proxy_request()

    def do_DELETE(self):
        self._proxy_request()

    def do_PATCH(self):
        self._proxy_request()

    def do_HEAD(self):
        self._proxy_request()

    def do_OPTIONS(self):
        self._proxy_request()


class ProxyServer:
    """HTTP/HTTPS Proxy Server."""

    def __init__(self, host="127.0.0.1", port=8080, config=None, verbose=False, record=False):
        self.host = host
        self.port = port
        self.config = config or ConfigManager()
        self.verbose = verbose
        self.record = record

        # Initialize components
        self.rule_engine = RuleEngine()
        self.pipeline = Pipeline()
        self.recorder = None

        if record:
            self.recorder = RequestRecorder(save_dir=self.config.get("recorder", "save_dir"))

        # Configure handler
        ProxyRequestHandler.rule_engine = self.rule_engine
        ProxyRequestHandler.pipeline = self.pipeline
        ProxyRequestHandler.recorder = self.recorder
        ProxyRequestHandler.config = self.config
        ProxyRequestHandler.verbose = verbose

        self._server = None

    def start(self):
        """Start the proxy server."""
        print_banner()

        # Validate config
        errors = self.config.validate()
        if errors:
            for err in errors:
                print_error(f"Config error: {err}")
            return

        # Create server
        try:
            self._server = http.server.HTTPServer(
                (self.host, self.port),
                ProxyRequestHandler,
            )
        except OSError as e:
            print_error(f"Failed to start server on {self.host}:{self.port}: {e}")
            return

        # Print startup info
        print_success(f"Proxy server running on {colorize(f'http://{self.host}:{self.port}', Colors.BOLD + Colors.CYAN)}")
        print_info(f"CORS bypass: {'enabled' if self.config.get('rules', 'cors_enabled') else 'disabled'}")
        print_info(f"CSP removal: {'enabled' if self.config.get('rules', 'csp_enabled') else 'disabled'}")
        print_info(f"Request recording: {'enabled' if self.record else 'disabled'}")
        print_info(f"Verbose logging: {'enabled' if self.verbose else 'disabled'}")
        print()

        # Print usage
        print(f"  {colorize('Usage:', Colors.BOLD)}")
        print(f"  Set HTTP proxy:  {colorize(f'export http_proxy=http://{self.host}:{self.port}', Colors.CYAN)}")
        print(f"  Set HTTPS proxy: {colorize(f'export https_proxy=http://{self.host}:{self.port}', Colors.CYAN)}")
        print(f"  Browser proxy:   {colorize(f'http://{self.host}:{self.port}', Colors.CYAN)}")
        print()
        print(f"  {colorize('Press Ctrl+C to stop.', Colors.DIM)}")
        print()

        # Start stats thread
        if self.verbose:
            stats_thread = threading.Thread(target=self._stats_printer, daemon=True)
            stats_thread.start()

        try:
            self._server.serve_forever()
        except KeyboardInterrupt:
            print(f"\n\n  {colorize('🛑 Shutting down...', Colors.YELLOW)}")
            if self.recorder:
                self.recorder.save()
                print_success(f"Session saved: {self.recorder.session_name}")
            self._server.shutdown()
            self._print_final_stats()
            print()

    def _stats_printer(self):
        """Periodically print stats."""
        while True:
            time.sleep(30)
            with ProxyRequestHandler.lock:
                stats = dict(ProxyRequestHandler.stats)
            if stats["total_requests"] > 0:
                print(f"\n  {colorize('📊', Colors.CYAN)} Requests: {stats['total_requests']} | "
                      f"Bytes: {format_bytes(stats['total_bytes'])} | "
                      f"Errors: {stats['total_errors']} | "
                      f"Blocked: {stats['blocked']}\n")

    def _print_final_stats(self):
        """Print final statistics on shutdown."""
        with ProxyRequestHandler.lock:
            stats = dict(ProxyRequestHandler.stats)

        print(f"\n  {colorize('📊 Final Statistics:', Colors.BOLD)}")
        print(f"  {'─' * 40}")
        print(f"  Total Requests:     {stats['total_requests']:,}")
        print(f"  Total Data:         {format_bytes(stats['total_bytes'])}")
        print(f"  Errors:             {stats['total_errors']}")
        print(f"  Blocked:            {stats['blocked']}")
        if stats['total_requests'] > 0:
            error_rate = (stats['total_errors'] / stats['total_requests']) * 100
            print(f"  Error Rate:         {error_rate:.1f}%")
