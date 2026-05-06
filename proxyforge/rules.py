"""
Rule Engine - Smart rule matching with regex support
Supports domain-based, path-based, and content-type-based rules
"""

import re
import json
import os
import time
from urllib.parse import urlparse


class ProxyRule:
    """Represents a single proxy rule."""

    def __init__(self, name, pattern, rule_type="domain", actions=None, enabled=True, priority=0):
        self.name = name
        self.pattern = pattern
        self.rule_type = rule_type  # domain, path, regex, content_type, header
        self.actions = actions or {}
        self.enabled = enabled
        self.priority = priority
        self._compiled = None
        self._compile_pattern()

    def _compile_pattern(self):
        """Compile regex pattern if applicable."""
        if self.rule_type in ("regex", "path"):
            try:
                self._compiled = re.compile(self.pattern, re.IGNORECASE)
            except re.error as e:
                print(f"⚠️  Invalid regex pattern '{self.pattern}': {e}")
                self._compiled = None

    def matches(self, url, headers=None, content_type=None):
        """Check if this rule matches the given request."""
        if not self.enabled:
            return False

        if self.rule_type == "domain":
            parsed = urlparse(url)
            hostname = parsed.hostname or ""
            # Wildcard pattern matches all domains
            if self.pattern == "*":
                return True
            # Support wildcard patterns like *.example.com
            if self.pattern.startswith("*."):
                suffix = self.pattern[1:]  # .example.com
                return hostname.endswith(suffix) and hostname != self.pattern[2:]
            return hostname == self.pattern or hostname.endswith("." + self.pattern)

        elif self.rule_type == "path":
            if self._compiled:
                parsed = urlparse(url)
                return bool(self._compiled.search(parsed.path or ""))
            return False

        elif self.rule_type == "regex":
            if self._compiled:
                return bool(self._compiled.search(url))
            return False

        elif self.rule_type == "content_type":
            if content_type:
                return self.pattern.lower() in content_type.lower()
            return False

        elif self.rule_type == "header":
            if headers and self.pattern in headers:
                return True
            return False

        return False

    def to_dict(self):
        """Serialize rule to dictionary."""
        return {
            "name": self.name,
            "pattern": self.pattern,
            "type": self.rule_type,
            "actions": self.actions,
            "enabled": self.enabled,
            "priority": self.priority,
        }

    @classmethod
    def from_dict(cls, data):
        """Deserialize rule from dictionary."""
        return cls(
            name=data.get("name", "unnamed"),
            pattern=data.get("pattern", ""),
            rule_type=data.get("type", "domain"),
            actions=data.get("actions", {}),
            enabled=data.get("enabled", True),
            priority=data.get("priority", 0),
        )

    def __repr__(self):
        status = "✅" if self.enabled else "❌"
        return f"{status} [{self.rule_type}] {self.name}: {self.pattern} (priority: {self.priority})"


