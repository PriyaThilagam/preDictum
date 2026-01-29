from typing import Dict, List

from predicum.config import SCALE_COMPLEXITY_WEIGHT, SCALE_DEP_WEIGHT
from predicum.utils import clamp
from predicum.world.digital_twin import DigitalTwin


class PredictiveEngine:
    def __init__(self, twin: DigitalTwin) -> None:
        self.twin = twin

    def predict_scale_impact(self, user_multiplier: int = 10) -> Dict:
        # Heuristic: risk increases with complexity + call-degree
        risks: List[Dict] = []
        for n in self.twin.nodes.values():
            if n.kind not in ("function", "method"):
                continue
            out_calls = [e for e in self.twin.outgoing_edges(n.id) if e.relation == "calls"]
            dep = len(out_calls)
            raw = (SCALE_COMPLEXITY_WEIGHT * n.complexity) + (SCALE_DEP_WEIGHT * dep)
            scaled = raw * (1 + (user_multiplier - 1) / 10.0)
            risk = clamp(scaled / 5.0, 0.0, 10.0)
            risks.append({"node": n.id, "complexity": n.complexity, "deps": dep, "risk": round(risk, 2)})

        risks.sort(key=lambda x: x["risk"], reverse=True)
        return {
            "scenario": f"Scale to {user_multiplier}x users",
            "user_multiplier": user_multiplier,
            "top_bottlenecks": risks[:5],
        }

    def predict_refactor_impact(self, node_id: str) -> Dict:
        if node_id not in self.twin.nodes:
            # try fuzzy matching by suffix
            matches = [nid for nid in self.twin.nodes.keys() if nid.endswith(node_id)]
            if len(matches) == 1:
                node_id = matches[0]
            else:
                return {"error": f"Node not found: {node_id}"}

        incoming = [e.source for e in self.twin.incoming_edges(node_id) if e.relation == "calls"]
        direct_dependents = len(set(incoming))

        risk_level = "LOW"
        if direct_dependents >= 5:
            risk_level = "HIGH"
        elif direct_dependents >= 2:
            risk_level = "MEDIUM"

        estimated_test_time = 5 + direct_dependents * 4

        return {
            "function": node_id,
            "risk_level": risk_level,
            "direct_dependents": direct_dependents,
            "estimated_test_time": estimated_test_time,
            "suggestion": "Refactor behind stable interfaces and add targeted tests before change.",
        }

    def simulate_failure(self, node_id: str) -> Dict:
        if node_id not in self.twin.nodes:
            matches = [nid for nid in self.twin.nodes.keys() if nid.endswith(node_id)]
            if len(matches) == 1:
                node_id = matches[0]
            else:
                return {"error": f"Node not found: {node_id}"}

        # blast radius = nodes that (directly) call this node
        callers = [e.source for e in self.twin.incoming_edges(node_id) if e.relation == "calls"]
        callers = sorted(list(set(callers)))

        recovery = "Add fallback behavior, timeouts, and retries. Isolate failures with circuit breakers."

        return {
            "failed_node": node_id,
            "blast_radius": len(callers),
            "affected_nodes": callers,
            "recovery_strategy": recovery,
        }

    def generate_report(self, scenario: Dict) -> str:
        lines = []
        lines.append(f"SCENARIO REPORT: {scenario.get('scenario', 'Unknown')}")
        lines.append("-" * 70)
        if "top_bottlenecks" in scenario:
            lines.append("Top predicted bottlenecks:")
            for b in scenario["top_bottlenecks"]:
                lines.append(f"- {b['node']} | risk={b['risk']} | complexity={b['complexity']} | deps={b['deps']}")
        lines.append("-" * 70)
        return "\n".join(lines)
