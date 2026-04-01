#!/usr/bin/env python3
"""
Query Experiment Registry — Pilot Version

Usage:
    python query_registry.py --list
    python query_registry.py --experiment <id>
    python query_registry.py --family <family_name>
    python query_registry.py --verdict <pass|fail|inconclusive>
"""

import argparse
import json
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).parent.parent
REGISTRY_FILE = WORKSPACE_ROOT / "data" / "registries" / "experiment_registry.json"


def load_registry():
    if not REGISTRY_FILE.exists():
        print(f"Registry not found: {REGISTRY_FILE}")
        sys.exit(1)
    with open(REGISTRY_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def format_experiment(exp: dict) -> str:
    lines = [
        f"Experiment ID: {exp.get('experiment_id', 'N/A')}",
        f"Title: {exp.get('title', 'N/A')}",
        f"Family: {exp.get('family', 'N/A')}",
        f"Verdict: {exp.get('verdict', 'N/A')}",
        f"Status: {exp.get('status', 'N/A')}",
        f"Created: {exp.get('created_at', 'N/A')}",
    ]
    if exp.get("what_changed"):
        lines.append(f"What changed: {exp.get('what_changed')}")
    if exp.get("key_findings"):
        lines.append(f"Key findings: {exp.get('key_findings')}")
    if exp.get("next_action"):
        lines.append(f"Next action: {exp.get('next_action')}")
    return "\n  ".join(lines)


def cmd_list(registry: dict):
    experiments = registry.get("experiments", [])
    print(f"Total experiments: {len(experiments)}\n")

    verdict_colors = {
        "pass": "\033[92m",
        "fail": "\033[91m",
        "inconclusive": "\033[93m",
        "dropped": "\033[90m",
    }
    RESET = "\033[0m"

    for i, exp in enumerate(experiments):
        vid = exp.get("experiment_id", "?")
        title = exp.get("title", "?")[:50]
        verdict = exp.get("verdict", "?")
        family = exp.get("family", "?")
        color = verdict_colors.get(verdict, "")
        print(f"{i+1:3}. [{color}{verdict:12}{RESET}] {vid:30} | {family:30} | {title}")


def cmd_experiment(registry: dict, exp_id: str):
    experiments = registry.get("experiments", [])
    for exp in experiments:
        if exp.get("experiment_id") == exp_id:
            print(f"\n{'='*60}")
            print(format_experiment(exp))
            print(f"{'='*60}\n")
            return
    print(f"Experiment not found: {exp_id}")


def cmd_family(registry: dict, family: str):
    experiments = registry.get("experiments", [])
    matches = [e for e in experiments if family.lower() in e.get("family", "").lower()]

    print(f"Found {len(matches)} experiment(s) matching family '{family}':\n")
    for exp in matches:
        print(f"  {exp.get('experiment_id')} | verdict={exp.get('verdict')} | {exp.get('title', '')[:60]}")


def cmd_verdict(registry: dict, verdict: str):
    experiments = registry.get("experiments", [])
    matches = [e for e in experiments if e.get("verdict") == verdict]

    print(f"Found {len(matches)} experiment(s) with verdict '{verdict}':\n")
    for exp in matches:
        print(f"  {exp.get('experiment_id')} | {exp.get('family', 'N/A')} | {exp.get('title', '')[:60]}")


def cmd_summary(registry: dict):
    experiments = registry.get("experiments", [])
    verdict_counts = {}
    family_counts = {}

    for exp in experiments:
        v = exp.get("verdict", "unknown")
        f = exp.get("family", "unknown")
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
        family_counts[f] = family_counts.get(f, 0) + 1

    print("\n=== Registry Summary ===")
    print(f"Total experiments: {len(experiments)}")
    print("\nBy verdict:")
    for v, c in sorted(verdict_counts.items()):
        print(f"  {v}: {c}")
    print("\nBy family:")
    for f, c in sorted(family_counts.items()):
        print(f"  {f}: {c}")

    if registry.get("current_objective"):
        print(f"\nCurrent objective: {registry['current_objective']}")


def main():
    parser = argparse.ArgumentParser(description="Query Experiment Registry")
    parser.add_argument("--list", action="store_true", help="List all experiments")
    parser.add_argument("--experiment", type=str, help="Show specific experiment by ID")
    parser.add_argument("--family", type=str, help="Filter by family name")
    parser.add_argument("--verdict", type=str, help="Filter by verdict (pass/fail/inconclusive)")
    parser.add_argument("--summary", action="store_true", help="Show registry summary")

    args = parser.parse_args()

    registry = load_registry()

    if args.list:
        cmd_list(registry)
    elif args.experiment:
        cmd_experiment(registry, args.experiment)
    elif args.family:
        cmd_family(registry, args.family)
    elif args.verdict:
        cmd_verdict(registry, args.verdict)
    elif args.summary:
        cmd_summary(registry)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
