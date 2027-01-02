#!/usr/bin/env python3
"""Smoke-test a stdio MCP server at the protocol boundary, in CI.

Unit tests that call handler functions directly cannot catch the failures
real MCP clients hit: a stray log line on stdout corrupting JSON-RPC, a
broken initialize handshake, tools/list advertising a malformed
inputSchema, or a server that hangs instead of exiting when stdin closes.
This harness spawns the real server command, speaks newline-delimited
JSON-RPC over stdio, and asserts each of those:

  initialize -> notifications/initialized -> tools/list -> optional tools/call

Stdlib only. Usage:
    python3 mcp_smoke.py -- python3 server.py
    python3 mcp_smoke.py --expect-tool probe_media --call ping_tool \\
        --args '{"text": "hi"}' -- node dist/index.js
    python3 mcp_smoke.py --json -- python3 server.py

Exit code 1 when any check fails, 0 when the server is client-ready.
"""
import argparse
import json
import queue
import re
import subprocess
import sys
import threading

TOOL_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
PROTOCOL_VERSION = "2024-11-05"


def validate_tools(tools):
    """Return schema problems in a tools/list result (empty = clean)."""
    problems = []
    if not isinstance(tools, list) or not tools:
        return ["tools/list returned no tools"]
    seen = set()
    for tool in tools:
        if not isinstance(tool, dict):
            problems.append(f"tool entry is not an object: {tool!r}")
            continue
        name = tool.get("name")
        if not isinstance(name, str) or not TOOL_NAME_RE.match(name):
            problems.append(f"invalid tool name: {name!r}")
            continue
        if name in seen:
            problems.append(f"duplicate tool name: {name}")
        seen.add(name)
        desc = tool.get("description")
        if not isinstance(desc, str) or len(desc.strip()) < 10:
            problems.append(f"{name}: description missing or too short "
                            "(clients use it to pick the tool)")
        schema = tool.get("inputSchema")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            problems.append(f"{name}: inputSchema must be an object schema")
            continue
        props = schema.get("properties", {})
        if not isinstance(props, dict):
            problems.append(f"{name}: inputSchema.properties is not an object")
            props = {}
        required = schema.get("required", [])
        if not isinstance(required, list) or not all(
                isinstance(r, str) for r in required):
            problems.append(f"{name}: inputSchema.required must be a list of strings")
        else:
            for field in required:
                if field not in props:
                    problems.append(
                        f"{name}: required field {field!r} not in properties")
    return problems


class _LineReader(threading.Thread):
    """Pump stdout lines into a queue so reads can time out."""

    def __init__(self, stream):
        super().__init__(daemon=True)
        self.stream = stream
        self.lines = queue.Queue()

    def run(self):
        for line in self.stream:
            self.lines.put(line)
        self.lines.put(None)  # EOF sentinel


def smoke_test(command, timeout=5.0, expect_tools=(), call=None,
               call_args=None):
    """Spawn `command` (list, no shell) and run the handshake checks.

    Returns a report dict: ok, problems, server_info, protocol_version,
    tools (names), and call_text when a call was made.
    """
    problems = []
    report = {"ok": False, "problems": problems, "server_info": None,
              "protocol_version": None, "tools": [], "call_text": None}
    try:
        proc = subprocess.Popen(command, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
    except OSError as exc:
        problems.append(f"could not start server: {exc}")
        return report
    reader = _LineReader(proc.stdout)
    reader.start()
    next_id = 0

    def send(payload):
        proc.stdin.write(json.dumps(payload) + "\n")
        proc.stdin.flush()

    def request(method, params):
        nonlocal next_id
        next_id += 1
        req_id = next_id
        send({"jsonrpc": "2.0", "id": req_id, "method": method,
              "params": params})
        while True:
            try:
                line = reader.lines.get(timeout=timeout)
            except queue.Empty:
                problems.append(f"timeout waiting for {method} response "
                                f"({timeout}s) — server hung or never replied")
                return None
            if line is None:
                problems.append(f"server exited before answering {method}")
                return None
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                problems.append(
                    f"stdout pollution before {method} response: {line[:120]!r} "
                    "(stdout is protocol-only; log to stderr)")
                continue
            if msg.get("id") != req_id:
                continue  # server notification; not our response
            if "error" in msg:
                problems.append(f"{method} returned error: {msg['error']}")
                return None
            return msg.get("result")

    try:
        init = request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "mcp-smoke-test", "version": "1.0.0"},
        })
        if init is not None:
            report["server_info"] = init.get("serverInfo")
            report["protocol_version"] = init.get("protocolVersion")
            if not report["server_info"]:
                problems.append("initialize result has no serverInfo")
            if not report["protocol_version"]:
                problems.append("initialize result has no protocolVersion")
            send({"jsonrpc": "2.0", "method": "notifications/initialized",
                  "params": {}})
            listed = request("tools/list", {})
            if listed is not None:
                tools = listed.get("tools")
                problems.extend(validate_tools(tools))
                if isinstance(tools, list):
                    report["tools"] = [t.get("name") for t in tools
                                       if isinstance(t, dict)]
                for wanted in expect_tools:
                    if wanted not in report["tools"]:
                        problems.append(f"expected tool not advertised: {wanted}")
            if call:
                result = request("tools/call", {
                    "name": call, "arguments": call_args or {}})
                if result is not None:
                    content = result.get("content")
                    if not isinstance(content, list) or not content:
                        problems.append("tools/call result has no content list")
                    else:
                        report["call_text"] = content[0].get("text")
                    if result.get("isError"):
                        problems.append(
                            f"tools/call {call} returned isError: "
                            f"{report['call_text']}")
    finally:
        # A well-behaved stdio server exits when stdin closes.
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            problems.append("server did not exit after stdin closed "
                            "(clients will leak the process)")
            proc.kill()
            proc.wait()
        for stream in (proc.stdout, proc.stderr):
            try:
                stream.close()
            except OSError:
                pass
    report["ok"] = not problems
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--timeout", type=float, default=5.0,
                   help="seconds per response / shutdown (default 5)")
    p.add_argument("--expect-tool", action="append", default=[],
                   help="tool name that must be advertised (repeatable)")
    p.add_argument("--call", help="also call this tool once")
    p.add_argument("--args", default="{}",
                   help='JSON arguments for --call (default "{}")')
    p.add_argument("--json", action="store_true", help="print JSON report")
    p.add_argument("command", nargs=argparse.REMAINDER,
                   help="server command after --, e.g. -- python3 server.py")
    args = p.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        p.error("give the server command after --, e.g. -- python3 server.py")
    try:
        call_args = json.loads(args.args)
    except json.JSONDecodeError as exc:
        p.error(f"--args is not valid JSON: {exc}")
    report = smoke_test(command, timeout=args.timeout,
                        expect_tools=args.expect_tool, call=args.call,
                        call_args=call_args)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        info = report["server_info"] or {}
        print(f"server: {info.get('name', '?')} {info.get('version', '')} "
              f"· protocol {report['protocol_version']}")
        print(f"tools ({len(report['tools'])}): {', '.join(report['tools'])}")
        for problem in report["problems"]:
            print(f"FAIL: {problem}")
        print("OK — handshake, schemas and shutdown are client-ready"
              if report["ok"] else "FIX — see failures above")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
