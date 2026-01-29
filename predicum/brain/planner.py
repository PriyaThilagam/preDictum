from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from predicum.types import Finding


class ActionPlanner:
    """
    Converts agent findings into an actionable plan.
    MVP rule-based planner (safe + deterministic).
    """

    def build_plan(self, findings: List[Finding]) -> Dict:
        actions: List[Dict] = []

        # RULE 1: Security -> remove hardcoded admin credential (sample demo)
        for f in findings:
            if f.agent.lower().startswith("security") and "hardcoded" in f.title.lower():
                actions.append(
                    {
                        "id": "SEC-001",
                        "title": "Remove hardcoded admin credential logic",
                        "priority": "P0",
                        "target_file": "sample_data/sample_code.py",
                        "patch_type": "replace_block",
                        "reason": f.detail,
                        "replace": {
                            "old_block": (
                                '        if username == "admin":\n'
                                '            if password == "admin123":  # Bad practice!\n'
                                '                return "admin_token"\n'
                                "            else:\n"
                                "                return None\n"
                            ),
                            "new_block": (
                                '        if username == "admin":\n'
                                '            # SECURITY: removed hardcoded credential.\n'
                                '            # TODO: integrate secure admin authentication (hashed secrets / IAM / SSO).\n'
                                "            return None\n"
                            ),
                        },
                    }
                )
                break  # only add once

        # RULE 2: High complexity -> suggest refactor plan (no code patch in MVP)
        for f in findings:
            if "high complexity" in f.title.lower():
                actions.append(
                    {
                        "id": "ARCH-REF-001",
                        "title": "Refactor high complexity method",
                        "priority": "P1",
                        "target_node": f.node_id,
                        "patch_type": "plan_only",
                        "reason": f.detail,
                        "suggestion": "Split into smaller helper functions and add unit tests for each branch.",
                    }
                )

        return {
            "summary": {
                "total_findings": len(findings),
                "total_actions": len(actions),
            },
            "actions": actions,
            "raw_findings": [asdict(x) for x in findings],
        }
