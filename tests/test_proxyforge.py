"""Tests for ProxyForge - Core functionality verification."""

import unittest
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from proxyforge.rules import ProxyRule, RuleEngine
from proxyforge.pipeline import (
    Pipeline, PipelineContext, HeaderModifier, CorsBypass,
    CspRemover, ScriptInjector, UserAgentModifier, RequestBlocker,
)
from proxyforge.config import ConfigManager
from proxyforge.recorder import RequestRecorder
from proxyforge.utils import format_bytes, format_duration, truncate_string, normalize_url, extract_domain


class TestProxyRule(unittest.TestCase):
    """Test ProxyRule matching logic."""

    def test_domain_exact_match(self):
        rule = ProxyRule("test", "example.com", "domain")
        self.assertTrue(rule.matches("https://example.com/path"))
        self.assertTrue(rule.matches("https://example.com"))
        self.assertFalse(rule.matches("https://other.com"))

    def test_domain_wildcard_match(self):
        rule = ProxyRule("test", "*.example.com", "domain")
        self.assertTrue(rule.matches("https://api.example.com/path"))
        self.assertTrue(rule.matches("https://sub.example.com"))
        self.assertFalse(rule.matches("https://example.com"))

    def test_domain_subdomain_match(self):
        rule = ProxyRule("test", "example.com", "domain")
        self.assertTrue(rule.matches("https://sub.example.com/path"))

    def test_path_regex_match(self):
        rule = ProxyRule("test", r"/api/.*", "path")
        self.assertTrue(rule.matches("https://example.com/api/users"))
        self.assertTrue(rule.matches("https://example.com/api/v1/data"))
        self.assertFalse(rule.matches("https://example.com/web/page"))

    def test_full_regex_match(self):
        rule = ProxyRule("test", r"https://.*\.github\.com/.*", "regex")
        self.assertTrue(rule.matches("https://api.github.com/repos"))
        self.assertFalse(rule.matches("https://example.com"))

    def test_content_type_match(self):
        rule = ProxyRule("test", "application/json", "content_type")
        self.assertTrue(rule.matches("https://example.com", content_type="application/json; charset=utf-8"))
        self.assertFalse(rule.matches("https://example.com", content_type="text/html"))

    def test_disabled_rule(self):
        rule = ProxyRule("test", "example.com", "domain", enabled=False)
        self.assertFalse(rule.matches("https://example.com"))

    def test_serialization(self):
        rule = ProxyRule("test", "*.example.com", "domain", actions={"block": True}, priority=50)
        data = rule.to_dict()
        restored = ProxyRule.from_dict(data)
        self.assertEqual(restored.name, "test")
        self.assertEqual(restored.pattern, "*.example.com")
        self.assertEqual(restored.priority, 50)
        self.assertTrue(restored.matches("https://api.example.com"))


class TestRuleEngine(unittest.TestCase):
    """Test RuleEngine evaluation."""

    def test_builtin_rules_loaded(self):
        engine = RuleEngine()
        self.assertGreater(len(engine.rules), 0)

    def test_evaluate_cors(self):
        engine = RuleEngine()
        actions, matched = engine.evaluate("https://example.com/api")
        self.assertIn("access-control-allow-origin", actions["add_headers"])

    def test_evaluate_csp_removal(self):
        engine = RuleEngine()
        actions, matched = engine.evaluate("https://example.com")
        self.assertTrue(any("content-security-policy" in h.lower() for h in actions["remove_headers"]))

    def test_custom_rule(self):
        engine = RuleEngine()
        custom_rule = ProxyRule("block-ads", r".*\.ads\..*", "regex", actions={"block": True}, priority=200)
        engine.add_rule(custom_rule)
        actions, matched = engine.evaluate("https://cdn.ads.example.com/banner.js")
        self.assertTrue(actions["block"])


