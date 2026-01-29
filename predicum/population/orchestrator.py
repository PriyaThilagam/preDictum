from typing import List

from predicum.config import COMPLEXITY_THRESHOLD, DEPENDENCY_THRESHOLD
from predicum.types import Finding
from predicum.world.digital_twin import DigitalTwin


class AgentOrchestrator:
    def __init__(self) -> None:
        self.agents = [
            ArchitectAgent(),
            PerformanceHunterAgent(),
            SecuritySentryAgent(),
            LibrarianAgent(),
        ]

    # ✅ used by automation (structured output)
    def analyze(self, twin: DigitalTwin) -> List[Finding]:
        findings: List[Finding] = []
        for agent in self.agents:
            findings.extend(agent.analyze(twin))
        return findings

    # ✅ used by humans (text report)
    def run_analysis(self, twin: DigitalTwin) -> str:
        findings = self.analyze(twin)

        # sort by severity
        order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
        findings.sort(key=lambda f: order.get(f.severity, 99))

        lines: List[str] = []
        lines.append("PRE-DICTUM AGENT ANALYSIS REPORT")
        lines.append("-" * 70)

        for f in findings:
            loc = f" ({f.node_id})" if f.node_id else ""
            lines.append(f"[{f.severity}] {f.agent}: {f.title}{loc}")
            lines.append(f"  {f.detail}")
            lines.append("")

        lines.append("-" * 70)
        lines.append(f"Total findings: {len(findings)}")
        return "\n".join(lines)


class ArchitectAgent:
    name = "Architect Agent"

    def analyze(self, twin: DigitalTwin) -> List[Finding]:
        findings: List[Finding] = []

        cycles = twin.detect_circular_dependencies()
        if cycles:
            for c in cycles[:5]:
                findings.append(
                    Finding(
                        agent=self.name,
                        severity="HIGH",
                        title="Circular dependency detected",
                        detail="Cycle: " + " -> ".join(c),
                    )
                )
        else:
            findings.append(
                Finding(
                    agent=self.name,
                    severity="INFO",
                    title="No circular dependencies found",
                    detail="Twin graph contains no detected cycles (best-effort).",
                )
            )

        hi = twin.find_high_complexity_nodes(COMPLEXITY_THRESHOLD)
        for n in hi:
            findings.append(
                Finding(
                    agent=self.name,
                    severity="MEDIUM" if n.complexity < COMPLEXITY_THRESHOLD + 5 else "HIGH",
                    title="High complexity function/method",
                    detail=(
                        f"Complexity score={n.complexity} (threshold={COMPLEXITY_THRESHOLD}). "
                        "Consider refactoring."
                    ),
                    node_id=n.id,
                )
            )

        return findings


class PerformanceHunterAgent:
    name = "Performance Hunter"

    def analyze(self, twin: DigitalTwin) -> List[Finding]:
        findings: List[Finding] = []

        # heuristic: high outgoing calls + high complexity = hotspot
        for n in twin.nodes.values():
            if n.kind not in ("function", "method"):
                continue
            out_calls = [e for e in twin.outgoing_edges(n.id) if e.relation == "calls"]
            score = n.complexity + len(out_calls)
            if score >= COMPLEXITY_THRESHOLD + 3:
                findings.append(
                    Finding(
                        agent=self.name,
                        severity="MEDIUM",
                        title="Potential performance hotspot",
                        detail=(
                            f"Hotspot score={score} (complexity {n.complexity} + calls {len(out_calls)}). "
                            "Consider profiling."
                        ),
                        node_id=n.id,
                    )
                )

        if not findings:
            findings.append(
                Finding(
                    agent=self.name,
                    severity="INFO",
                    title="No obvious hotspots",
                    detail="No functions exceeded the simple hotspot heuristic threshold.",
                )
            )

        return findings


class SecuritySentryAgent:
    name = "Security Sentry"

    def analyze(self, twin: DigitalTwin) -> List[Finding]:
        findings: List[Finding] = []

        # heuristic tags based on names
        for n in twin.nodes.values():
            if n.kind not in ("function", "method"):
                continue

            lname = n.name.lower()
            if "password" in lname or "auth" in lname or "login" in lname:
                findings.append(
                    Finding(
                        agent=self.name,
                        severity="MEDIUM",
                        title="Security-sensitive area detected",
                        detail=(
                            "Function appears related to authentication/password handling. "
                            "Ensure strong validation and no hardcoded secrets."
                        ),
                        node_id=n.id,
                    )
                )

        # hardcoded admin logic signal (sample demo)
        for n in twin.nodes.values():
            if "login_user" in n.id:
                findings.append(
                    Finding(
                        agent=self.name,
                        severity="HIGH",
                        title="Potential hardcoded credential logic",
                        detail=(
                            "Detected login-related function. Verify no hardcoded credentials and enforce "
                            "secure storage + rate limiting."
                        ),
                        node_id=n.id,
                    )
                )

        if not findings:
            findings.append(
                Finding(
                    agent=self.name,
                    severity="INFO",
                    title="No security flags",
                    detail="No obvious security-sensitive patterns detected (heuristic).",
                )
            )

        return findings


class LibrarianAgent:
    name = "Librarian Agent"

    def analyze(self, twin: DigitalTwin) -> List[Finding]:
        findings: List[Finding] = []

        missing = [
            n for n in twin.nodes.values()
            if n.kind in ("class", "function", "method") and not n.docstring
        ]
        if missing:
            for n in missing[:8]:
                findings.append(
                    Finding(
                        agent=self.name,
                        severity="LOW",
                        title="Missing docstring",
                        detail="Add a short docstring to keep the Twin map accurate and maintainable.",
                        node_id=n.id,
                    )
                )
        else:
            findings.append(
                Finding(
                    agent=self.name,
                    severity="INFO",
                    title="Documentation coverage looks good",
                    detail="All scanned classes/functions/methods contain docstrings.",
                )
            )

        # dependency fan-in heuristic
        for n in twin.nodes.values():
            if n.kind not in ("function", "method"):
                continue
            incoming = [e for e in twin.incoming_edges(n.id) if e.relation == "calls"]
            if len(incoming) >= DEPENDENCY_THRESHOLD:
                findings.append(
                    Finding(
                        agent=self.name,
                        severity="MEDIUM",
                        title="High fan-in function",
                        detail=f"Called by {len(incoming)} functions; changes may have wide impact.",
                        node_id=n.id,
                    )
                )

        return findings
