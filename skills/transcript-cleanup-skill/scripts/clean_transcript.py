#!/usr/bin/env python3
"""
Clean Claude Code transcript exports for readability.
Removes boilerplate, normalizes formatting, extracts file paths.
"""

import re
import sys
from pathlib import Path
from dataclasses import dataclass, field


@dataclass
class TranscriptCleaner:
    messages: list = field(default_factory=list)
    tool_counts: dict = field(default_factory=dict)
    files: set = field(default_factory=set)
    
    # State
    current_role: str = ""
    current_content: list = field(default_factory=list)
    in_plan_block: bool = False
    in_user_answers: bool = False
    in_write_block: bool = False


def is_header_line(line: str) -> bool:
    """Check if line is part of the ASCII header banner."""
    patterns = ['╭', '╰', '│', '▐', '▛', '▜', '▝', '▘', 'Claude Code v', 
                'Welcome back', 'Tips for getting', 'Recent activity',
                'No recent activity', 'Claude Max', 'Claude Pro']
    return any(p in line for p in patterns)


def is_noise_line(line: str) -> bool:
    """Check if line should be filtered out."""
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
    return any(re.search(p, line) for p in patterns)


def extract_files(text: str, files: set):
    """Extract file paths from text."""
    # Match paths like /path/to/file.ext, ~/path, ./path, abstractions/file.json
    for match in re.finditer(r'(?:[~.])?/[\w./-]+\.\w+|abstractions/[\w.-]+\.json', text):
        path = match.group()
        if len(path) > 8 and not path.endswith('.j'):
            files.add(path)


def parse_tool_call(line: str) -> tuple:
    """Parse a tool call, return (tool_name, target) or (None, None)."""
    match = re.match(r'^⏺\s*(Bash|Read|Write|Search|Explore|Grep|Edit|Task|TodoWrite|TodoRead)\((.*)$', line)
    if match:
        tool = match.group(1)
        target = match.group(2).rstrip(')').rstrip('…')
        return tool, target.strip()
    return None, None


def clean_transcript(content: str) -> TranscriptCleaner:
    """Main cleaning function."""
    state = TranscriptCleaner()
    lines = content.split('\n')
    i = 0
    
    def flush_message():
        if state.current_role and state.current_content:
            # Close any open write block
            if state.in_write_block:
                state.current_content.append("```")
                state.in_write_block = False
            
            # Clean up content
            cleaned = []
            for line in state.current_content:
                if line.strip() or line == '':  # Keep intentional blank lines
                    cleaned.append(line)
            if cleaned:
                state.messages.append({
                    'role': state.current_role,
                    'content': cleaned
                })
        state.current_content = []
    
    def start_role(role: str):
        if state.current_role != role:
            flush_message()
            state.current_role = role
    
    # Skip header
    while i < len(lines) and (is_header_line(lines[i]) or not lines[i].strip()):
        i += 1
    
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        # Skip noise
        if is_noise_line(stripped):
            i += 1
            continue
        
        # Skip slash commands
        if re.match(r'^>\s*/\w+', stripped):
            i += 1
            continue
        
        # Skip "Updated plan"
        if '⏺ Updated plan' in line:
            i += 1
            continue
        
        # Handle "User approved Claude's plan" - skip plan content
        if '⏺ User approved' in line:
            state.in_plan_block = True
            i += 1
            continue
        
        # End plan block on next message
        if state.in_plan_block:
            if stripped.startswith('>') or (stripped.startswith('⏺') and 'User approved' not in stripped):
                state.in_plan_block = False
            else:
                i += 1
                continue
        
        # USER MESSAGE: starts with "> "
        if stripped.startswith('> '):
            start_role('user')
            text = stripped[2:]
            state.current_content.append(text)
            extract_files(text, state.files)
            i += 1
            continue
        
        # USER ANSWERED QUESTIONS (handle non-breaking spaces)
        if '⏺' in line and 'User answered' in line:
            start_role('user')
            state.current_content.append("_Answered Claude's questions:_")
            state.current_content.append("")
            state.in_user_answers = True
            i += 1
            continue
        
        # Answer content - handle multi-line answers
        if state.in_user_answers:
            # End on next ⏺ line that's not User answered
            if stripped.startswith('⏺') and 'User answered' not in stripped:
                state.in_user_answers = False
                # Don't continue - process this line
            else:
                # Look for → which indicates an answer
                if '→' in stripped:
                    # Extract just the answer part (after →)
                    answer_text = stripped
                    # Clean up leading markers
                    answer_text = re.sub(r'^[⎿·\s]+', '', answer_text)
                    state.current_content.append(f"- {answer_text}")
                i += 1
                continue
        
        # User message continuation (bare line after >, before ⏺)
        if state.current_role == 'user' and not state.in_user_answers and stripped and not stripped.startswith('⏺') and not stripped.startswith('⎿'):
            state.current_content.append(stripped)
            extract_files(stripped, state.files)
            i += 1
            continue
        
        # TOOL CALL
        tool, target = parse_tool_call(stripped)
        if tool:
            # Close any open write block
            if state.in_write_block:
                state.current_content.append("```")
                state.in_write_block = False
            
            start_role('assistant')
            state.tool_counts[tool] = state.tool_counts.get(tool, 0) + 1
            extract_files(target, state.files)
            
            if tool == 'Bash':
                # Truncate long commands
                display = target.replace('\n', ' ')
                if len(display) > 60:
                    display = display[:57] + '...'
                state.current_content.append(f"\n*[Bash: `{display}`]*")
            elif tool == 'Write':
                # Extract filename
                fname = target
                match = re.search(r'([^/]+\.[a-z]+)$', target)
                if match:
                    fname = match.group(1)
                state.current_content.append(f"\n*[Write: `{fname}`]*\n")
                state.current_content.append("```")
                state.in_write_block = True
            elif tool == 'Read':
                state.current_content.append(f"\n*[Read: `{target}`]*")
            else:
                state.current_content.append(f"\n*[{tool}: {target}]*")
            
            i += 1
            continue
        
        # ASSISTANT MESSAGE
        if stripped.startswith('⏺ '):
            start_role('assistant')
            text = stripped[2:]
            if text:
                state.current_content.append(text)
                extract_files(text, state.files)
            i += 1
            continue
        
        # RESULT LINES (⎿)
        if '⎿' in stripped:
            extract_files(stripped, state.files)
            i += 1
            continue
        
        # CONTINUATION (indented lines under assistant)
        if state.current_role == 'assistant' and line.startswith('  ') and stripped:
            # Skip stray fragments and noise
            if stripped in ['or', 'and'] or re.match(r'^(son\)|odes\.json\))$', stripped):
                i += 1
                continue
            
            # Skip bash output noise
            if re.match(r'^/Users/|^flow\.js|^analyze-data|^Data Flow Analysis', stripped):
                i += 1
                continue
            
            # Preserve structural elements
            state.current_content.append(stripped)
            extract_files(stripped, state.files)
            i += 1
            continue
        
        # BLANK LINE
        if not stripped:
            if state.current_role == 'assistant' and state.current_content:
                state.current_content.append('')
            i += 1
            continue
        
        i += 1
    
    flush_message()
    return state


