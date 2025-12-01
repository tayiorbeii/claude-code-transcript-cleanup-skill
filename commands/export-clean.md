# /export-clean

Clean a Claude Code transcript export file.

## Usage

```
/export-clean [file]
```

## Arguments

- `file` (optional): Path to a transcript file to clean. Can be:
  - A file reference like `@filename.txt`
  - An absolute or relative path
  - If omitted, you'll be prompted to specify a file

## Behavior

When invoked:

1. **If no file argument provided:**
   - Ask which transcript file to clean
   - Wait for user to provide a file path or reference

2. **If file argument provided:**
   - Validate the file exists
   - Check if it's a Claude Code transcript (look for characteristic markers like `⏺`, `╭─`, or `> ` user message patterns)
   - If not a valid transcript, inform user and stop
   - If valid, proceed with cleaning

3. **Clean the transcript:**
   - Run the cleanup script: `python3 ~/.claude/skills/transcript-cleanup/scripts/clean_transcript.py <input> <output>`
   - Output file should be named `<original-basename>-cleaned.md` in the same directory, or prompt user for output location

4. **Offer AI processing:**
   - Ask if user wants to generate a summary or run a custom prompt
   - Use `claude -p` to process if requested

## Transcript Detection

A file is considered a Claude Code transcript if it contains ANY of:
- `⏺` (assistant message marker)
- `╭─` or `╰─` (box drawing from header)
- Lines starting with `> ` followed by user content
- `claude code` or `Claude Code` text

If none of these markers are found, inform the user this doesn't appear to be a Claude Code transcript.

## Examples

```
/export-clean
# Prompts: "Which transcript file would you like to clean?"

/export-clean @my-session.txt
# Cleans the referenced file directly

/export-clean ~/.claude/transcripts/2024-01-15-session.txt
# Cleans the specified path
```
