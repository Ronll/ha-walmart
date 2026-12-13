"""Check that the versions spread over the repository agree with each other.

Run without arguments (pre-commit) to check the integration and Home Assistant
versions; run with ``--tag vX.Y.Z`` (release workflow) to also check the tag
and the changelog. Standard library only, so it runs on a bare CI runner.
"""

import argparse
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "custom_components" / "walmart" / "manifest.json"
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
HA_PIN = re.compile(r"\b(homeassistant|pytest-homeassistant)==([0-9][0-9.]*)")


def _ha_pins(text: str, source: str) -> dict[str, str]:
    """Return the ``homeassistant`` and ``pytest-homeassistant`` pins in text."""
    pins: dict[str, str] = {}
    for name, version in HA_PIN.findall(text):
        pins.setdefault(f"{name} ({source})", version)
    return pins


def _calver(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def check(tag: str | None) -> list[str]:
    """Return a list of problems; empty when everything agrees."""
    errors: list[str] = []
    manifest_version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project_version = pyproject["project"]["version"]

    if not SEMVER.match(manifest_version):
        errors.append(f"manifest.json version {manifest_version!r} is not SemVer")
    if project_version != manifest_version:
        errors.append(
            f"pyproject.toml version {project_version} != "
            f"manifest.json version {manifest_version}"
        )

    pins = _ha_pins("\n".join(pyproject["dependency-groups"]["dev"]), "pyproject")
    pins |= _ha_pins(
        (ROOT / ".pre-commit-config.yaml").read_text(encoding="utf-8"), "pre-commit"
    )
    if len(pins) != 4:  # noqa: PLR2004  # both packages in both files
        errors.append(f"expected 4 Home Assistant pins, found {sorted(pins)}")
    if len(set(pins.values())) > 1:
        errors.append(f"Home Assistant pins disagree: {pins}")
    hacs_minimum = json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))[
        "homeassistant"
    ]
    if pins and _calver(hacs_minimum) > min(_calver(v) for v in pins.values()):
        errors.append(
            f"hacs.json minimum {hacs_minimum} is newer than the tested "
            f"Home Assistant {sorted(set(pins.values()))}"
        )

    if tag is not None:
        if tag != f"v{manifest_version}":
            errors.append(f"tag {tag} != v{manifest_version} (manifest.json)")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        if not re.search(
            rf"^## \[{re.escape(manifest_version)}\] - \d{{4}}-\d{{2}}-\d{{2}}$",
            changelog,
            re.MULTILINE,
        ):
            errors.append(
                f"CHANGELOG.md has no '## [{manifest_version}] - YYYY-MM-DD' section"
            )
    return errors


def main() -> int:
    """Run the checks and print the problems."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="release tag to check, for example v0.1.0")
    errors = check(parser.parse_args().tag)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)  # noqa: T201
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
