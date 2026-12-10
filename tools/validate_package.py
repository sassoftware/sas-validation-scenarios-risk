# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

#!/usr/bin/env python3
"""Validate the scenario package in this repository.

Checks release-manifest.yaml and every scenario it lists: ids, paths, entrypoints,
workload definitions and required resources. It also warns about scenario directories
and test files that exist on disk but are not registered in the manifest, which is
how newly added content that has not been registered yet gets noticed.

Layout rules for application groups: a scenario under scenarios/<app>/ must have an id starting with
"<app>-", every application folder needs a README.md, workload names must be unique across
workload-definitions/, and that folder must stay flat (the framework ignores subfolders).

Usage:
  tools/validate_package.py [--root DIR] [--tag vYYYY.MM[.N][.devM]] [--expected-repository GROUP/NAME]
                            [--strict]

Versions are YYYY.MM for the first release of a cadence and YYYY.MM.N (N >= 1) for patches.
Pre-release builds add a ".dev" or ".devM" suffix, e.g. 2026.09.dev or 2026.09.dev2.
Release tags are the version prefixed with "v", e.g. v2026.09, v2026.09.1 or v2026.09.dev.

--tag                  also require tag == "v" + manifest version and viya-cadence == YYYY.MM
--expected-repository  also require manifest repository to match (skipped when omitted)
--strict               treat warnings as errors
"""
import argparse
import difflib
import re
import sys
from pathlib import Path
from typing import Optional

import yaml

VERSION_PATTERN = r"\d{4}\.\d{2}(?:\.[1-9]\d*)?(?:\.dev\d*)?"


def missing_path_error(scenario_id: str, kind: str, shown: str, target: Path, key: str,
                       config_rel: Path, base_desc: str, root: Path) -> str:
    """Describe a missing path: where it is declared, how it is resolved and the closest existing match."""
    lines = [f"[{scenario_id}] missing {kind}: {shown}",
             f"    declared under '{key}' in {config_rel} (paths are relative to {base_desc})"]
    parent = target.parent
    if parent.is_dir():
        candidates = [c.name for c in parent.iterdir() if not c.name.startswith(".")]
        exact_case = [c for c in candidates if c.lower() == target.name.lower() and c != target.name]
        close = exact_case or difflib.get_close_matches(target.name, candidates, n=1, cutoff=0.6)
        if close:
            suggestion = (parent / close[0]).relative_to(root)
            lines.append(f"    did you mean {suggestion}?"
                         + (" (names differ only in letter case)" if exact_case else ""))
    else:
        lines.append(f"    directory {parent.relative_to(root) if parent.is_relative_to(root) else parent} does not exist")
    return "\n".join(lines)


SHARED_SCENARIO_DIRS = {"common"}


def is_application_dir(path: Path) -> bool:
    """A folder directly under scenarios/ that groups one application's scenarios.

    Folders holding a scenario-config.yaml themselves are plugin-level scenarios (e.g. logon-smoke),
    and scenarios/common holds plugin-common libraries.
    """
    return (path.is_dir() and not path.name.startswith(".") and path.name not in SHARED_SCENARIO_DIRS
            and not (path / "scenario-config.yaml").is_file())


def application_of(root: Path, scenario_root: Path) -> Optional[str]:
    """Application name for a scenario under scenarios/<app>/..., or None for plugin-level scenarios."""
    try:
        parts = scenario_root.resolve().relative_to((root / "scenarios").resolve()).parts
    except ValueError:
        return None
    if len(parts) < 2:
        return None
    return parts[0] if is_application_dir(root / "scenarios" / parts[0]) else None


