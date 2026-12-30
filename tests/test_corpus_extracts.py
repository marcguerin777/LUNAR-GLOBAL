from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).parent.parent
CORPUS = REPO / "corpus"

EXPECTED = {
    "01_fusion/raw/SPR45_2D_Wall.csv": {
        "domain_id": "01",
        "size_bytes": 11288,
        "sha256": "fcdd5375dbecfbedc8ab7fb3b18c5d624dee05344793509f1fc0647c76889c1a",
        "record_count": 514,
        "header_rows": 2,
    },
    "06_superconductors/raw/SuperCon_training_EXTRACT_FIRST_15_ROWS.csv": {
        "domain_id": "06",
        "size_bytes": 339,
        "sha256": "22cb5ece3addab9625b3c0027ad087cfabb0dd24d182005c28788b843001ee03",
        "record_count": 15,
        "header_rows": 1,
    },
    "24_resistant_materials/raw/ESOL_dataset_EXTRACT_FIRST_15_ROWS.csv": {
        "domain_id": "24",
        "size_bytes": 1428,
        "sha256": "4f8079cc381983bec56545b660086657a651f7c4151d8b6413590fed075a0e08",
        "record_count": 15,
        "header_rows": 1,
    },
    "27_formula1/raw/Jolpica_F1_2024_RESULTS_EXTRACT_FIRST_30_RECORDS.csv": {
        "domain_id": "27",
        "size_bytes": 3770,
        "sha256": "f5441d4319c8ae114213c3c8d045baafb068a2ad234e27c2fde251dce98f2637",
        "record_count": 30,
        "header_rows": 1,
    },
    "28_industrial_production/raw/AI4I_2020_EXTRACT_FIRST_50_RECORDS.csv": {
        "domain_id": "28",
        "size_bytes": 2577,
        "sha256": "074b70118b731eb49a5d6fada00560f307a089f8963c22560339202353588e63",
        "record_count": 50,
        "header_rows": 1,
    },
}


def test_corpus_extracts_match_independent_hashes_and_provenance():
    with (CORPUS / "SHA256_MANIFEST.csv").open(encoding="utf-8", newline="") as stream:
        manifest = {row["path"]: row for row in csv.DictReader(stream)}
    provenance = json.loads((CORPUS / "PROVENANCE.json").read_text(encoding="utf-8"))
    provenance_files = {row["path"]: row for row in provenance["files"]}

    assert set(manifest) == set(EXPECTED)
    assert set(provenance_files) == set(EXPECTED)
    assert provenance["corpus_status"] == "partial_extracts"
    assert provenance["transfer_audit"]["files_received"] == 6
    assert provenance["transfer_audit"]["unique_files_versioned"] == 5
    assert len(provenance["transfer_audit"]["duplicate_files_ignored"]) == 1

    for relative_path, expected in EXPECTED.items():
        path = CORPUS / relative_path
        assert path.is_file()
        assert path.stat().st_size == expected["size_bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected["sha256"]
        assert manifest[relative_path]["sha256"] == expected["sha256"]
        assert manifest[relative_path]["reference_manifest_match"] == "true"
        assert provenance_files[relative_path]["sha256"] == expected["sha256"]
        assert provenance_files[relative_path]["domain_id"] == expected["domain_id"]
        assert provenance_files[relative_path]["complete_dataset"] is False
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.reader(stream))
        assert len(rows) - expected["header_rows"] == expected["record_count"]
        assert provenance_files[relative_path]["record_count"] == expected["record_count"]


def test_corpus_keeps_evidence_and_duplicate_limits_explicit():
    provenance = json.loads((CORPUS / "PROVENANCE.json").read_text(encoding="utf-8"))
    files = {row["path"]: row for row in provenance["files"]}

    assert files["01_fusion/raw/SPR45_2D_Wall.csv"]["evidence_type"] == "simulated"
    assert files["06_superconductors/raw/SuperCon_training_EXTRACT_FIRST_15_ROWS.csv"]["evidence_type"] == "literature_reported"
    esol = files["24_resistant_materials/raw/ESOL_dataset_EXTRACT_FIRST_15_ROWS.csv"]
    assert esol["evidence_type"] == "mixed"
    assert {component["evidence_type"] for component in esol["evidence_components"]} == {
        "predicted",
        "experimental_measured",
    }
    assert files["28_industrial_production/raw/AI4I_2020_EXTRACT_FIRST_50_RECORDS.csv"]["evidence_type"] == "synthetic"
    assert len(list(CORPUS.rglob("AI4I_2020_EXTRACT_FIRST_50_RECORDS.csv"))) == 1
