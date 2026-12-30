from __future__ import annotations

import csv
import hashlib
import json
import zipfile
from pathlib import Path

import pytest

import LUNAR_REAL_DATA_RUNNER as runner
from lunar_global.configuration import Configuration
from lunar_global.database import Database
from lunar_global.handoff.file_drop import FileDropAdapter
from lunar_global.packaging.lunar_package import LunarPackageBuilder
from lunar_global.parsers.scientific import extract_scientific_metadata
from lunar_global.parameters.extractor import ParameterExtractor
from lunar_global.reporting.domain_status import generate_domain_statuses
from lunar_global.roadmap import (
    ALLOWED_EVIDENCE_TYPES,
    build_source_capability_matrix,
    normalize_evidence,
    validate_inputs,
)

REPO = Path(__file__).parent.parent


@pytest.fixture
def config(tmp_path):
    configuration = Configuration(config_dir=REPO / "config")
    configuration.settings.database_path = str(tmp_path / "lunar.db")
    configuration.settings.raw_dir = str(tmp_path / "raw")
    configuration.settings.metadata_dir = str(tmp_path / "metadata")
    configuration.settings.reports_dir = str(tmp_path / "reports")
    configuration.settings.exports_dir = str(tmp_path / "exports")
    configuration.settings.lunar_package_dir = str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT")
    configuration.settings.holdout_package_dir = str(tmp_path / "exports" / "HOLDOUT")
    configuration.settings.logs_dir = str(tmp_path / "logs")
    configuration.settings.logging_file = str(tmp_path / "logs" / "test.log")
    return configuration


def test_inputs_and_source_matrix_are_complete():
    validation = validate_inputs(REPO)
    assert validation["valid"] is True
    assert validation["domain_count"] == 30
    assert validation["source_count"] == 119
    rows = build_source_capability_matrix(REPO)
    assert len(rows) == 119
    assert {row["capability_status"] for row in rows} <= {
        "verified_api", "verified_download", "auth_required", "manual_download",
        "restricted", "temporarily_unavailable", "unsupported", "endpoint_unverified",
    }


def test_evidence_normalization_is_conservative():
    assert normalize_evidence("computational_simulation") == "simulated"
    assert normalize_evidence("experimental_structure") == "experimental_measured"
    assert normalize_evidence("invented_evidence") == "unknown"
    assert normalize_evidence("synthetic") in ALLOWED_EVIDENCE_TYPES


def test_zip_traversal_is_rejected(tmp_path):
    archive = tmp_path / "bad.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("../escape.txt", "bad")
    with pytest.raises(ValueError):
        runner.extract_zip_safely(archive, tmp_path / "out")
    assert not (tmp_path / "escape.txt").exists()


class FailedResponse:
    status_code = 500
    headers = {"content-type": "text/plain"}
    url = "https://example.com/data.csv"

    def raise_for_status(self):
        raise RuntimeError("simulated failure")


class FailedClient:
    def stream(self, *args, **kwargs):
        return self

    def __enter__(self):
        return FailedResponse()

    def __exit__(self, *args):
        return False


def test_failed_force_refresh_preserves_previous_file(tmp_path):
    target = {
        "domain_id": "20", "source_id": "open_power_system", "dataset": "test",
        "url": "https://example.com/data.csv", "access": "public_download",
        "evidence": "observational", "large": False,
    }
    destination = tmp_path / "raw" / "20" / "open_power_system" / "test" / "data.csv"
    destination.parent.mkdir(parents=True)
    destination.write_bytes(b"previous verified bytes")
    result = runner.acquire(FailedClient(), target, tmp_path / "raw", False, True)
    assert result["status"] == "failed"
    assert destination.read_bytes() == b"previous verified bytes"


def test_scientific_parsers_and_synthetic_label(tmp_path, config):
    pdb = tmp_path / "4hhb.pdb"
    pdb.write_text(
        "HEADER    TEST                            01-JAN-20   4HHB\n"
        "EXPDTA    X-RAY DIFFRACTION\n"
        "REMARK   2 RESOLUTION. 1.90 ANGSTROMS.\n"
        "SEQRES   1 A  2  GLY SER\n",
        encoding="utf-8",
    )
    metadata = extract_scientific_metadata(pdb)
    assert metadata["format"] == "pdb"
    assert metadata["resolution"] == "1.90"
    assert metadata["chains"] == ["A"]

    fasta = tmp_path / "sequence.fasta"
    fasta.write_text(">seq1 description\nACGT\nAC\n", encoding="utf-8")
    assert extract_scientific_metadata(fasta)["records"][0]["length"] == 6

    temporal = tmp_path / "observations.csv"
    temporal.write_text("timestamp,value\n2024-01-01T00:00:00Z,1\n2024-01-01T01:00:00Z,2\n", encoding="utf-8")
    assert extract_scientific_metadata(temporal)["temporal"]["median_interval_seconds"] == 3600

    synthetic = tmp_path / "ai4i_2020.csv"
    synthetic.write_text("temperature\n300\n301\n", encoding="utf-8")
    parameters = ParameterExtractor(config).extract_from_file(synthetic, "28", "uci_ml")
    assert parameters and all(item["evidence_level"] == "synthetic" for item in parameters)


