"""Tests de régression : paquet autonome avec les fichiers réellement collectés."""

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from lunar_global.packaging.exporter import DataExporter
from lunar_global.packaging.lunar_package import LunarPackageBuilder


def test_domain_exporter_writes_inside_domain_directory(tmp_path):
    exporter = DataExporter(tmp_path / "DOMAIN_DATA")
    paths = exporter.export_domain_data("01", "fusion", {
        "datasets": [{"dataset_id": "plasma-1"}],
        "parameters": [{"name": "plasma_temperature"}],
    })

    expected = tmp_path / "DOMAIN_DATA" / "01_fusion"
    assert paths["metadata"] == expected / "domain_metadata.json"
    assert paths["datasets"] == expected / "datasets" / "datasets.json"
    assert paths["parameters"] == expected / "parameters" / "parameters.json"
    assert not (tmp_path / "DOMAIN_DATA" / "DOMAIN_DATA").exists()


def test_package_copies_raw_file_and_hashes_it(tmp_path):
    raw_root = tmp_path / "data" / "raw"
    source_file = raw_root / "01" / "zenodo" / "record-1" / "measurement.csv"
    source_file.parent.mkdir(parents=True)
    source_file.write_text("temperature_K\n300\n301\n", encoding="utf-8")

    domain = SimpleNamespace(id="01", slug="fusion")
    config = SimpleNamespace(
        settings=SimpleNamespace(raw_dir=str(raw_root)),
        domains=[domain],
        get_parameters_by_domain=lambda _domain_id: [],
    )
    dataset = {
        "dataset_id": "record-1", "source_id": "zenodo", "domain_id": "01",
        "status": "downloaded", "file_path": str(source_file),
        "file_size": source_file.stat().st_size, "sha256": hashlib.sha256(source_file.read_bytes()).hexdigest(),
    }
    file_record = {
        "dataset_id": "record-1", "source_id": "zenodo",
        "stored_path": str(source_file), "original_name": "measurement.csv",
        "file_size": source_file.stat().st_size,
        "sha256": hashlib.sha256(source_file.read_bytes()).hexdigest(),
    }
    db = SimpleNamespace(
        get_datasets_by_domain=lambda _domain_id: [dataset],
        get_files_by_domain=lambda _domain_id: [file_record],
    )

    builder = object.__new__(LunarPackageBuilder)
    builder.config = config
    builder.db = db
    builder.package_dir = tmp_path / "exports" / "LUNAR_GLOBAL_INPUT"
    builder.logger = SimpleNamespace(info=lambda *a, **k: None)
    builder.package_dir.mkdir(parents=True)
    builder._export_domain_data()

    packaged_file = builder.package_dir / "DOMAIN_DATA" / "01_fusion" / "raw" / "zenodo" / "record-1" / "measurement.csv"
    assert packaged_file.read_bytes() == source_file.read_bytes()

    manifest_path = builder.package_dir / "DOMAIN_DATA" / "01_fusion" / "raw_files_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["files_copied"] == 1
    assert manifest["files"][0]["sha256"] == hashlib.sha256(packaged_file.read_bytes()).hexdigest()

    datasets_path = builder.package_dir / "DOMAIN_DATA" / "01_fusion" / "datasets" / "datasets.json"
    packaged_dataset = json.loads(datasets_path.read_text(encoding="utf-8"))[0]
    assert packaged_dataset["file_included_in_package"] is True
    assert "package_file_paths" in packaged_dataset
    assert str(raw_root) not in datasets_path.read_text(encoding="utf-8")
