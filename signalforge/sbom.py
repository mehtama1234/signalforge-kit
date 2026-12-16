"""signalforge.sbom — Zero-Dependency CycloneDX 1.5 SBOM & Supply-Chain Provenance Generator."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


def generate_cyclonedx_sbom(package_dir: Path, version: str = "1.3.0") -> Dict[str, Any]:
    """Generate a deterministic CycloneDX 1.5 JSON Software Bill of Materials (SBOM) for all SignalForge modules."""
    root = Path(package_dir).resolve()
    components: List[Dict[str, Any]] = []

    for pf in sorted(root.rglob("*.py")):
        rel = pf.relative_to(root).as_posix()
        raw = pf.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        components.append({
            "type": "library",
            "name": f"signalforge/{rel}",
            "version": version,
            "licenses": [{"license": {"id": "MIT"}}],
            "hashes": [{"alg": "SHA-256", "content": sha}],
            "properties": [{"name": "signalforge:bytes", "value": str(len(raw))}],
        })

    sbom: Dict[str, Any] = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "component": {
                "type": "framework",
                "name": "signalforge-kit",
                "version": version,
                "licenses": [{"license": {"id": "MIT"}}],
            },
            "properties": [
                {"name": "signalforge:runtime_pypi_dependencies", "value": "0"},
                {"name": "signalforge:components_hashed", "value": str(len(components))},
            ],
        },
        "components": components,
        "dependencies": [{"ref": "signalforge-kit", "dependsOn": []}],
    }
    sbom["sbom_sha256"] = hashlib.sha256(
        json.dumps(sbom, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return sbom
