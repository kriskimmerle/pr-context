#!/usr/bin/env python3
"""
pr-context - Capture and restore PR context
Remember what you were thinking when you created that PR
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


def run_git(cmd: List[str]) -> Optional[str]:
    """Run a git command and return output"""
    try:
        result = subprocess.run(
            ['git'] + cmd,
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return None


def get_current_branch() -> Optional[str]:
    """Get the current git branch"""
    return run_git(['branch', '--show-current'])


def get_base_branch() -> str:
    """Determine the base branch (usually main or master)"""
    # Try to find default branch
    default = run_git(['symbolic-ref', 'refs/remotes/origin/HEAD'])
    if default:
        return default.split('/')[-1]
    
    # Fallback to common names
    for branch in ['main', 'master', 'develop']:
        exists = run_git(['rev-parse', '--verify', f'origin/{branch}'])
        if exists:
            return branch
    
    return 'main'


def get_changed_files(base: str) -> List[str]:
    """Get list of files changed compared to base branch"""
    output = run_git(['diff', '--name-only', f'origin/{base}...HEAD'])
    if output:
        return output.split('\n')
    return []


def get_commit_messages(base: str) -> List[str]:
    """Get commit messages in this branch"""
    output = run_git(['log', f'origin/{base}..HEAD', '--pretty=format:%s'])
    if output:
        return output.split('\n')
    return []


def get_diff_stats(base: str) -> Dict[str, int]:
    """Get diff statistics"""
    output = run_git(['diff', '--shortstat', f'origin/{base}...HEAD'])
    
    stats = {'files': 0, 'insertions': 0, 'deletions': 0}
    
    if output:
        parts = output.split(',')
        for part in parts:
            part = part.strip()
            if 'file' in part:
                stats['files'] = int(part.split()[0])
            elif 'insertion' in part:
                stats['insertions'] = int(part.split()[0])
            elif 'deletion' in part:
                stats['deletions'] = int(part.split()[0])
    
    return stats


def extract_issue_refs(commits: List[str]) -> List[str]:
    """Extract issue references from commit messages"""
    issues = set()
    
    for commit in commits:
        # Match #123, GH-123, fixes #123, closes #123, etc.
        import re
        patterns = [
            r'#(\d+)',
            r'GH-(\d+)',
            r'(?:fixes?|closes?|resolves?)\s+#(\d+)'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, commit, re.IGNORECASE)
            issues.update(matches)
    
    return sorted(list(issues))


def capture_context(note: Optional[str] = None) -> Dict:
    """Capture the current PR context"""
    branch = get_current_branch()
    if not branch:
        print("Error: Not on a git branch", file=sys.stderr)
        sys.exit(1)
    
    base_branch = get_base_branch()
    changed_files = get_changed_files(base_branch)
    commits = get_commit_messages(base_branch)
    stats = get_diff_stats(base_branch)
    issues = extract_issue_refs(commits)
    
    context = {
        'captured_at': datetime.now().isoformat(),
        'branch': branch,
        'base_branch': base_branch,
        'stats': stats,
        'changed_files': changed_files,
        'commit_count': len(commits),
        'commits': commits,
        'related_issues': issues,
        'note': note
    }
    
    return context


def save_context(context: Dict, branch: str):
    """Save context to .pr-context/<branch>.json"""
    context_dir = Path('.pr-context')
    context_dir.mkdir(exist_ok=True)
    
    # Sanitize branch name for filename
    filename = branch.replace('/', '_') + '.json'
    filepath = context_dir / filename
    
    with open(filepath, 'w') as f:
        json.dump(context, f, indent=2)
    
    print(f"✅ Context saved to {filepath}")
    return filepath


def load_context(branch: Optional[str] = None) -> Optional[Dict]:
    """Load context for a branch"""
    if branch is None:
        branch = get_current_branch()
    
    if not branch:
        return None
    
    context_dir = Path('.pr-context')
    filename = branch.replace('/', '_') + '.json'
    filepath = context_dir / filename
    
    if not filepath.exists():
        return None
    
    with open(filepath) as f:
        return json.load(f)


def format_context(context: Dict) -> str:
    """Format context as human-readable markdown"""
    lines = [
        f"# PR Context: {context['branch']}",
        "",
        f"**Captured:** {context['captured_at']}",
        f"**Base:** {context['base_branch']}",
        ""
    ]
    
    if context.get('note'):
        lines.extend([
            "## Note",
            "",
            context['note'],
            ""
        ])
    
    lines.extend([
        "## Summary",
        "",
        f"- {context['stats']['files']} files changed",
        f"- {context['stats']['insertions']} insertions (+)",
        f"- {context['stats']['deletions']} deletions (-)",
        f"- {context['commit_count']} commits",
        ""
    ])
    
    if context.get('related_issues'):
        lines.extend([
            "## Related Issues",
            "",
            *[f"- #{issue}" for issue in context['related_issues']],
            ""
        ])
    
    if context.get('commits'):
        lines.extend([
            "## Commits",
            "",
            *[f"- {commit}" for commit in context['commits']],
            ""
        ])
    
    if context.get('changed_files'):
        lines.extend([
            "## Changed Files",
            "",
            *[f"- `{file}`" for file in context['changed_files']],
            ""
        ])
    
    return '\n'.join(lines)


def cmd_capture(args):
    """Capture context command"""
    context = capture_context(note=args.note)
    filepath = save_context(context, context['branch'])
    
    if args.show:
        print("\n" + format_context(context))


def cmd_show(args):
    """Show context command"""
    context = load_context(args.branch)
    
    if not context:
        branch = args.branch or get_current_branch()
        print(f"No context found for branch: {branch}", file=sys.stderr)
        sys.exit(1)
    
    print(format_context(context))


def cmd_comment(args):
    """Post context as PR comment using gh CLI"""
    context = load_context(args.branch)
    
    if not context:
        branch = args.branch or get_current_branch()
        print(f"No context found for branch: {branch}", file=sys.stderr)
        sys.exit(1)
    
    markdown = format_context(context)
    
    # Use gh CLI to comment
    try:
        result = subprocess.run(
            ['gh', 'pr', 'comment', '--body', markdown],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("✅ Context posted as PR comment")
        else:
            print(f"Error posting comment: {result.stderr}", file=sys.stderr)
            sys.exit(1)
    
    except FileNotFoundError:
        print("Error: gh CLI not found. Install from https://cli.github.com", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Capture and restore PR context',
        epilog='Never forget what you were thinking when you created that PR'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Capture command
    capture_parser = subparsers.add_parser('capture', help='Capture current context')
    capture_parser.add_argument('--note', '-n', help='Add a note about this PR')
    capture_parser.add_argument('--show', '-s', action='store_true', help='Show captured context')
    capture_parser.set_defaults(func=cmd_capture)
    
    # Show command
    show_parser = subparsers.add_parser('show', help='Show saved context')
    show_parser.add_argument('branch', nargs='?', help='Branch name (default: current)')
    show_parser.set_defaults(func=cmd_show)
    
    # Comment command
    comment_parser = subparsers.add_parser('comment', help='Post context as PR comment (requires gh CLI)')
    comment_parser.add_argument('branch', nargs='?', help='Branch name (default: current)')
    comment_parser.set_defaults(func=cmd_comment)
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    args.func(args)


if __name__ == '__main__':
    main()
