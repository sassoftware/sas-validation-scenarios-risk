# Copyright © 2026, SAS Institute Inc., Cary, NC, USA.  All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0

import copy
import os
import re
from pathlib import Path
from typing import TypedDict

import yaml


class TestParameters(TypedDict):
    cycle_id: str
    cycle_date: str
    version: str
    model: str
    stage_rule: str
    organization: str


_DEFAULT_PARAMS: TestParameters = {
    "cycle_id": "TST-2018012",
    "cycle_date": "2018-12-31",
    "version": "2026.09",
    "model": "ACLCurves",
    "stage_rule": "ACL_Stage",
    "organization": "Organization > SAS Bank > SAS Bank 1",
}


def _find_resource_path(filename: str) -> Path:
    candidates = [
        Path(filename),
        Path(__file__).resolve().parent / filename,
        Path(__file__).resolve().parent.parent / "resources" / filename,
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


def _load_yaml(p: Path) -> dict:
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_test_parameters() -> TestParameters:
    """Load ACL test parameters from acl-params.yaml and allow env var overrides."""
    raw = _load_yaml(_find_resource_path("acl-params.yaml"))
    merged = {**_DEFAULT_PARAMS, **{k: str(v) for k, v in raw.items() if v is not None}}

    return {
        "cycle_id": os.getenv("ACL_CYCLE_ID") or os.getenv("CYCLE_ID") or merged["cycle_id"],
        "cycle_date": os.getenv("ACL_CYCLE_DATE") or os.getenv("CYCLE_DATE") or merged["cycle_date"],
        "version": os.getenv("ACL_VERSION") or os.getenv("VERSION") or merged["version"],
        "model": os.getenv("ACL_MODEL") or merged["model"],
        "stage_rule": os.getenv("ACL_STAGE_RULE") or merged["stage_rule"],
        "organization": os.getenv("ACL_ORGANIZATION") or merged["organization"],
    }


def _deep_merge(a: dict, b: dict) -> dict:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _normalize_version(ver: str) -> int:
    digits = "".join(ch for ch in str(ver) if ch.isdigit())
    return int(digits) if digits else 0


def _rule_matches(rule_key: str, current_ver_num: int) -> bool:
    key = str(rule_key).strip()
    m = re.match(r"^(>=|<=|>|<|==|=)?\s*([0-9]+)$", key)
    if m:
        op = m.group(1) or "=="
        target = int(m.group(2))
        return {
            "==": current_ver_num == target,
            "=": current_ver_num == target,
            ">=": current_ver_num >= target,
            "<=": current_ver_num <= target,
            ">": current_ver_num > target,
            "<": current_ver_num < target,
        }[op]
    if key.isdigit():
        return current_ver_num == int(key)
    return False


def build_cache() -> dict:
    """Load locators.yaml and merge version-specific overrides."""
    data = _load_yaml(_find_resource_path("locators.yaml"))
    versions = {}
    if isinstance(data, dict) and "versions" in data and isinstance(data["versions"], dict):
        versions = data["versions"] or {}
        base = {k: v for k, v in data.items() if k != "versions"}
    else:
        base = data

    ver = get_test_parameters().get("version")
    if not ver:
        return base

    cur = _normalize_version(ver)
    for rule_key, overrides in versions.items():
        if _rule_matches(rule_key, cur):
            base = _deep_merge(base, overrides)
    return base
