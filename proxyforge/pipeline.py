"""
Request/Response Pipeline - Modular middleware pipeline for request transformation
Supports chaining multiple processors for request and response modification
"""

import re
import time
import json
from urllib.parse import urlparse


class PipelineContext:
    """Context object passed through the pipeline."""

    def __init__(self, request=None, response=None, url="", method="GET", headers=None,
                 response_headers=None, response_body=b"", status_code=200):
        self.request = request
        self.response = response
        self.url = url
        self.method = method
        self.headers = headers or {}
        self.response_headers = response_headers or {}
        self.response_body = response_body if isinstance(response_body, bytes) else b""
        self.status_code = status_code
        self.modified = False
        self.blocked = False
        self.redirect_url = None
        self.metadata = {
            "start_time": time.time(),
            "end_time": None,
            "processing_time": 0,
            "processors_applied": [],
            "original_size": 0,
            "modified_size": 0,
        }

    def mark_processed(self, processor_name):
        """Mark that a processor has been applied."""
        self.metadata["processors_applied"].append(processor_name)
        self.modified = True

    def finish(self):
        """Mark processing as finished."""
        self.metadata["end_time"] = time.time()
        self.metadata["processing_time"] = (
            self.metadata["end_time"] - self.metadata["start_time"]
        )


class PipelineProcessor:
    """Base class for pipeline processors."""

    name = "base"

    def process_request(self, context):
        """Process incoming request. Override in subclass."""
        return context

    def process_response(self, context):
        """Process outgoing response. Override in subclass."""
        return context


class HeaderModifier(PipelineProcessor):
    """Remove and add HTTP headers."""

    name = "header_modifier"

    def __init__(self, remove_headers=None, add_headers=None):
        self.remove_headers = [h.lower() for h in (remove_headers or [])]
        self.add_headers = add_headers or {}

    def process_response(self, context):
        # Remove specified headers
        keys_to_remove = []
        for key in context.response_headers:
            if key.lower() in self.remove_headers:
                keys_to_remove.append(key)
        for key in keys_to_remove:
            del context.response_headers[key]

        # Add specified headers
        for key, value in self.add_headers.items():
            context.response_headers[key] = value

        if keys_to_remove or self.add_headers:
            context.mark_processed(self.name)
        return context


class CorsBypass(PipelineProcessor):
    """Add CORS headers to allow cross-origin requests."""

    name = "cors_bypass"

    def process_response(self, context):
        cors_headers = {
            "access-control-allow-origin": "*",
            "access-control-allow-methods": "GET, POST, PUT, DELETE, PATCH, OPTIONS, HEAD",
            "access-control-allow-headers": "Content-Type, Authorization, X-Requested-With, Accept, Origin",
            "access-control-allow-credentials": "true",
            "access-control-expose-headers": "Content-Length, Content-Type",
            "access-control-max-age": "86400",
        }
        context.response_headers.update(cors_headers)
        context.mark_processed(self.name)
        return context


class CspRemover(PipelineProcessor):
    """Remove Content-Security-Policy headers."""

    name = "csp_remover"

    CSP_HEADERS = [
        "content-security-policy",
        "content-security-policy-report-only",
        "x-content-security-policy",
        "x-webkit-csp",
    ]

    def process_response(self, context):
        keys_to_remove = []
        for key in context.response_headers:
            if key.lower() in self.CSP_HEADERS:
                keys_to_remove.append(key)
        for key in keys_to_remove:
            del context.response_headers[key]
        if keys_to_remove:
            context.mark_processed(self.name)
        return context


class ScriptInjector(PipelineProcessor):
    """Inject JavaScript into HTML responses."""

    name = "script_injector"

    def __init__(self, script=""):
        self.script = script

    def process_response(self, context):
        content_type = context.response_headers.get("content-type", "")
        if "text/html" not in content_type:
            return context

        try:
            body = context.response_body.decode("utf-8", errors="replace")
        except (UnicodeDecodeError, AttributeError):
            return context

        inject_tag = f"\n<script>{self.script}</script>\n"

        # Try to inject before </head> or </body>
        if "</head>" in body.lower():
            pattern = re.compile(r"</head>", re.IGNORECASE)
            body = pattern.sub(inject_tag + "</head>", body, count=1)
        elif "</body>" in body.lower():
            pattern = re.compile(r"</body>", re.IGNORECASE)
            body = pattern.sub(inject_tag + "</body>", body, count=1)
        else:
            body += inject_tag

        context.response_body = body.encode("utf-8")
        context.mark_processed(self.name)
        return context


