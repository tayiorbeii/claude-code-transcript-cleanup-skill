---
name: transcript-cleanup
description: Clean and summarize Claude Code transcript exports. Use after running `/export` to remove boilerplate, normalize formatting, extract file references, and optionally generate AI summaries. Ideal for archiving conversations or sharing transcripts.
---

# Transcript Cleanup Skill

Transforms raw Claude Code transcript exports into clean, readable markdown.

## Quick Start

```bash
python3 scripts/clean_transcript.py /path/to/export.txt [output.md]
```

## What Gets Removed

- ASCII art header/welcome banner
- `/clear` and other slash commands
- Plan preview references and approved plan content
- Token counts and timing stats
- Expand hints and truncation indicators
- Tool result metadata noise

## What Gets Preserved

- User messages (marked with `## User`)
- Assistant responses (marked with `## Assistant`)
- User answers to Claude's questions
- Tool calls (formatted as `*[Tool: target]*`)
- Written file content (in code blocks)
- Lists, tables, and structural formatting
- File paths (collected at end)

## Hook Integration

Copy `hooks/post-export.sh` to `~/.claude/hooks/` for auto-cleanup after `/export`.

The hook will:
1. Clean the transcript
2. Save to `.claude/conversation-history/` in your project root
3. Prompt: `Generate AI summary? [y/N]`
4. If yes, generate summary via `claude` CLI

Output files are timestamped:
```
.claude/conversation-history/
├── 20251128-143022-export.md
└── 20251128-143022-export.summary.md
```

## Dependencies

- Python 3.6+
- claude CLI (optional, for summaries)
