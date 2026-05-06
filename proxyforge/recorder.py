"""
Request Recorder - Record, store, replay, and export HTTP requests
Supports session management and multiple export formats (HAR, JSON, Markdown)
"""

import os
import json
import time
import gzip
from datetime import datetime
from urllib.parse import urlparse


class RequestRecorder:
    """Record and manage HTTP request/response pairs."""

    def __init__(self, session_name=None, save_dir=None):
        self.save_dir = save_dir or os.path.join(
            os.path.expanduser("~"), ".proxyforge", "sessions"
        )
        os.makedirs(self.save_dir, exist_ok=True)

        if session_name:
            self.session_name = session_name
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.session_name = f"session_{timestamp}"

        self.session_path = os.path.join(self.save_dir, f"{self.session_name}.json")
        self.records = []
        self._stats = {
            "total_requests": 0,
            "total_bytes_sent": 0,
            "total_bytes_received": 0,
            "start_time": None,
            "end_time": None,
            "status_codes": {},
            "domains": {},
            "methods": {},
            "errors": 0,
        }

    def record(self, url, method="GET", request_headers=None, response_headers=None,
               status_code=200, request_body=b"", response_body=b"",
               elapsed=0.0, error=None):
        """Record a single request/response pair."""
        entry = {
            "id": len(self.records) + 1,
            "timestamp": datetime.now().isoformat(),
            "url": url,
            "method": method,
            "request_headers": dict(request_headers) if request_headers else {},
            "response_headers": dict(response_headers) if response_headers else {},
            "status_code": status_code,
            "request_body_size": len(request_body) if request_body else 0,
            "response_body_size": len(response_body) if response_body else 0,
            "elapsed_ms": round(elapsed * 1000, 2),
            "error": error,
        }

        # Store body content (truncate large bodies)
        if request_body and len(request_body) < 10000:
            try:
                entry["request_body"] = request_body.decode("utf-8", errors="replace")
            except Exception:
                entry["request_body"] = f"<binary data: {len(request_body)} bytes>"
        if response_body and len(response_body) < 10000:
            try:
                entry["response_body"] = response_body.decode("utf-8", errors="replace")
            except Exception:
                entry["response_body"] = f"<binary data: {len(response_body)} bytes>"

        self.records.append(entry)

        # Update stats
        self._stats["total_requests"] += 1
        self._stats["total_bytes_sent"] += entry["request_body_size"]
        self._stats["total_bytes_received"] += entry["response_body_size"]
        self._stats["status_codes"][str(status_code)] = (
            self._stats["status_codes"].get(str(status_code), 0) + 1
        )
        parsed = urlparse(url)
        domain = parsed.hostname or "unknown"
        self._stats["domains"][domain] = self._stats["domains"].get(domain, 0) + 1
        self._stats["methods"][method] = self._stats["methods"].get(method, 0) + 1
        if error:
            self._stats["errors"] += 1

        if not self._stats["start_time"]:
            self._stats["start_time"] = entry["timestamp"]
        self._stats["end_time"] = entry["timestamp"]

        # Auto-save every 10 records
        if len(self.records) % 10 == 0:
            self._save()

        return entry

    def _save(self):
        """Save session to disk."""
        session_data = {
            "session_name": self.session_name,
            "created_at": self._stats["start_time"],
            "updated_at": self._stats["end_time"],
            "stats": self._stats,
            "records": self.records,
        }
        with open(self.session_path, "w", encoding="utf-8") as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)

    def save(self):
        """Force save session to disk."""
        self._save()

    def _load_session(self, session_name):
        """Load a session from disk."""
        path = os.path.join(self.save_dir, f"{session_name}.json")
        if not os.path.exists(path):
            print(f"❌ Session '{session_name}' not found.")
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def list_sessions(self):
        """List all recording sessions."""
        print("\n📼 Recording Sessions\n")
        print(f"{'Session':<30} {'Requests':<10} {'Errors':<8} {'Created':<20}")
        print("─" * 70)

        sessions = []
        if os.path.exists(self.save_dir):
            for f in sorted(os.listdir(self.save_dir), reverse=True):
                if f.endswith(".json"):
                    path = os.path.join(self.save_dir, f)
                    try:
                        with open(path, "r", encoding="utf-8") as fh:
                            data = json.load(fh)
                        name = data.get("session_name", f[:-5])
                        stats = data.get("stats", {})
                        sessions.append({
                            "name": name,
                            "requests": stats.get("total_requests", 0),
                            "errors": stats.get("errors", 0),
                            "created": data.get("created_at", "unknown"),
                        })
                    except (json.JSONDecodeError, IOError):
                        continue

        if not sessions:
            print("  No recording sessions found.")
        else:
            for s in sessions:
                print(f"{s['name']:<30} {s['requests']:<10} {s['errors']:<8} {s['created']:<20}")
        print(f"\nTotal: {len(sessions)} sessions\n")

    def show_session(self, session_name=None):
        """Show details of a recording session."""
        name = session_name or self.session_name
        data = self._load_session(name)
        if not data:
            return

        stats = data.get("stats", {})
        records = data.get("records", [])

        print(f"\n📊 Session: {name}")
        print(f"   Created: {data.get('created_at', 'N/A')}")
        print(f"   Updated: {data.get('updated_at', 'N/A')}")
        print(f"\n   📈 Statistics:")
        print(f"      Total Requests: {stats.get('total_requests', 0)}")
        print(f"      Bytes Sent: {self._format_bytes(stats.get('total_bytes_sent', 0))}")
        print(f"      Bytes Received: {self._format_bytes(stats.get('total_bytes_received', 0))}")
        print(f"      Errors: {stats.get('errors', 0)}")

        print(f"\n   📊 Status Codes:")
        for code, count in sorted(stats.get("status_codes", {}).items()):
            emoji = "✅" if code.startswith("2") else "⚠️" if code.startswith("3") else "❌"
            print(f"      {emoji} {code}: {count}")

        print(f"\n   🌐 Top Domains:")
        for domain, count in sorted(stats.get("domains", {}).items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"      • {domain}: {count} requests")

        print(f"\n   📝 Recent Requests (last 10):")
        for r in records[-10:]:
            emoji = "✅" if str(r.get("status_code", 0)).startswith("2") else "❌"
            print(f"      {emoji} [{r.get('method', 'GET')}] {r.get('url', 'N/A')[:60]} ({r.get('status_code', '?')})")
        print()

    def delete_session(self, session_name):
        """Delete a recording session."""
        path = os.path.join(self.save_dir, f"{session_name}.json")
        if os.path.exists(path):
            os.remove(path)
            print(f"\n✅ Session '{session_name}' deleted.\n")
        else:
            print(f"\n❌ Session '{session_name}' not found.\n")

    def clear_all(self):
        """Clear all recording sessions."""
        if not os.path.exists(self.save_dir):
            print("\n  No sessions to clear.\n")
            return
        count = len([f for f in os.listdir(self.save_dir) if f.endswith(".json")])
        if count == 0:
            print("\n  No sessions to clear.\n")
            return
        confirm = input(f"⚠️  Delete all {count} recording sessions? [y/N]: ").strip().lower()
        if confirm == "y":
            for f in os.listdir(self.save_dir):
                if f.endswith(".json"):
                    os.remove(os.path.join(self.save_dir, f))
            print(f"\n✅ Cleared {count} sessions.\n")

    def replay(self, session_name, delay=0.5, loop=False):
        """Replay requests from a recorded session."""
        data = self._load_session(session_name)
        if not data:
            return

        records = data.get("records", [])
        if not records:
            print(f"\n❌ No requests to replay in session '{session_name}'.\n")
            return

        print(f"\n🔁 Replaying {len(records)} requests from '{session_name}'...\n")

        try:
            import urllib.request
            import urllib.error
        except ImportError:
            print("❌ urllib is required for replay.")
            return

        iteration = 0
        while True:
            iteration += 1
            if iteration > 1:
                print(f"\n🔄 Loop iteration {iteration}")

            for i, record in enumerate(records):
                url = record.get("url", "")
                method = record.get("method", "GET")
                print(f"  [{i+1}/{len(records)}] {method} {url[:60]}...")

                try:
                    req = urllib.request.Request(url, method=method)
                    for key, value in record.get("request_headers", {}).items():
                        try:
                            req.add_header(key, value)
                        except Exception:
                            pass

                    start = time.time()
                    resp = urllib.request.urlopen(req, timeout=30)
                    elapsed = time.time() - start
                    status = resp.status
                    emoji = "✅" if str(status).startswith("2") else "⚠️"
                    print(f"       {emoji} {status} ({elapsed*1000:.0f}ms)")
                except urllib.error.HTTPError as e:
                    print(f"       ❌ HTTP {e.code}")
                except Exception as e:
                    print(f"       ❌ Error: {e}")

                if delay > 0:
                    time.sleep(delay)

            if not loop:
                break

        print(f"\n✅ Replay complete.\n")

    def export(self, session_name, format="json", output=None):
        """Export a session to various formats."""
        data = self._load_session(session_name)
        if not data:
            return

        if not output:
            output = f"{session_name}_export.{format}"

        if format == "json":
            self._export_json(data, output)
        elif format == "har":
            self._export_har(data, output)
        elif format == "markdown":
            self._export_markdown(data, output)
        else:
            print(f"❌ Unsupported format: {format}")
            return

        print(f"✅ Exported session '{session_name}' to {output}\n")

    def _export_json(self, data, output):
        """Export as JSON."""
        with open(output, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _export_har(self, data, output):
        """Export as HAR (HTTP Archive) format."""
        har = {
            "log": {
                "version": "1.2",
                "creator": {"name": "ProxyForge", "version": "1.0.0"},
                "entries": [],
            }
        }

        for record in data.get("records", []):
            parsed = urlparse(record.get("url", ""))
            entry = {
                "startedDateTime": record.get("timestamp", ""),
                "time": record.get("elapsed_ms", 0),
                "request": {
                    "method": record.get("method", "GET"),
                    "url": record.get("url", ""),
                    "httpVersion": "HTTP/1.1",
                    "headers": [
                        {"name": k, "value": v}
                        for k, v in record.get("request_headers", {}).items()
                    ],
                    "queryString": [],
                    "bodySize": record.get("request_body_size", 0),
                },
                "response": {
                    "status": record.get("status_code", 0),
                    "statusText": "",
                    "httpVersion": "HTTP/1.1",
                    "headers": [
                        {"name": k, "value": v}
                        for k, v in record.get("response_headers", {}).items()
                    ],
                    "content": {
                        "size": record.get("response_body_size", 0),
                        "mimeType": record.get("response_headers", {}).get("content-type", ""),
                    },
                    "bodySize": record.get("response_body_size", 0),
                },
                "cache": {},
                "timings": {"send": 0, "wait": record.get("elapsed_ms", 0), "receive": 0},
            }
            har["log"]["entries"].append(entry)

        with open(output, "w", encoding="utf-8") as f:
            json.dump(har, f, indent=2, ensure_ascii=False)

    def _export_markdown(self, data, output):
        """Export as Markdown report."""
        stats = data.get("stats", {})
        records = data.get("records", [])

        md = f"# ProxyForge Session Report\n\n"
        md += f"**Session**: {data.get('session_name', 'N/A')}\n\n"
        md += f"**Created**: {data.get('created_at', 'N/A')}\n\n"
        md += f"**Updated**: {data.get('updated_at', 'N/A')}\n\n"

        md += "## 📈 Statistics\n\n"
        md += f"| Metric | Value |\n"
        md += f"|--------|-------|\n"
        md += f"| Total Requests | {stats.get('total_requests', 0)} |\n"
        md += f"| Bytes Sent | {self._format_bytes(stats.get('total_bytes_sent', 0))} |\n"
        md += f"| Bytes Received | {self._format_bytes(stats.get('total_bytes_received', 0))} |\n"
        md += f"| Errors | {stats.get('errors', 0)} |\n\n"

        md += "## 📊 Status Code Distribution\n\n"
        md += "| Status Code | Count |\n"
        md += "|-------------|-------|\n"
        for code, count in sorted(stats.get("status_codes", {}).items()):
            md += f"| {code} | {count} |\n"
        md += "\n"

        md += "## 🌐 Top Domains\n\n"
        md += "| Domain | Requests |\n"
        md += "|--------|----------|\n"
        for domain, count in sorted(stats.get("domains", {}).items(), key=lambda x: x[1], reverse=True)[:15]:
            md += f"| {domain} | {count} |\n"
        md += "\n"

        md += "## 📝 Request Log\n\n"
        md += "| # | Method | URL | Status | Time (ms) |\n"
        md += "|---|--------|-----|--------|-----------|\n"
        for r in records:
            md += f"| {r.get('id', 0)} | {r.get('method', 'GET')} | `{r.get('url', '')[:50]}` | {r.get('status_code', '?')} | {r.get('elapsed_ms', 0)} |\n"
        md += "\n"

        with open(output, "w", encoding="utf-8") as f:
            f.write(md)

    @staticmethod
    def _format_bytes(size):
        """Format bytes to human-readable string."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
