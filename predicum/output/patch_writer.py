from __future__ import annotations

import difflib
import os
from typing import Dict, List, Tuple

from predicum.utils import ensure_dir


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _write_text(path: str, text: str) -> None:
    ensure_dir(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _unified_diff(old: str, new: str, fromfile: str, tofile: str) -> str:
    old_lines = old.splitlines(keepends=True)
    new_lines = new.splitlines(keepends=True)
    diff = difflib.unified_diff(old_lines, new_lines, fromfile=fromfile, tofile=tofile)
    return "".join(diff)


def apply_actions_and_generate_patches(plan: Dict, repo_root: str = ".") -> List[Tuple[str, str]]:
    """
    Creates patch files in generated/patches/.
    Returns list of (patch_path, title).
    """
    patches: List[Tuple[str, str]] = []
    actions = plan.get("actions", [])

    patch_dir = os.path.join(repo_root, "generated", "patches")
    os.makedirs(patch_dir, exist_ok=True)

    counter = 1
    for action in actions:
        if action.get("patch_type") != "replace_block":
            continue

        target_file = action["target_file"]
        abs_path = os.path.join(repo_root, target_file)

        old = _read_text(abs_path)
        old_block = action["replace"]["old_block"]
        new_block = action["replace"]["new_block"]

        if old_block not in old:
            # If block doesn't match exactly, skip safely (no errors)
            continue

        new = old.replace(old_block, new_block)

        diff_text = _unified_diff(
            old,
            new,
            fromfile=f"a/{target_file}",
            tofile=f"b/{target_file}",
        )

        patch_name = f"{counter:04d}_{action['id'].lower()}.diff"
        patch_path = os.path.join(patch_dir, patch_name)
        _write_text(patch_path, diff_text)

        patches.append((patch_path, action["title"]))
        counter += 1

    return patches


def write_pr_report(plan: Dict, patch_list: List[Tuple[str, str]], output_path: str) -> None:
    """
    Writes a PR-style markdown report.
    """
    lines: List[str] = []
    lines.append("# PreDictum Autonomous PR Proposal (MVP)\n")
    lines.append("This PR proposal was generated automatically from agent findings.\n")

    lines.append("## Summary\n")
    lines.append(f"- Findings analyzed: **{plan.get('summary', {}).get('total_findings', 0)}**")
    lines.append(f"- Actions proposed: **{plan.get('summary', {}).get('total_actions', 0)}**")
    lines.append(f"- Patches generated: **{len(patch_list)}**\n")

    lines.append("## Patches\n")
    if not patch_list:
        lines.append("- No patches generated (no matching safe transformation found).\n")
    else:
        for p, title in patch_list:
            # show relative path
            rel = p.replace("\\", "/")
            lines.append(f"- `{rel}` — {title}")
        lines.append("")

    lines.append("## Actions (Plan)\n")
    for action in plan.get("actions", []):
        lines.append(f"### {action.get('id')} — {action.get('title')}")
        lines.append(f"- Priority: **{action.get('priority')}**")
        if action.get("target_file"):
            lines.append(f"- Target file: `{action.get('target_file')}`")
        if action.get("target_node"):
            lines.append(f"- Target node: `{action.get('target_node')}`")
        lines.append(f"- Reason: {action.get('reason')}")
        if action.get("suggestion"):
            lines.append(f"- Suggestion: {action.get('suggestion')}")
        lines.append("")

    _write_text(output_path, "\n".join(lines))
