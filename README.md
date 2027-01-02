# AI Video Agent Skills

## The problem

Coding agents are good at code and bad at video. Ask one to "trim this clip,
add captions, make it vertical" and it guesses ffmpeg flags, breaks audio
sync, stretches faces, or produces captions that overflow a phone screen.
Creators and editors repeat the same corrections in every session because
the agent has no memory of how video work should be done.

## Who has it

- Creators using Claude Code, Codex, or Cursor for editing chores
- Small teams automating Shorts/Reels production
- Anyone whose agent keeps re-inventing the same ffmpeg command, wrong

## Why existing tools fall short

Generic skill collections cover coding, docs, and data — not media.
Video editors are GUIs, not agent-readable instructions. ffmpeg docs are
complete but far too large for an agent to load per task. What is missing
is short, task-shaped guidance with the exact commands and QC checks.

## The solution

Nine focused Agent Skills (the `SKILL.md` format used by Anthropic's
skills ecosystem), each with instructions an agent can follow and a small
helper script where a check should be mechanical, not vibes:

| Skill | What it teaches the agent |
| --- | --- |
| `ffmpeg-video-editing` | Probe first, trim/concat/compress without sync or quality mistakes |
| `youtube-shorts-captions` | Caption timing, line length, and safe-area rules for 9:16 |
| `thumbnail-qc` | Mechanical thumbnail checks: size, format, legibility at small scale |
| `hindi-tts-script-prep` | Prepare Hindi/Hinglish text so TTS voices pronounce it correctly |
| `skill-pack-qc` | Lint a skill pack before release: frontmatter, triggers, referenced scripts |
| `tts-script-chunker` | Sentence-aware script chunks under TTS character limits, with duration estimates |
| `audio-loudness-qc` | Loudnorm measurement, per-clip gain/true-peak verdicts, loudness-spread check across clips |
| `mixed-script-audit` | Devanagari/Latin mix audit for Hinglish scripts before TTS/captions: per-line ratios, stray words, zero-width junk |
| `mcp-server-smoke-test` | Protocol-boundary smoke test for stdio MCP servers: handshake, tool schema validation, stdout-pollution and shutdown checks |

## Install

Copy the skill folders you want into your agent's skills directory:

```bash
# Claude Code (personal skills)
cp -r skills/* ~/.claude/skills/

# Codex
cp -r skills/* ~/.codex/skills/

# Cursor: copy into your project's .cursor/skills/ (or your rules setup)
cp -r skills/* .cursor/skills/
```

Then ask naturally, for example: "Use the ffmpeg-video-editing skill to
trim input.mp4 from 0:05 to 0:35 and normalize loudness."

Each `SKILL.md` declares `name` and `description` frontmatter so the agent
loads it only when the task matches — no context wasted on unrelated work.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests validate every skill's frontmatter and that helper scripts run.

## License

MIT