class TestPipeline(unittest.TestCase):
    """Test Pipeline processors."""

    def test_header_modifier_remove(self):
        proc = HeaderModifier(remove_headers=["x-frame-options", "content-security-policy"])
        ctx = PipelineContext(response_headers={
            "x-frame-options": "SAMEORIGIN",
            "content-type": "text/html",
            "content-security-policy": "default-src 'self'",
        })
        ctx = proc.process_response(ctx)
        self.assertNotIn("x-frame-options", ctx.response_headers)
        self.assertNotIn("content-security-policy", ctx.response_headers)
        self.assertIn("content-type", ctx.response_headers)

    def test_header_modifier_add(self):
        proc = HeaderModifier(add_headers={"x-custom": "value", "access-control-allow-origin": "*"})
        ctx = PipelineContext(response_headers={})
        ctx = proc.process_response(ctx)
        self.assertEqual(ctx.response_headers["x-custom"], "value")
        self.assertEqual(ctx.response_headers["access-control-allow-origin"], "*")

    def test_cors_bypass(self):
        proc = CorsBypass()
        ctx = PipelineContext(response_headers={})
        ctx = proc.process_response(ctx)
        self.assertEqual(ctx.response_headers["access-control-allow-origin"], "*")
        self.assertIn("GET", ctx.response_headers["access-control-allow-methods"])

    def test_csp_remover(self):
        proc = CspRemover()
        ctx = PipelineContext(response_headers={
            "content-security-policy": "default-src 'self'",
            "x-webkit-csp": "default-src 'self'",
            "content-type": "text/html",
        })
        ctx = proc.process_response(ctx)
        self.assertNotIn("content-security-policy", ctx.response_headers)
        self.assertNotIn("x-webkit-csp", ctx.response_headers)
        self.assertIn("content-type", ctx.response_headers)

    def test_script_injector_html(self):
        proc = ScriptInjector(script="console.log('injected');")
        ctx = PipelineContext(
            response_headers={"content-type": "text/html"},
            response_body=b"<html><head></head><body>Hello</body></html>",
        )
        ctx = proc.process_response(ctx)
        self.assertIn(b"console.log('injected');", ctx.response_body)
        self.assertIn(b"</head>", ctx.response_body)

    def test_script_injector_non_html(self):
        proc = ScriptInjector(script="console.log('injected');")
        ctx = PipelineContext(
            response_headers={"content-type": "application/json"},
            response_body=b'{"key": "value"}',
        )
        ctx = proc.process_response(ctx)
        self.assertEqual(ctx.response_body, b'{"key": "value"}')

    def test_user_agent_modifier(self):
        proc = UserAgentModifier(user_agent="CustomBot/1.0")
        ctx = PipelineContext(headers={"User-Agent": "Original/1.0"})
        ctx = proc.process_request(ctx)
        self.assertEqual(ctx.headers["User-Agent"], "CustomBot/1.0")

    def test_request_blocker(self):
        proc = RequestBlocker(blocked_patterns=[r"\.ads\."])
        ctx = PipelineContext(url="https://cdn.ads.example.com/banner.js")
        ctx = proc.process_request(ctx)
        self.assertTrue(ctx.blocked)

        ctx2 = PipelineContext(url="https://example.com/page")
        ctx2 = proc.process_request(ctx2)
        self.assertFalse(ctx2.blocked)

    def test_pipeline_build_from_actions(self):
        pipeline = Pipeline()
        actions = {
            "remove_headers": ["content-security-policy"],
            "add_headers": {"access-control-allow-origin": "*"},
            "inject_script": "console.log('test');",
            "custom_user_agent": "TestBot/1.0",
        }
        pipeline.build_from_actions(actions)
        self.assertGreater(len(pipeline.request_processors), 0)
        self.assertGreater(len(pipeline.response_processors), 0)


class TestConfigManager(unittest.TestCase):
    """Test ConfigManager."""

    def test_default_config(self):
        config = ConfigManager()
        self.assertEqual(config.get("proxy", "port"), 8080)
        self.assertEqual(config.get("proxy", "host"), "127.0.0.1")

    def test_set_get(self):
        config = ConfigManager()
        config.set("proxy", "port", 9090)
        self.assertEqual(config.get("proxy", "port"), 9090)

    def test_validate(self):
        config = ConfigManager()
        errors = config.validate()
        self.assertEqual(len(errors), 0)

        config.set("proxy", "port", 99999)
        errors = config.validate()
        self.assertGreater(len(errors), 0)

    def test_save_load(self):
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
            f.write('{"proxy": {"port": 7777}}')
            temp_path = f.name

        try:
            config = ConfigManager(temp_path)
            self.assertEqual(config.get("proxy", "port"), 7777)
        finally:
            os.unlink(temp_path)


