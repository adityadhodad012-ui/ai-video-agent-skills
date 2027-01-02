---
name: mcp-server-smoke-test
description: Smoke-test a stdio MCP server at the protocol boundary before publishing — initialize handshake, tools/list schema validation, optional real tools/call, stdout-pollution detection, and clean shutdown on stdin close. Use when building or releasing an MCP server, wiring one into a client config, or debugging why a client shows no tools or hangs.
---

# MCP Server Smoke Test

## The problem this prevents

MCP servers usually "work" in the author's client, then break everywhere
else. The causes are almost never the tool logic — they are protocol
boundary bugs that handler unit tests cannot see:

- A startup log or banner printed to **stdout** corrupts the JSON-RPC
  stream; the client sees garbage and reports no tools.
- `tools/list` advertises a malformed `inputSchema` (missing
  `type: object`, a `required` field absent from `properties`), so strict
  clients reject the whole tool list.
- The server never exits when stdin closes, leaking a process per client
  session.
- Tool descriptions are empty, so the model cannot tell when to call the
  tool even though it is listed.

Testing handlers directly skips the handshake, the framing, and the
shutdown — exactly where these bugs live.

## Rules

- **stdout is protocol-only.** Every log, banner, and debug print goes to
  stderr. One stray line on stdout breaks every client.
- **Handshake order is fixed:** `initialize`, then the
  `notifications/initialized` notification, then `tools/list` /
  `tools/call`. Do not debug tool calls before the handshake passes.
- **Every tool needs a real description and an object inputSchema** with
  `required` fields present in `properties` — clients validate this.
- **The server must exit when stdin closes.** A hang on EOF is a leak in
  every client that spawns it.
- **Smoke-test the spawned command, not the module.** The exact command
  and args that go into the client config are what must pass, in CI,
  before each release.

## Workflow

1. Run the harness against the exact command a client would spawn:

   ```bash
   python3 scripts/mcp_smoke.py -- python3 server.py
   ```

   It performs the handshake, validates every advertised tool's name,
   description, and `inputSchema`, flags any non-JSON line on stdout,
   and checks the process exits after stdin closes. Exit code 1 means
   not client-ready; each failure names the fix.

2. Pin the tools you promise and exercise one real call:

   ```bash
   python3 scripts/mcp_smoke.py --expect-tool probe_media \
       --call probe_media --args '{"input": "clip.mp4"}' \
       -- python3 server.py
   ```

   `--expect-tool` is repeatable. A call returning `isError: true` or an
   empty content list fails the run.

3. For CI, use machine-readable output and a tight timeout:

   ```bash
   python3 scripts/mcp_smoke.py --json --timeout 5 -- node dist/index.js
   ```

4. Fix in this order: stdout pollution first (move logs to stderr), then
   schema problems, then shutdown hangs. Re-run until exit 0, then put
   the same command in the client config — if the smoke test passes and
   the client still shows nothing, the config's command/args/cwd differ
   from what you tested.
