import json

from predicum.world.digital_twin import DigitalTwin
from predicum.population.orchestrator import AgentOrchestrator
from predicum.lab.predictive_engine import PredictiveEngine
from predicum.output.writers import write_json, write_text
from predicum.config import TWIN_OUTPUT_JSON, REPORT_OUTPUT_TXT
from predicum.brain.planner import ActionPlanner
from predicum.output.patch_writer import (
    apply_actions_and_generate_patches,
    write_pr_report,
)


def print_header(text: str) -> None:
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")


def main() -> None:
    print_header("🌌 PreDictum - Self-Evolving Software Ecosystem (MVP)")
    print("Building a Digital Twin where agents analyze, predict, and propose changes.\n")

    # ------------------------------------------------------------------
    # STEP 1: Digital Twin (World)
    # ------------------------------------------------------------------
    print_header("STEP 1: Building the Digital Twin")
    twin = DigitalTwin()
    twin.scan_file("sample_data/sample_code.py")

    print(f"✓ Twin created with {len(twin.nodes)} nodes")
    print(f"✓ Found {len(twin.edges)} edges")

    write_json(TWIN_OUTPUT_JSON, twin.get_graph_data())
    print(f"✓ Graph exported to {TWIN_OUTPUT_JSON}")

    # ------------------------------------------------------------------
    # STEP 2: Agents (Population)
    # ------------------------------------------------------------------
    print_header("STEP 2: Deploying AI Agents (Population)")
    orchestrator = AgentOrchestrator()

    report = orchestrator.run_analysis(twin)
    print(report)

    write_text(REPORT_OUTPUT_TXT, report)
    print(f"\n✓ Full report saved to {REPORT_OUTPUT_TXT}")

    # ------------------------------------------------------------------
    # STEP 3: Predictive Engine (Lab)
    # ------------------------------------------------------------------
    print_header("STEP 3: Predictive 'What-If' Engine")
    engine = PredictiveEngine(twin)

    print("Scenario: What if we get 10x more users tomorrow?\n")
    scenario = engine.predict_scale_impact(user_multiplier=10)
    print(engine.generate_report(scenario))

    print("\n" + "-" * 70)
    print("Scenario: What if we refactor OrderProcessor.process_order?\n")
    impact = engine.predict_refactor_impact(
        "sample_code.py::OrderProcessor.process_order"
    )
    print(json.dumps(impact, indent=2))

    print("\n" + "-" * 70)
    print("Scenario: What if UserAuthentication.validate_password fails?\n")
    fail = engine.simulate_failure(
        "sample_code.py::UserAuthentication.validate_password"
    )
    print(json.dumps(fail, indent=2))

    # ------------------------------------------------------------------
    # STEP 4: Autonomous PR Artifacts (Automation MVP)
    # ------------------------------------------------------------------
    print_header("STEP 4: Autonomous PR Artifacts (Automation)")

    findings = orchestrator.analyze(twin)

    planner = ActionPlanner()
    plan = planner.build_plan(findings)

    write_json("generated/pr_plan.json", plan)
    print("✓ Action plan saved to generated/pr_plan.json")

    patches = apply_actions_and_generate_patches(plan, repo_root=".")
    if patches:
        print(f"✓ Generated {len(patches)} patch(es) in generated/patches/")
    else:
        print("✓ No safe patches generated (plan still created).")

    write_pr_report(plan, patches, "generated/pr_report.md")
    print("✓ PR report written to generated/pr_report.md")

    # ------------------------------------------------------------------
    print_header("✅ DONE")
    print("Automation complete.")
    print("Check:")
    print(" - generated/pr_plan.json")
    print(" - generated/pr_report.md")
    print(" - generated/patches/")
    print("\nOpen visualization/visualization.html to view the graph.\n")


if __name__ == "__main__":
    main()
