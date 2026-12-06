# /// script
# requires-python = ">=3.11"
# dependencies = ["packaging==26.3"]
# ///

"""Inventory locked Python packages and query the OSV advisory service."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from collections.abc import Mapping, Sequence
from importlib.metadata import distribution
from pathlib import Path
from typing import Final, TypeAlias, TypedDict

OSV_URL: Final = "https://api.osv.dev/v1/querybatch"
PIN: Final = re.compile(r"(?m)^([a-zA-Z0-9_.-]+)==([^\s\\]+)")
JsonValue: TypeAlias = str | int | Sequence["JsonValue"] | Mapping[str, "JsonValue"]


class AuditRow(TypedDict):
    package: str
    version: str
    advisory_ids: list[str]


def read_pins(path: Path) -> list[tuple[str, str]]:
    """Read exact pins from a hash lock."""
    pins = PIN.findall(path.read_text(encoding="utf-8"))
    if not pins or len({name.lower() for name, _ in pins}) != len(pins):
        raise ValueError("Lock must contain unique exact package pins")
    return pins


def advisories(pins: list[tuple[str, str]]) -> list[AuditRow]:
    """Return OSV results in lock order, rejecting partial responses."""
    payload = {"queries": [
        {"package": {"ecosystem": "PyPI", "name": name}, "version": version}
        for name, version in pins
    ]}
    request = urllib.request.Request(
        OSV_URL, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        result = json.load(response)["results"]
    return [{
        "package": name,
        "version": version,
        "advisory_ids": sorted(item["id"] for item in entry.get("vulns", [])),
    } for (name, version), entry in zip(pins, result, strict=True)]


def inventory(pins: list[tuple[str, str]]) -> dict[str, JsonValue]:
    """Inventory the exact distributions installed from the selected lock."""
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name

    components: list[JsonValue] = []
    dependencies: list[JsonValue] = []
    refs = {canonicalize_name(name): f"pkg:pypi/{canonicalize_name(name)}@{version}"
            for name, version in pins}
    for name, version in pins:
        package = distribution(name)
        if package.version != version:
            raise ValueError(f"{name} has {package.version}; lock requires {version}")
        meta = package.metadata
        ref = refs[canonicalize_name(name)]
        component: dict[str, JsonValue] = {
            "type": "library", "bom-ref": ref, "name": name, "version": version, "purl": ref,
            "properties": [{"name": "frontierbridge:packaged-license-path", "value": str(file)}
                           for file in package.files or ()
                           if file.name.lower().startswith(("license", "copying", "notice"))],
        }
        expression = meta.get("License-Expression")
        if expression:
            component["licenses"] = [{"expression": expression}]
        else:
            classifiers = [entry.rsplit(" :: ", 1)[-1] for entry in meta.get_all("Classifier", [])
                           if entry.startswith("License ::")]
            if classifiers:
                component["licenses"] = [{"license": {"name": entry}} for entry in classifiers]
        components.append(component)
        requirements = (Requirement(text) for text in package.requires or ())
        depends_on = {
            refs[canonicalize_name(req.name)] for req in requirements
            if (req.marker is None or req.marker.evaluate())
            and canonicalize_name(req.name) in refs
        }
        dependencies.append({"ref": ref, "dependsOn": sorted(depends_on)})
    return {
        "$schema": "http://cyclonedx.org/schema/bom-1.6.schema.json",
        "bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
        "metadata": {"component": {"type": "application", "name": "FrontierBridge", "version": "0.5.2"}},
        "components": components, "dependencies": dependencies,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("inventory", "advisories"))
    parser.add_argument("lock", type=Path)
    args = parser.parse_args()
    pins = read_pins(args.lock)
    if args.command == "inventory":
        print(json.dumps(inventory(pins), indent=2))
        return 0
    try:
        rows = advisories(pins)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(json.dumps({"status": "blocked", "attempted_packages": len(pins), "error": str(error)}))
        return 2
    matches = any(row["advisory_ids"] for row in rows)
    print(json.dumps({"status": "advisories_found" if matches else "no_matches", "packages": rows}, indent=2))
    return int(matches)


if __name__ == "__main__":
    sys.exit(main())