class TestRequestRecorder(unittest.TestCase):
    """Test RequestRecorder."""

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.recorder = RequestRecorder(save_dir=self.temp_dir)

    def test_record_request(self):
        entry = self.recorder.record(
            url="https://example.com/api",
            method="GET",
            status_code=200,
            response_body=b'{"result": "ok"}',
            elapsed=0.123,
        )
        self.assertEqual(entry["status_code"], 200)
        self.assertEqual(len(self.recorder.records), 1)

    def test_record_error(self):
        entry = self.recorder.record(
            url="https://example.com/fail",
            method="GET",
            status_code=500,
            error="Connection refused",
            elapsed=0.5,
        )
        self.assertEqual(entry["error"], "Connection refused")
        self.assertEqual(self.recorder._stats["errors"], 1)

    def test_save_and_load(self):
        self.recorder.record("https://example.com", status_code=200)
        self.recorder.save()

        loaded = self.recorder._load_session(self.recorder.session_name)
        self.assertIsNotNone(loaded)
        self.assertEqual(len(loaded["records"]), 1)

    def test_export_json(self):
        self.recorder.record("https://example.com", status_code=200)
        self.recorder.save()

        output = os.path.join(self.temp_dir, "export.json")
        self.recorder.export(self.recorder.session_name, format="json", output=output)
        self.assertTrue(os.path.exists(output))

        with open(output, "r") as f:
            data = json.load(f)
        self.assertIn("records", data)

    def test_export_har(self):
        self.recorder.record("https://example.com", status_code=200, elapsed=0.1)
        self.recorder.save()

        output = os.path.join(self.temp_dir, "export.har")
        self.recorder.export(self.recorder.session_name, format="har", output=output)
        self.assertTrue(os.path.exists(output))

        with open(output, "r") as f:
            data = json.load(f)
        self.assertIn("log", data)
        self.assertEqual(len(data["log"]["entries"]), 1)

    def test_export_markdown(self):
        self.recorder.record("https://example.com", status_code=200)
        self.recorder.save()

        output = os.path.join(self.temp_dir, "export.md")
        self.recorder.export(self.recorder.session_name, format="markdown", output=output)
        self.assertTrue(os.path.exists(output))

        with open(output, "r") as f:
            content = f.read()
        self.assertIn("ProxyForge Session Report", content)

    def tearDown(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)


class TestUtils(unittest.TestCase):
    """Test utility functions."""

    def test_format_bytes(self):
        self.assertEqual(format_bytes(500), "500.0 B")
        self.assertEqual(format_bytes(1024), "1.0 KB")
        self.assertEqual(format_bytes(1048576), "1.0 MB")
        self.assertEqual(format_bytes(1073741824), "1.0 GB")

    def test_format_duration(self):
        self.assertIn("μs", format_duration(0.0001))
        self.assertIn("ms", format_duration(0.5))
        self.assertIn("s", format_duration(5.0))
        self.assertIn("m", format_duration(120))

    def test_truncate_string(self):
        self.assertEqual(truncate_string("short", 10), "short")
        self.assertEqual(truncate_string("a very long string that needs truncation", 20), "a very long strin...")

    def test_normalize_url(self):
        self.assertEqual(normalize_url("example.com"), "http://example.com")
        self.assertEqual(normalize_url("https://example.com"), "https://example.com")

    def test_extract_domain(self):
        self.assertEqual(extract_domain("https://api.example.com/path?q=1"), "api.example.com")
        self.assertEqual(extract_domain("http://localhost:8080"), "localhost")


if __name__ == "__main__":
    unittest.main(verbosity=2)
