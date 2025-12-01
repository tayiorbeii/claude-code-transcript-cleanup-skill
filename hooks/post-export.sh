#!/bin/bash
# Post-export hook for Claude Code transcript processing
# 
# Installation:
#   1. Copy to ~/.claude/hooks/post-export.sh
#   2. chmod +x ~/.claude/hooks/post-export.sh
#   3. Ensure claude-code-transcript-cleanup skill is at ~/.claude/skills/claude-code-transcript-cleanup/

set -e

EXPORT_FILE="$1"
SKILL_DIR="${HOME}/.claude/skills/claude-code-transcript-cleanup"
DEFAULT_OUTPUT_DIR=".claude/conversation-history"
CONFIG_FILE=".claude/claude-code-transcript-cleanup.conf"

[[ -z "$EXPORT_FILE" ]] && { echo "Error: No export file provided"; exit 1; }
[[ ! -f "$EXPORT_FILE" ]] && { echo "Error: File not found: $EXPORT_FILE"; exit 1; }

echo ""
echo "═══════════════════════════════════════════════════════"
echo "  Claude Code Transcript Cleanup"
echo "═══════════════════════════════════════════════════════"
echo ""

# Check for saved preferences
OUTPUT_DIR=""
if [[ -f "$CONFIG_FILE" ]]; then
    source "$CONFIG_FILE"
    if [[ -n "$SAVED_OUTPUT_DIR" ]]; then
        echo "Found saved output directory: $SAVED_OUTPUT_DIR"
        read -p "Use this location? [Y/n] " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Nn]$ ]]; then
            OUTPUT_DIR="$SAVED_OUTPUT_DIR"
        fi
    fi
fi

# Prompt for output directory if not set
if [[ -z "$OUTPUT_DIR" ]]; then
    echo "Where should cleaned transcripts be saved?"
    echo "  Default: $DEFAULT_OUTPUT_DIR"
    echo ""
    read -p "Enter path (or press Enter for default): " USER_OUTPUT_DIR
    
    if [[ -z "$USER_OUTPUT_DIR" ]]; then
        OUTPUT_DIR="$DEFAULT_OUTPUT_DIR"
    else
        OUTPUT_DIR="$USER_OUTPUT_DIR"
    fi
    
    # Ask if they want to save this preference
    read -p "Save this as default location for this project? [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        mkdir -p "$(dirname "$CONFIG_FILE")"
        echo "SAVED_OUTPUT_DIR=\"$OUTPUT_DIR\"" > "$CONFIG_FILE"
        echo "✓ Saved preference to $CONFIG_FILE"
    fi
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Generate output filenames with timestamp
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
BASENAME=$(basename "${EXPORT_FILE%.txt}")
CLEAN_FILE="${OUTPUT_DIR}/${TIMESTAMP}-${BASENAME}.md"
SUMMARY_FILE="${OUTPUT_DIR}/${TIMESTAMP}-${BASENAME}.summary.md"

echo ""
echo "Processing: $EXPORT_FILE"
echo "Output to:  $OUTPUT_DIR/"
echo ""

# Step 1: Clean the transcript
if [[ -f "${SKILL_DIR}/scripts/clean_transcript.py" ]]; then
    python3 "${SKILL_DIR}/scripts/clean_transcript.py" "$EXPORT_FILE" "$CLEAN_FILE"
    echo "✓ Cleaned transcript: $CLEAN_FILE"
else
    echo "Error: clean_transcript.py not found at ${SKILL_DIR}/scripts/"
    exit 1
fi

# Step 2: AI Processing options
if command -v claude &> /dev/null; then
    echo ""
    echo "───────────────────────────────────────────────────────"
    echo "  AI Processing Options"
    echo "───────────────────────────────────────────────────────"
    echo ""
    echo "  1) Generate standard summary"
    echo "  2) Run custom prompt on transcript"
    echo "  3) Both (summary + custom prompt)"
    echo "  4) Skip AI processing"
    echo ""
    read -p "Choose an option [1-4]: " -n 1 -r AI_CHOICE
    echo ""
    
    DEFAULT_SUMMARY_PROMPT="Summarize this Claude Code conversation in markdown with sections: Overview (1 paragraph), Key Actions (bullet list), Outcomes, and Technical Notes. Be concise."
    
    case $AI_CHOICE in
        1)
            echo ""
            echo "Generating summary..."
            cat "$CLEAN_FILE" | claude -p "$DEFAULT_SUMMARY_PROMPT" > "$SUMMARY_FILE"
            echo "✓ Summary saved: $SUMMARY_FILE"
            ;;
        2)
            echo ""
            echo "Enter your custom prompt for the transcript:"
            echo "(The cleaned transcript will be provided as input)"
            echo ""
            read -p "> " CUSTOM_PROMPT
            if [[ -n "$CUSTOM_PROMPT" ]]; then
                CUSTOM_OUTPUT="${OUTPUT_DIR}/${TIMESTAMP}-${BASENAME}.custom.md"
                echo ""
                echo "Processing with custom prompt..."
                cat "$CLEAN_FILE" | claude -p "$CUSTOM_PROMPT" > "$CUSTOM_OUTPUT"
                echo "✓ Custom output saved: $CUSTOM_OUTPUT"
            else
                echo "No prompt provided, skipping."
            fi
            ;;
        3)
            # Generate summary
            echo ""
            echo "Generating summary..."
            cat "$CLEAN_FILE" | claude -p "$DEFAULT_SUMMARY_PROMPT" > "$SUMMARY_FILE"
            echo "✓ Summary saved: $SUMMARY_FILE"
            
            # Custom prompt
            echo ""
            echo "Enter your custom prompt for the transcript:"
            echo "(The cleaned transcript will be provided as input)"
            echo ""
            read -p "> " CUSTOM_PROMPT
            if [[ -n "$CUSTOM_PROMPT" ]]; then
                CUSTOM_OUTPUT="${OUTPUT_DIR}/${TIMESTAMP}-${BASENAME}.custom.md"
                echo ""
                echo "Processing with custom prompt..."
                cat "$CLEAN_FILE" | claude -p "$CUSTOM_PROMPT" > "$CUSTOM_OUTPUT"
                echo "✓ Custom output saved: $CUSTOM_OUTPUT"
            else
                echo "No custom prompt provided, skipping."
            fi
            ;;
        4|*)
            echo "Skipping AI processing."
            ;;
    esac
else
    echo ""
    echo "Note: claude CLI not found. Install it to enable AI summaries."
fi

echo ""
echo "═══════════════════════════════════════════════════════"
echo "  Done!"
echo "═══════════════════════════════════════════════════════"
echo ""