def test_domain_statuses_cover_30_domains_without_inventing_validation(config):
    database = Database(config)
    report = generate_domain_statuses(config, database, REPO)
    assert report["domain_count"] == 30
    assert report["complete_domains"] == 0
    reports = list((Path(config.settings.reports_dir) / "domain_status").glob("*/domain_collection_status.json"))
    assert len(reports) == 30
    for path in reports:
        content = json.loads(path.read_text(encoding="utf-8"))
        assert content["status"] != "complete"
        assert all(item["status"] == "not_evaluable" for item in content["criteria_evaluation"])


def test_package_contains_roadmap_and_verified_raw_files(config):
    database = Database(config)
    raw_file = Path(config.settings.raw_dir) / "10" / "rcsb_pdb" / "dataset" / "4hhb.cif"
    raw_file.parent.mkdir(parents=True)
    raw_file.write_text("data_4HHB\n", encoding="utf-8")
    digest = hashlib.sha256(raw_file.read_bytes()).hexdigest()
    database.register_source({"source_id": "rcsb_pdb", "domain_id": "10", "name": "RCSB", "status": "available"})
    database.register_dataset({
        "source_id": "rcsb_pdb", "dataset_id": "dataset", "domain_id": "10",
        "name": "4HHB", "status": "downloaded", "file_path": str(raw_file), "sha256": digest,
    })
    database.register_file({
        "file_id": "raw", "source_id": "rcsb_pdb", "dataset_id": "dataset",
        "original_name": raw_file.name, "stored_path": str(raw_file),
        "file_size": raw_file.stat().st_size, "sha256": digest,
    })
    result = LunarPackageBuilder(config, database).build()
    assert result["status"] == "completed"
    package = Path(config.settings.lunar_package_dir)
    roadmap = json.loads((package / "ROADMAP" / "ROADMAP_MANIFEST.json").read_text(encoding="utf-8"))
    assert roadmap["domain_count"] == 30
    assert roadmap["source_count"] == 119
    assert (package / "DOMAIN_DATA" / "10_molecular_biology" / "raw" / "rcsb_pdb" / "dataset" / "4hhb.cif").is_file()
    assert (package / "handoff_manifest.json").is_file()


def test_file_drop_failure_removes_incomplete_copy(tmp_path):
    package = tmp_path / "package"
    package.mkdir()
    (package / "data.txt").write_text("content", encoding="utf-8")

    class FailingAdapter(FileDropAdapter):
        def _verify_copy(self, source, destination):
            return False

    adapter = FailingAdapter({"receive_directory": str(tmp_path / "receive")})
    result = adapter.transmit(package)
    assert result.success is False
    assert result.receipt["checksum_verified"] is False
    assert not (tmp_path / "receive" / "package").exists()
    assert not (tmp_path / "receive" / ".package.part").exists()


def test_package_quarantines_checksum_mismatch(config, tmp_path):
    config.settings.data_dir = str(tmp_path / "data")
    database = Database(config)
    raw_file = Path(config.settings.raw_dir) / "25" / "cisa_kev" / "dataset" / "feed.json"
    raw_file.parent.mkdir(parents=True)
    raw_file.write_text("changed", encoding="utf-8")
    database.register_source({"source_id": "cisa_kev", "domain_id": "25", "name": "CISA", "status": "available"})
    database.register_dataset({
        "source_id": "cisa_kev", "dataset_id": "dataset", "domain_id": "25",
        "name": "KEV", "status": "downloaded", "file_path": str(raw_file), "sha256": "0" * 64,
    })
    database.register_file({
        "file_id": "raw", "source_id": "cisa_kev", "dataset_id": "dataset",
        "original_name": raw_file.name, "stored_path": str(raw_file),
        "file_size": raw_file.stat().st_size, "sha256": "0" * 64,
    })
    result = LunarPackageBuilder(config, database).build()
    assert result["status"] == "completed"
    package = Path(config.settings.lunar_package_dir)
    manifest = json.loads((package / "DOMAIN_DATA" / "25_cybersecurity" / "raw_files_manifest.json").read_text(encoding="utf-8"))
    assert manifest["rejected_files"][0]["status"] == "quarantined_checksum_mismatch"
    assert not (package / "DOMAIN_DATA" / "25_cybersecurity" / "raw" / "cisa_kev" / "dataset" / "feed.json").exists()
    assert (tmp_path / "data" / "quarantine" / "25" / "cisa_kev" / "dataset" / "feed.json").is_file()
