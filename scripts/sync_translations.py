"""Resolve Home Assistant [%key:...] references from strings.json into translations/en.json."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
INTEGRATION_DIR = ROOT / "custom_components" / "electrolux_pro"
STRINGS_PATH = INTEGRATION_DIR / "strings.json"
EN_TRANSLATIONS_PATH = INTEGRATION_DIR / "translations" / "en.json"

COMMON_STRINGS: dict[str, Any] = {
    "config_flow": {
        "data": {
            "access_token": "Access token",
            "api_key": "API key",
        },
        "abort": {
            "already_configured": "Account is already configured",
            "reauth_successful": "Re-authentication was successful",
            "reconfigure_successful": "Re-configuration was successful",
            "unique_id_mismatch": "The account does not match the previously configured account",
        },
        "error": {
            "cannot_connect": "Failed to connect",
            "invalid_auth": "Invalid authentication",
            "unknown": "Unexpected error",
        },
    },
    "state": {
        "auto": "Auto",
        "disabled": "Disabled",
        "enabled": "Enabled",
        "high": "High",
        "idle": "Idle",
        "low": "Low",
        "manual": "Manual",
        "medium": "Medium",
        "off": "Off",
        "on": "On",
        "paused": "Paused",
    },
}

COMPONENT_TITLES: dict[str, str] = {
    "fan": "Fan",
    "light": "Light",
}

KEY_RE = re.compile(r"^\[%key:(.+)%\]$")


def _lookup(ref: str, data: dict[str, Any]) -> Any:
    parts = ref.split("::")
    if parts[0] == "component" and parts[1] == "electrolux_pro":
        cur: Any = data
        for part in parts[2:]:
            cur = cur[part]
        return cur
    if parts[0] == "common":
        cur = COMMON_STRINGS
        for part in parts[1:]:
            cur = cur[part]
        return cur
    if parts[0] == "component" and len(parts) == 3 and parts[2] == "title":
        return COMPONENT_TITLES[parts[1]]
    raise KeyError(f"Unsupported translation key reference: {ref}")


def _resolve(obj: Any, data: dict[str, Any]) -> Any:
    if isinstance(obj, dict):
        return {k: _resolve(v, data) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_resolve(v, data) for v in obj]
    if isinstance(obj, str):
        match = KEY_RE.match(obj)
        if match:
            return _resolve(_lookup(match.group(1), data), data)
    return obj


def main() -> None:
    """Generate translations/en.json from strings.json."""
    data = json.loads(STRINGS_PATH.read_text(encoding="utf-8"))
    resolved = _resolve(data, data)
    output = json.dumps(resolved, indent=2, ensure_ascii=False) + "\n"
    if "[%key:" in output:
        raise RuntimeError("Unresolved [%key:...] references remain in translations/en.json")
    EN_TRANSLATIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    EN_TRANSLATIONS_PATH.write_text(output, encoding="utf-8")
    print(f"Wrote {EN_TRANSLATIONS_PATH}")


if __name__ == "__main__":
    main()
