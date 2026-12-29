---
name: skill-pack-qc
description: Lint and quality-check an Agent Skills pack before publishing or installing it — frontmatter, trigger description, referenced scripts, leaked local paths. Use when creating, reviewing, or releasing a SKILL.md skill pack.
---

# Skill Pack QC

## The problem this prevents

Anyone can publish a `SKILL.md`, and most failures are silent: a broken
frontmatter block means the agent never loads the skill, a vague
description means it never triggers, and a referenced helper script that
was never committed means the agent fails halfway through a task — after
burning context and user trust. Skill packs are exploding in number;
almost none ship with a quality gate comparable to a code linter.

## Mechanical checks (run the script)

```bash
python3 scripts/skill_lint.py path/to/pack        # folder containing skills/
python3 scripts/skill_lint.py path/to/one-skill   # folder containing SKILL.md
```

Exit code 0 = clean, 1 = problems listed. It verifies, per skill:

- Frontmatter exists with `name` and `description`
- `name` equals the folder name and is kebab-case
- Description is at least 40 chars and carries a "Use when ..." trigger
  cue — this line is what the agent matches tasks against
- Every `scripts/...` file referenced in the text actually exists
- No absolute local paths (`/home/...`, `C:\...`) leaked into instructions
- No `TODO`/`TBD`/`lorem ipsum` placeholders, body is not near-empty, and the
  body has a `# ` heading

Run it in CI on every push so a broken skill cannot merge.

## Human/agent review checks

- [ ] Description names the task AND the trigger moment, not just the topic
      ("Lint a skill pack. Use when releasing..." beats "Skill utilities")
- [ ] Every command in the body was actually run once, copy-pasted as-is
- [ ] Helper scripts are standard-library only, or dependencies are stated
      in the first screen of the skill
- [ ] The skill says what NOT to do (the failure it prevents), not only
      the happy path
- [ ] No secrets, tokens, or private project names anywhere in the pack
- [ ] One skill = one task shape; split packs that teach two unrelated jobs

## Fix order when the linter complains

1. Frontmatter/name first — nothing else matters if the skill never loads.
2. Missing referenced scripts — either commit them or delete the reference;
   never leave the agent a command that cannot run.
3. Description trigger cue — rewrite until a stranger could predict when
   the agent should load this skill.
4. Placeholders and leaked paths last, before any public push.