def format_output(state: TranscriptCleaner) -> str:
    """Format the cleaned transcript as markdown."""
    output = []
    
    for msg in state.messages:
        role = msg['role']
        content = msg['content']
        
        if not content:
            continue
        
        output.append('---')
        output.append('')
        output.append(f'## {role.title()}')
        output.append('')
        
        # Join content intelligently
        para = []
        prev_was_blank = False
        
        for line in content:
            # Skip consecutive blank lines
            if not line.strip():
                if not prev_was_blank and para:
                    output.append(' '.join(para))
                    para = []
                    output.append('')
                prev_was_blank = True
                continue
            
            prev_was_blank = False
            
            # Structural elements stay on own line
            if re.match(r'^(\d+\.|[-*]\s|\||#|\*\*|\*\[|```|_Answered)', line):
                if para:
                    output.append(' '.join(para))
                    para = []
                output.append(line)
            else:
                para.append(line)
        
        if para:
            output.append(' '.join(para))
        
        output.append('')
    
    # Tool summary
    if state.tool_counts:
        output.append('---')
        output.append('')
        output.append('## Tool Usage Summary')
        output.append('')
        for tool, count in sorted(state.tool_counts.items()):
            output.append(f'- **{tool}**: {count}')
        output.append('')
    
    # Files
    if state.files:
        output.append('---')
        output.append('')
        output.append('## Files Referenced')
        output.append('')
        for f in sorted(state.files):
            output.append(f'- `{f}`')
        output.append('')
    
    # Clean up multiple consecutive blank lines
    result = '\n'.join(output)
    result = re.sub(r'\n{3,}', '\n\n', result)
    return result


def main():
    if len(sys.argv) < 2:
        print("Usage: clean_transcript.py <input_file> [output_file]")
        sys.exit(1)
    
    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else input_path.with_suffix('.cleaned.md')
    
    if not input_path.exists():
        print(f"Error: File not found: {input_path}")
        sys.exit(1)
    
    content = input_path.read_text(encoding='utf-8')
    state = clean_transcript(content)
    output = format_output(state)
    
    output_path.write_text(output, encoding='utf-8')
    print(f"Cleaned transcript: {output_path}")


if __name__ == '__main__':
    main()