class RuleEngine:
    """Manages and evaluates proxy rules."""

    # Built-in rules for common scenarios
    BUILTIN_RULES = [
        {
            "name": "cors-bypass-all",
            "pattern": "*",
            "type": "domain",
            "actions": {
                "remove_headers": [
                    "access-control-allow-origin",
                    "access-control-allow-methods",
                    "access-control-allow-headers",
                    "access-control-allow-credentials",
                    "access-control-expose-headers",
                    "access-control-max-age",
                ],
                "add_headers": {
                    "access-control-allow-origin": "*",
                    "access-control-allow-methods": "GET, POST, PUT, DELETE, PATCH, OPTIONS, HEAD",
                    "access-control-allow-headers": "*",
                    "access-control-allow-credentials": "true",
                },
            },
            "enabled": True,
            "priority": 100,
        },
        {
            "name": "csp-bypass-all",
            "pattern": "*",
            "type": "domain",
            "actions": {
                "remove_headers": [
                    "content-security-policy",
                    "content-security-policy-report-only",
                    "x-content-security-policy",
                    "x-webkit-csp",
                ],
            },
            "enabled": True,
            "priority": 99,
        },
        {
            "name": "remove-x-frame-options",
            "pattern": "*",
            "type": "domain",
            "actions": {
                "remove_headers": ["x-frame-options"],
            },
            "enabled": True,
            "priority": 98,
        },
        {
            "name": "remove-hsts",
            "pattern": "*",
            "type": "domain",
            "actions": {
                "remove_headers": ["strict-transport-security"],
            },
            "enabled": True,
            "priority": 97,
        },
    ]

    def __init__(self, config_path=None):
        self.rules = []
        self._rules_file = config_path or os.path.join(
            os.path.expanduser("~"), ".proxyforge", "rules.json"
        )
        self._load_builtin_rules()
        self._load_custom_rules()

    def _load_builtin_rules(self):
        """Load built-in default rules."""
        for rule_data in self.BUILTIN_RULES:
            self.rules.append(ProxyRule.from_dict(rule_data))

    def _load_custom_rules(self):
        """Load custom rules from file."""
        if os.path.exists(self._rules_file):
            try:
                with open(self._rules_file, "r", encoding="utf-8") as f:
                    custom_rules = json.load(f)
                for rule_data in custom_rules:
                    self.rules.append(ProxyRule.from_dict(rule_data))
            except (json.JSONDecodeError, IOError) as e:
                print(f"⚠️  Warning: Failed to load custom rules: {e}")

    def _save_custom_rules(self):
        """Save custom rules to file."""
        custom_rules = [r.to_dict() for r in self.rules if not any(
            r.name == b["name"] for b in self.BUILTIN_RULES
        )]
        os.makedirs(os.path.dirname(self._rules_file), exist_ok=True)
        with open(self._rules_file, "w", encoding="utf-8") as f:
            json.dump(custom_rules, f, indent=2, ensure_ascii=False)

    def add_rule(self, rule):
        """Add a new rule."""
        self.rules.append(rule)
        self.rules.sort(key=lambda r: r.priority, reverse=True)
        self._save_custom_rules()

    def remove_rule(self, name):
        """Remove a rule by name."""
        self.rules = [r for r in self.rules if r.name != name]
        self._save_custom_rules()

    def evaluate(self, url, headers=None, content_type=None):
        """Evaluate all rules against a request and return combined actions."""
        actions = {
            "remove_headers": [],
            "add_headers": {},
            "modify_response": False,
            "inject_script": "",
            "block": False,
            "redirect": None,
            "custom_user_agent": None,
        }

        matched_rules = []
        for rule in self.rules:
            if rule.matches(url, headers, content_type):
                matched_rules.append(rule)
                rule_actions = rule.actions

                # Merge remove_headers
                for h in rule_actions.get("remove_headers", []):
                    h_lower = h.lower()
                    if h_lower not in [x.lower() for x in actions["remove_headers"]]:
                        actions["remove_headers"].append(h)

                # Merge add_headers (later rules override earlier ones)
                actions["add_headers"].update(rule_actions.get("add_headers", {}))

                # Other actions
                if rule_actions.get("modify_response"):
                    actions["modify_response"] = True
                if rule_actions.get("inject_script"):
                    actions["inject_script"] = rule_actions["inject_script"]
                if rule_actions.get("block"):
                    actions["block"] = True
                if rule_actions.get("redirect"):
                    actions["redirect"] = rule_actions["redirect"]
                if rule_actions.get("custom_user_agent"):
                    actions["custom_user_agent"] = rule_actions["custom_user_agent"]

        return actions, matched_rules

    def list_rules(self):
        """List all rules in a formatted table."""
        print("\n📋 ProxyForge Rules\n")
        print(f"{'Status':<4} {'Priority':<9} {'Type':<13} {'Name':<25} {'Pattern':<30}")
        print("─" * 85)
        for rule in sorted(self.rules, key=lambda r: r.priority, reverse=True):
            status = "✅" if rule.enabled else "❌"
            print(f"{status:<4} {rule.priority:<9} {rule.rule_type:<13} {rule.name:<25} {rule.pattern:<30}")
        print(f"\nTotal: {len(self.rules)} rules ({sum(1 for r in self.rules if r.enabled)} enabled)\n")

    def add_rule_interactive(self):
        """Add a new rule interactively."""
        print("\n➕ Add New Proxy Rule\n")
        name = input("Rule name: ").strip()
        if not name:
            print("❌ Rule name is required.")
            return

        print("\nRule types: domain, path, regex, content_type, header")
        rule_type = input("Rule type [domain]: ").strip().lower() or "domain"

        pattern = input("Pattern (e.g., *.example.com or /api/.*): ").strip()
        if not pattern:
            print("❌ Pattern is required.")
            return

        print("\nAvailable actions:")
        print("  1. Remove headers (e.g., content-security-policy)")
        print("  2. Add headers (e.g., access-control-allow-origin: *)")
        print("  3. Inject script (JavaScript injection)")
        print("  4. Block request")
        print("  5. Redirect to URL")

        actions = {}
        remove_headers = input("Headers to remove (comma-separated, or blank): ").strip()
        if remove_headers:
            actions["remove_headers"] = [h.strip() for h in remove_headers.split(",")]

        add_headers_input = input("Headers to add (format: 'Name: Value', comma-separated, or blank): ").strip()
        if add_headers_input:
            add_headers = {}
            for h in add_headers_input.split(","):
                if ":" in h:
                    k, v = h.split(":", 1)
                    add_headers[k.strip()] = v.strip()
            if add_headers:
                actions["add_headers"] = add_headers

        inject = input("JavaScript to inject (or blank): ").strip()
        if inject:
            actions["inject_script"] = inject

        block = input("Block this request? [y/N]: ").strip().lower() == "y"
        if block:
            actions["block"] = True

        redirect = input("Redirect URL (or blank): ").strip()
        if redirect:
            actions["redirect"] = redirect

        priority = int(input("Priority (higher = evaluated first) [50]: ").strip() or "50")

        rule = ProxyRule(
            name=name,
            pattern=pattern,
            rule_type=rule_type,
            actions=actions,
            priority=priority,
        )
        self.add_rule(rule)
        print(f"\n✅ Rule '{name}' added successfully!\n")

    def test_rule(self, url):
        """Test rules against a URL."""
        if not url:
            print("❌ URL is required for testing.")
            return

        print(f"\n🧪 Testing rules against: {url}\n")
        actions, matched = self.evaluate(url)

        if not matched:
            print("  No rules matched this URL.")
            return

        print(f"  Matched {len(matched)} rule(s):\n")
        for rule in matched:
            print(f"    • {rule}")

        if actions["remove_headers"]:
            print(f"\n  Headers to remove: {', '.join(actions['remove_headers'])}")
        if actions["add_headers"]:
            print(f"\n  Headers to add:")
            for k, v in actions["add_headers"].items():
                print(f"    • {k}: {v}")
        if actions["inject_script"]:
            print(f"\n  Script injection: enabled ({len(actions['inject_script'])} chars)")
        if actions["block"]:
            print(f"\n  ⛔ Request will be BLOCKED")
        if actions["redirect"]:
            print(f"\n  ↪️  Request will be REDIRECTED to: {actions['redirect']}")
        print()

    def clear_rules(self):
        """Clear all custom rules (keep built-in rules)."""
        custom_count = len([r for r in self.rules if not any(
            r.name == b["name"] for b in self.BUILTIN_RULES
        )])
        if custom_count == 0:
            print("\n  No custom rules to clear.\n")
            return
        confirm = input(f"⚠️  Clear {custom_count} custom rules? [y/N]: ").strip().lower()
        if confirm == "y":
            self.rules = [r for r in self.rules if any(
                r.name == b["name"] for b in self.BUILTIN_RULES
            )]
            self._save_custom_rules()
            print(f"\n✅ Cleared {custom_count} custom rules.\n")

    def export_rules(self, output_path=None):
        """Export all rules to a JSON file."""
        if not output_path:
            output_path = f"proxyforge_rules_{int(time.time())}.json"
        rules_data = [r.to_dict() for r in self.rules]
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(rules_data, f, indent=2, ensure_ascii=False)
        print(f"\n✅ Exported {len(rules_data)} rules to {output_path}\n")
