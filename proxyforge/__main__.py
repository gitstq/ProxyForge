"""
ProxyForge CLI Entry Point
Supports: start, rules, record, replay, export, dashboard commands
"""

import sys
import argparse
import os

# Ensure the package can be run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def cmd_start(args):
    """Start the proxy server"""
    from .proxy import ProxyServer
    from .config import ConfigManager

    config = ConfigManager(args.config)
    server = ProxyServer(
        host=args.host,
        port=args.port,
        config=config,
        verbose=args.verbose,
        record=args.record,
    )
    server.start()


def cmd_rules(args):
    """Manage proxy rules"""
    from .rules import RuleEngine

    engine = RuleEngine(args.config)

    if args.action == "list":
        engine.list_rules()
    elif args.action == "add":
        engine.add_rule_interactive()
    elif args.action == "test":
        engine.test_rule(args.url)
    elif args.action == "clear":
        engine.clear_rules()
    elif args.action == "export":
        engine.export_rules(args.output)


def cmd_record(args):
    """Manage request recordings"""
    from .recorder import RequestRecorder

    recorder = RequestRecorder(args.session)

    if args.action == "list":
        recorder.list_sessions()
    elif args.action == "show":
        recorder.show_session(args.session)
    elif args.action == "delete":
        recorder.delete_session(args.session)
    elif args.action == "clear":
        recorder.clear_all()


def cmd_replay(args):
    """Replay recorded requests"""
    from .recorder import RequestRecorder

    recorder = RequestRecorder()
    recorder.replay(args.session, delay=args.delay, loop=args.loop)


def cmd_export(args):
    """Export recordings to various formats"""
    from .recorder import RequestRecorder

    recorder = RequestRecorder()
    recorder.export(args.session, format=args.format, output=args.output)


def cmd_dashboard(args):
    """Show traffic dashboard"""
    from .dashboard import TrafficDashboard

    dashboard = TrafficDashboard(args.session)
    dashboard.run()


def main():
    parser = argparse.ArgumentParser(
        prog="proxyforge",
        description="🌐 ProxyForge - Lightweight Intelligent Web Proxy Engine CLI\n"
                    "轻量级智能Web代理引擎CLI工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  proxyforge start                          Start proxy on default port 8080
  proxyforge start -p 9090 -v              Start on port 9090 with verbose logging
  proxyforge start --record                 Start with request recording enabled
  proxyforge rules list                     List all proxy rules
  proxyforge rules add                      Add a new rule interactively
  proxyforge rules test https://example.com Test rules against a URL
  proxyforge record list                    List all recording sessions
  proxyforge replay session_20260506        Replay a recorded session
  proxyforge export session_20260506 -f har Export session to HAR format
  proxyforge dashboard                      Show traffic dashboard
        """,
    )
    parser.add_argument("-V", "--version", action="version", version=f"ProxyForge v{__import__('proxyforge').__version__}")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # start command
    start_parser = subparsers.add_parser("start", help="🚀 Start the proxy server")
    start_parser.add_argument("-H", "--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    start_parser.add_argument("-p", "--port", type=int, default=8080, help="Bind port (default: 8080)")
    start_parser.add_argument("-c", "--config", default=None, help="Path to config file")
    start_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    start_parser.add_argument("--record", action="store_true", help="Enable request recording")
    start_parser.set_defaults(func=cmd_start)

    # rules command
    rules_parser = subparsers.add_parser("rules", help="📋 Manage proxy rules")
    rules_parser.add_argument("action", choices=["list", "add", "test", "clear", "export"], help="Rule action")
    rules_parser.add_argument("-c", "--config", default=None, help="Path to config file")
    rules_parser.add_argument("--url", help="URL to test rules against")
    rules_parser.add_argument("-o", "--output", help="Output file path for export")
    rules_parser.set_defaults(func=cmd_rules)

    # record command
    record_parser = subparsers.add_parser("record", help="📼 Manage request recordings")
    record_parser.add_argument("action", choices=["list", "show", "delete", "clear"], help="Recording action")
    record_parser.add_argument("-s", "--session", default=None, help="Session name")
    record_parser.set_defaults(func=cmd_record)

    # replay command
    replay_parser = subparsers.add_parser("replay", help="🔁 Replay recorded requests")
    replay_parser.add_argument("session", help="Session name to replay")
    replay_parser.add_argument("-d", "--delay", type=float, default=0.5, help="Delay between requests in seconds (default: 0.5)")
    replay_parser.add_argument("--loop", action="store_true", help="Loop replay continuously")
    replay_parser.set_defaults(func=cmd_replay)

    # export command
    export_parser = subparsers.add_parser("export", help="📤 Export recordings")
    export_parser.add_argument("session", help="Session name to export")
    export_parser.add_argument("-f", "--format", choices=["har", "json", "markdown"], default="json", help="Export format (default: json)")
    export_parser.add_argument("-o", "--output", default=None, help="Output file path")
    export_parser.set_defaults(func=cmd_export)

    # dashboard command
    dash_parser = subparsers.add_parser("dashboard", help="📊 Show traffic dashboard")
    dash_parser.add_argument("-s", "--session", default=None, help="Session to analyze")
    dash_parser.set_defaults(func=cmd_dashboard)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(0)

    args.func(args)


if __name__ == "__main__":
    main()
