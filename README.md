# Claude Code Transcript Cleanup Skill

Clean and summarize Claude Code transcript exports.

## Quick Start

```bash
# Install the skill
cp -r transcript-cleanup-skill ~/.claude/skills/

# Install the hook (auto-runs after /export)
cp hooks/post-export.sh ~/.claude/hooks/
chmod +x ~/.claude/hooks/post-export.sh

# Install commands (optional)
cp commands/*.md ~/.claude/commands/
```

Then run `/export` in Claude Code - transcripts will be automatically cleaned!

---

## Overview

This project creates a **skill and hook system for Claude Code** that automatically cleans and optionally summarizes conversation exports after running the `/export` command.

## Problem Statement

Claude Code's `/export` command produces raw transcript files with:
- 16+ lines of ASCII art header/welcome banner
- Verbose tool result metadata (token counts, timing, expand hints)
- Plan approval boilerplate and indented plan content
- Mixed formatting that's hard to read
- No clear separation between user and assistant messages

## Solution

A Python script that transforms raw exports into clean markdown, plus a bash hook for automation.

---

## Files Created

### 1. `scripts/clean_transcript.py` (Main Script)

**Purpose:** Parses and cleans Claude Code transcript exports

**Key Features:**
- Removes ASCII art header (box-drawing characters, welcome text)
- Filters noise patterns (token counts, expand hints, plan previews)
- Detects and properly formats:
  - User messages (`> ` prefix)
  - Assistant messages (`⏺` prefix)  
  - "User answered Claude's questions" blocks (with `→` answers)
  - Tool calls: Bash, Read, Write, Search, Explore, etc.
- Handles non-breaking spaces (`\xa0`) in Claude Code output
- Preserves structural elements (numbered lists, tables, headers)
- Wraps written file content in code blocks
- Extracts and lists all referenced file paths
- Generates tool usage summary

**Usage:**
```bash
python3 clean_transcript.py input.txt [output.md]
```

### 2. `hooks/post-export.sh` (Automation Hook)

**Purpose:** Runs automatically after `/export` in Claude Code

**Features:**
- Saves cleaned transcripts to `.claude/conversation-history/` in project root
- Timestamps output files: `20251128-143022-export.md`
- Prompts user: `Generate AI summary? [y/N]`
- If yes, pipes cleaned transcript to `claude` CLI for summarization

**Installation:**
```bash
cp hooks/post-export.sh ~/.claude/hooks/
chmod +x ~/.claude/hooks/post-export.sh
```

### 3. `SKILL.md` (Skill Manifest)

Standard Claude Code skill manifest with name, description, and usage documentation.

---

## Output Format

```markdown
---

## User

[User's question or request]

---

## Assistant

[Assistant's reasoning and response]

*[Search: pattern: "*.json"]*

[More response text]

*[Bash: `cd /path && command...`]*

[Continuation]

*[Write: `filename.md`]*

```
[File content in code block]
```

---

## User

_Answered Claude's questions:_

- Should analysis include recommendations? → With recommendations
- How should report be organized? → By workflow

---

## Tool Usage Summary

- **Bash**: 6
- **Read**: 4
- **Search**: 2
- **Write**: 1

---

## Files Referenced

- `abstractions/workflow-abstract.json`
- `/path/to/output.md`
```

---

## Technical Details

### Parsing Challenges Solved

1. **Non-breaking spaces**: Claude Code uses `\xa0` (non-breaking space) in some output. Detection patterns must account for this.

2. **Multi-line messages**: User messages start with `> ` but continue on bare lines. Assistant messages start with `⏺` but continue indented.

3. **User Answered blocks**: Special format where user responses to Claude's questions appear as:
   ```
   ⏺ User answered Claude's questions:
     ⎿  · Question text? → Answer
        · Another question? → Another answer
   ```

4. **Tool call formats**: Various tools have different argument patterns:
   - `⏺ Bash(cd "/path" && command...)`
   - `⏺ Read(filename.json)`
   - `⏺ Write(output.md)`
   - `⏺ Search(pattern: "*.json")`

5. **Plan content skipping**: After "User approved Claude's plan", there's extensive indented plan content that should be skipped until the next `⏺` or `>` line.

### Noise Patterns Filtered

```python
patterns = [
    r'⎿\s*\(no content\)',
    r'⎿\s*Found \d+ files',
    r'⎿\s*Read \d+ lines',
    r'⎿\s*Done \(',
    r'⎿\s*Wrote \d+ lines',
    r'/plan to preview',
    r'/plan to edit',
    r'Plan saved to:',
    r'tool uses · [\d.]+k tokens',
    r'\(ctrl\+[a-z] to expand\)',
    r'^… \+\d+ lines',
    r'^=+$',
    r'^Data Flow Analysis:',
    r'flow\.js.*abstra',
    r'analyze-data-.*abstra',
]
```

---

## Directory Structure

```
transcript-cleanup-skill/
├── SKILL.md                      # Skill manifest
├── scripts/
│   └── clean_transcript.py       # Main cleanup script (Python)
└── hooks/
    └── post-export.sh            # Post-export automation hook
```

**Output location:** `.claude/conversation-history/` in project root

---

## Installation

Each component goes in its respective `.claude/` subdirectory:

```bash
# 1. Install the skill (provides the cleanup functionality)
cp -r transcript-cleanup-skill ~/.claude/skills/

# 2. Install hooks (runs automatically after /export)
cp hooks/post-export.sh ~/.claude/hooks/

# 3. Install commands (optional slash commands)
cp commands/*.md ~/.claude/commands/

# 4. Make scripts executable
chmod +x ~/.claude/skills/transcript-cleanup-skill/scripts/clean_transcript.py
chmod +x ~/.claude/hooks/post-export.sh
```

### Directory Structure After Installation

```
~/.claude/
├── skills/
│   └── transcript-cleanup-skill/    # The skill files
│       ├── SKILL.md
│       └── scripts/
│           └── clean_transcript.py
├── hooks/
│   └── post-export.sh               # Hook for auto-cleanup
└── commands/
    └── *.md                         # Slash commands (if any)
```

---

## Dependencies

- Python 3.6+
- `claude` CLI (optional, for AI summaries)

---

## Sample Transformation

**Before (394 lines):**
- ASCII art header
- Token/timing stats throughout
- Plan approval with 100+ lines of indented plan content
- Verbose tool results
- Mixed formatting

**After (130 lines):**
- Clean markdown with `## User` / `## Assistant` headers
- Tool calls as `*[Tool: target]*`
- Written files in code blocks
- Tool usage summary
- File reference list

---

## Future Improvements (Not Implemented)

1. Better handling of partial/truncated file paths in tool results
2. Configurable noise patterns via config file
3. Multiple output formats (JSON, plain text)
4. Conversation threading/linking for multi-session projects