class UserAgentModifier(PipelineProcessor):
    """Modify User-Agent header."""

    name = "user_agent_modifier"

    def __init__(self, user_agent=""):
        self.user_agent = user_agent

    def process_request(self, context):
        if self.user_agent:
            context.headers["User-Agent"] = self.user_agent
            context.mark_processed(self.name)
        return context


class RequestBlocker(PipelineProcessor):
    """Block requests matching certain patterns."""

    name = "request_blocker"

    def __init__(self, blocked_patterns=None):
        self.blocked_patterns = [re.compile(p) for p in (blocked_patterns or [])]

    def process_request(self, context):
        for pattern in self.blocked_patterns:
            if pattern.search(context.url):
                context.blocked = True
                context.mark_processed(self.name)
                break
        return context


class RequestRedirector(PipelineProcessor):
    """Redirect requests to a different URL."""

    name = "request_redirector"

    def __init__(self, redirect_map=None):
        self.redirect_map = redirect_map or {}

    def process_request(self, context):
        for pattern, target in self.redirect_map.items():
            if re.search(pattern, context.url):
                context.redirect_url = target
                context.mark_processed(self.name)
                break
        return context


class Pipeline:
    """Request/Response processing pipeline."""

    def __init__(self):
        self.request_processors = []
        self.response_processors = []

    def add_processor(self, processor, stage="both"):
        """Add a processor to the pipeline."""
        if stage in ("request", "both"):
            self.request_processors.append(processor)
        if stage in ("response", "both"):
            self.response_processors.append(processor)

    def remove_processor(self, name):
        """Remove a processor by name."""
        self.request_processors = [p for p in self.request_processors if p.name != name]
        self.response_processors = [p for p in self.response_processors if p.name != name]

    def process_request(self, context):
        """Process a request through all request processors."""
        for processor in self.request_processors:
            context = processor.process_request(context)
            if context.blocked or context.redirect_url:
                break
        return context

    def process_response(self, context):
        """Process a response through all response processors."""
        for processor in self.response_processors:
            context = processor.process_response(context)
        context.finish()
        return context

    def list_processors(self):
        """List all processors in the pipeline."""
        print("\n🔧 Pipeline Processors\n")
        print("  Request Processors:")
        if self.request_processors:
            for p in self.request_processors:
                print(f"    • {p.name}")
        else:
            print("    (none)")

        print("\n  Response Processors:")
        if self.response_processors:
            for p in self.response_processors:
                print(f"    • {p.name}")
        else:
            print("    (none)")
        print()

    def build_from_actions(self, actions):
        """Build pipeline processors from rule actions."""
        # Clear existing processors
        self.request_processors = []
        self.response_processors = []

        # Header modifier
        if actions.get("remove_headers") or actions.get("add_headers"):
            self.add_processor(
                HeaderModifier(
                    remove_headers=actions.get("remove_headers", []),
                    add_headers=actions.get("add_headers", {}),
                ),
                stage="response",
            )

        # CORS bypass
        if actions.get("add_headers", {}).get("access-control-allow-origin"):
            self.add_processor(CorsBypass(), stage="response")

        # CSP remover
        if any("content-security-policy" in h.lower() for h in actions.get("remove_headers", [])):
            self.add_processor(CspRemover(), stage="response")

        # Script injector
        if actions.get("inject_script"):
            self.add_processor(
                ScriptInjector(script=actions["inject_script"]),
                stage="response",
            )

        # User agent modifier
        if actions.get("custom_user_agent"):
            self.add_processor(
                UserAgentModifier(user_agent=actions["custom_user_agent"]),
                stage="request",
            )

        return self
