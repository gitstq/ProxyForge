"""
Traffic Dashboard - Real-time terminal dashboard for monitoring proxy traffic
Displays request statistics, bandwidth usage, and error rates
"""

import os
import json
import time
import sys
from datetime import datetime


class TrafficDashboard:
    """Real-time traffic monitoring dashboard."""

    def __init__(self, session_name=None, save_dir=None):
        self.save_dir = save_dir or os.path.join(
            os.path.expanduser("~"), ".proxyforge", "sessions"
        )
        self.session_name = session_name
        self._running = False

    def run(self):
        """Run the interactive dashboard."""
        if not self.session_name:
            self._show_overview()
        else:
            self._show_session_detail()

    def _show_overview(self):
        """Show overview of all sessions."""
        print("\n" + "=" * 70)
        print("  📊 ProxyForge Traffic Dashboard")
        print("  " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        print("=" * 70)

        sessions = []
        if os.path.exists(self.save_dir):
            for f in sorted(os.listdir(self.save_dir), reverse=True):
                if f.endswith(".json"):
                    path = os.path.join(self.save_dir, f)
                    try:
                        with open(path, "r", encoding="utf-8") as fh:
                            data = json.load(fh)
                        sessions.append(data)
                    except (json.JSONDecodeError, IOError):
                        continue

        if not sessions:
            print("\n  📭 No recording sessions found.")
            print("  Start the proxy with --record to begin capturing traffic.\n")
            return

        # Aggregate stats
        total_requests = 0
        total_sent = 0
        total_received = 0
        total_errors = 0
        all_status_codes = {}
        all_domains = {}
        all_methods = {}

        for s in sessions:
            stats = s.get("stats", {})
            total_requests += stats.get("total_requests", 0)
            total_sent += stats.get("total_bytes_sent", 0)
            total_received += stats.get("total_bytes_received", 0)
            total_errors += stats.get("errors", 0)
            for code, count in stats.get("status_codes", {}).items():
                all_status_codes[code] = all_status_codes.get(code, 0) + count
            for domain, count in stats.get("domains", {}).items():
                all_domains[domain] = all_domains.get(domain, 0) + count
            for method, count in stats.get("methods", {}).items():
                all_methods[method] = all_methods.get(method, 0) + count

        print(f"\n  📈 Overall Statistics")
        print(f"  {'─' * 40}")
        print(f"  Total Sessions:     {len(sessions)}")
        print(f"  Total Requests:     {total_requests:,}")
        print(f"  Total Sent:         {self._format_bytes(total_sent)}")
        print(f"  Total Received:     {self._format_bytes(total_received)}")
        print(f"  Total Errors:       {total_errors}")
        if total_requests > 0:
            error_rate = (total_errors / total_requests) * 100
            print(f"  Error Rate:         {error_rate:.1f}%")

        print(f"\n  📊 Status Codes")
        print(f"  {'─' * 40}")
        for code in sorted(all_status_codes.keys()):
            count = all_status_codes[code]
            bar_len = min(int(count / max(all_status_codes.values()) * 20), 20)
            bar = "█" * bar_len
            emoji = "✅" if code.startswith("2") else "⚠️" if code.startswith("3") else "❌"
            print(f"  {emoji} {code}: {bar} {count}")

        print(f"\n  🔧 HTTP Methods")
        print(f"  {'─' * 40}")
        for method, count in sorted(all_methods.items(), key=lambda x: x[1], reverse=True):
            print(f"  {method:<8} {count:>6} requests")

        print(f"\n  🌐 Top Domains (Top 10)")
        print(f"  {'─' * 40}")
        for domain, count in sorted(all_domains.items(), key=lambda x: x[1], reverse=True)[:10]:
            bar_len = min(int(count / max(all_domains.values()) * 15), 15)
            bar = "▓" * bar_len
            print(f"  {domain:<30} {bar} {count}")

        print(f"\n  📼 Recent Sessions")
        print(f"  {'─' * 40}")
        for s in sessions[:5]:
            name = s.get("session_name", "unknown")
            stats = s.get("stats", {})
            req_count = stats.get("total_requests", 0)
            created = s.get("created_at", "N/A")[:19]
            print(f"  • {name:<30} {req_count:>5} reqs  {created}")

        print("\n" + "=" * 70 + "\n")

    def _show_session_detail(self):
        """Show detailed view of a specific session."""
        path = os.path.join(self.save_dir, f"{self.session_name}.json")
        if not os.path.exists(path):
            print(f"\n❌ Session '{self.session_name}' not found.\n")
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        stats = data.get("stats", {})
        records = data.get("records", [])

        print("\n" + "=" * 70)
        print(f"  📊 Session: {self.session_name}")
        print(f"  {data.get('created_at', 'N/A')}")
        print("=" * 70)

        print(f"\n  📈 Session Statistics")
        print(f"  {'─' * 40}")
        print(f"  Total Requests:     {stats.get('total_requests', 0):,}")
        print(f"  Bytes Sent:         {self._format_bytes(stats.get('total_bytes_sent', 0))}")
        print(f"  Bytes Received:     {self._format_bytes(stats.get('total_bytes_received', 0))}")
        print(f"  Errors:             {stats.get('errors', 0)}")

        # Average response time
        times = [r.get("elapsed_ms", 0) for r in records if r.get("elapsed_ms")]
        if times:
            avg_time = sum(times) / len(times)
            max_time = max(times)
            min_time = min(times)
            print(f"  Avg Response Time: {avg_time:.0f}ms")
            print(f"  Max Response Time: {max_time:.0f}ms")
            print(f"  Min Response Time: {min_time:.0f}ms")

        # Response time distribution
        print(f"\n  ⏱️  Response Time Distribution")
        print(f"  {'─' * 40}")
        buckets = {"<100ms": 0, "100-500ms": 0, "500ms-1s": 0, "1-5s": 0, ">5s": 0}
        for t in times:
            if t < 100:
                buckets["<100ms"] += 1
            elif t < 500:
                buckets["100-500ms"] += 1
            elif t < 1000:
                buckets["500ms-1s"] += 1
            elif t < 5000:
                buckets["1-5s"] += 1
            else:
                buckets[">5s"] += 1

        max_bucket = max(buckets.values()) if buckets else 1
        for label, count in buckets.items():
            if count > 0:
                bar_len = int(count / max_bucket * 20)
                bar = "█" * bar_len
                print(f"  {label:<12} {bar} {count}")

        # Status codes
        print(f"\n  📊 Status Codes")
        print(f"  {'─' * 40}")
        status_codes = stats.get("status_codes", {})
        max_status = max(status_codes.values()) if status_codes else 1
        for code in sorted(status_codes.keys()):
            count = status_codes[code]
            bar_len = int(count / max_status * 20)
            bar = "█" * bar_len
            emoji = "✅" if code.startswith("2") else "⚠️" if code.startswith("3") else "❌"
            print(f"  {emoji} {code}: {bar} {count}")

        # Content types
        content_types = {}
        for r in records:
            ct = r.get("response_headers", {}).get("content-type", "unknown")
            ct_short = ct.split(";")[0].strip()
            content_types[ct_short] = content_types.get(ct_short, 0) + 1

        print(f"\n  📄 Content Types")
        print(f"  {'─' * 40}")
        for ct, count in sorted(content_types.items(), key=lambda x: x[1], reverse=True)[:8]:
            print(f"  {ct:<35} {count}")

        print("\n" + "=" * 70 + "\n")

    @staticmethod
    def _format_bytes(size):
        """Format bytes to human-readable string."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