def check_workload_definitions(root: Path, errors: list[str], warnings: list[str]) -> None:
    """The framework reads workload-definitions/ flat, and workload names must be unique in the plugin."""
    definitions_dir = root / "workload-definitions"
    if not definitions_dir.is_dir():
        return
    seen: dict[str, Path] = {}
    for item in sorted(definitions_dir.iterdir()):
        rel = item.relative_to(root)
        if item.name.startswith(".") or item.name == "README.md":
            continue
        if item.is_dir():
            warnings.append(f"{rel} is a folder; the framework only reads workload definitions directly "
                            "in workload-definitions/")
            continue
        if item.suffix not in {".yaml", ".yml"}:
            warnings.append(f"{rel} is not a .yaml/.yml file and is ignored by the framework")
            continue
        try:
            data = yaml.safe_load(item.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            errors.append(f"{rel} is not valid YAML: {error}")
            continue
        root_key = data.get("workload-definitions") if isinstance(data, dict) else None
        specs = root_key.get("workload-definition-specs") if isinstance(root_key, dict) else None
        if not isinstance(specs, list):
            errors.append(f"{rel} has no 'workload-definitions.workload-definition-specs' list")
            continue
        for spec in specs:
            name = spec.get("name") if isinstance(spec, dict) else None
            if not isinstance(name, str) or not name:
                errors.append(f"{rel} has a workload definition spec without a name")
                continue
            if name in seen:
                errors.append(f"Duplicate workload name '{name}' in {rel} and {seen[name].relative_to(root)}")
            else:
                seen[name] = item


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="package root (default: current directory)")
    parser.add_argument("--tag", help="release tag to check the manifest against")
    parser.add_argument("--expected-repository", help="repository path the manifest must declare")
    parser.add_argument("--strict", action="store_true", help="fail on warnings")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    manifest_path = root / "release-manifest.yaml"
    if not manifest_path.is_file():
        print(f"ERROR: {manifest_path} not found", file=sys.stderr)
        return 1
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        print("ERROR: release-manifest.yaml must contain a mapping", file=sys.stderr)
        return 1

    for field in ("name", "version", "viya-cadence", "repository", "scenarios"):
        if field not in manifest:
            errors.append(f"release-manifest.yaml is missing '{field}'")

    raw_version = manifest.get("version")
    if raw_version is not None and not isinstance(raw_version, str):
        # Unquoted YAML like 2026.10 parses as the float 2026.1.
        errors.append(f"Manifest version must be a quoted string, e.g. version: \"2026.10\" "
                      f"(unquoted, YAML reads it as the number {raw_version})")
    version = str(raw_version or "")
    cadence = str(manifest.get("viya-cadence", ""))
    if version and not re.fullmatch(VERSION_PATTERN, version):
        errors.append(f"Manifest version must be YYYY.MM[.N][.dev[M]] with N >= 1: {version}")
    if version and cadence and ".".join(version.split(".")[:2]) != cadence:
        errors.append(f"Manifest viya-cadence '{cadence}' does not match version '{version}'")

    if args.tag:
        if not re.fullmatch("v" + VERSION_PATTERN, args.tag):
            errors.append(f"Release tag must be vYYYY.MM[.N][.dev[M]] with N >= 1: {args.tag}")
        if f"v{version}" != args.tag:
            errors.append(f"Release tag '{args.tag}' does not match manifest version '{version}' (expected 'v{version}')")

    if args.expected_repository and manifest.get("repository") != args.expected_repository:
        errors.append(
            f"Manifest repository '{manifest.get('repository')}' does not match '{args.expected_repository}'"
        )

    registered_paths: set[Path] = set()
    scenario_ids: set[str] = set()
    for scenario in manifest.get("scenarios") or []:
        if not isinstance(scenario, dict):
            errors.append("Every scenario entry must be a mapping")
            continue
        scenario_id = scenario.get("id")
        scenario_path = scenario.get("path")
        if not isinstance(scenario_id, str) or not scenario_id:
            errors.append("Every scenario must have a non-empty id")
            continue
        if scenario_id in scenario_ids:
            errors.append(f"Duplicate scenario id: {scenario_id}")
        scenario_ids.add(scenario_id)
        if not isinstance(scenario_path, str) or not scenario_path:
            errors.append(f"Scenario '{scenario_id}' has no path")
            continue

        scenario_root = root / scenario_path
        registered_paths.add(scenario_root.resolve())
        app = application_of(root, scenario_root)
        if app and not scenario_id.startswith(f"{app}-"):
            errors.append(f"Scenario '{scenario_id}' is in application folder scenarios/{app} "
                          f"and its id must start with '{app}-'")
        config_path = scenario_root / "scenario-config.yaml"
        if not config_path.is_file():
            errors.append(f"Scenario '{scenario_id}' is missing {scenario_path}/scenario-config.yaml")
            continue
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        config = config.get("scenario-config", {}) if isinstance(config, dict) else {}
        if not isinstance(config, dict):
            errors.append(f"{config_path} has no 'scenario-config' mapping")
            continue
        if config.get("id") != scenario_id:
            errors.append(f"Scenario id mismatch in {scenario_path}/scenario-config.yaml "
                          f"(found '{config.get('id')}', expected '{scenario_id}')")

        config_rel = config_path.relative_to(root)
        entrypoints = config.get("entrypoints") or []
        for entrypoint in entrypoints:
            if not (scenario_root / entrypoint).is_file():
                errors.append(missing_path_error(scenario_id, "entrypoint", f"{scenario_path}/{entrypoint}",
                                                 scenario_root / entrypoint, "entrypoints", config_rel,
                                                 f"the scenario folder {scenario_path}", root))
        for resource in config.get("required-resources") or []:
            if not (root / resource).exists():
                errors.append(missing_path_error(scenario_id, "required resource", resource, root / resource,
                                                 "required-resources", config_rel, "the package root", root))
        for workload in config.get("workload-definitions") or []:
            if not (root / workload).is_file():
                errors.append(missing_path_error(scenario_id, "workload definition", workload, root / workload,
                                                 "workload-definitions", config_rel, "the package root", root))

        # Tests on disk that are neither entrypoints nor modules imported by one.
        tests_dir = scenario_root / "tests"
        if tests_dir.is_dir():
            declared = {(scenario_root / e).resolve() for e in entrypoints}
            imported = set()
            for entry in declared:
                if entry.is_file():
                    imported.update(re.findall(r"^\s*(?:from|import)\s+(\w+)", entry.read_text(encoding="utf-8"), re.M))
            for test_file in sorted(tests_dir.glob("*.py")):
                if test_file.resolve() not in declared and test_file.stem not in imported:
                    warnings.append(f"[{scenario_id}] {test_file.relative_to(root)} is not listed in entrypoints")
        if not entrypoints:
            errors.append(f"[{scenario_id}] declares no entrypoints; the framework requires at least one")

    for config_path in sorted((root / "scenarios").rglob("scenario-config.yaml")):
        if config_path.parent.resolve() not in registered_paths:
            warnings.append(f"{config_path.parent.relative_to(root)} is not registered in release-manifest.yaml")

    scenarios_dir = root / "scenarios"
    if scenarios_dir.is_dir():
        for child in sorted(scenarios_dir.iterdir()):
            if is_application_dir(child) and not (child / "README.md").is_file():
                warnings.append(f"Application folder {child.relative_to(root)} has no README.md")

    check_workload_definitions(root, errors, warnings)

    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)

    if errors or (args.strict and warnings):
        print(f"Validation failed: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"Validation passed: {len(scenario_ids)} scenario(s), {len(warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
