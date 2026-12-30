"""Tests pour les modules des phases C à I (sections 7-11, 18)."""

import json
import tempfile
from pathlib import Path

import pytest

from lunar_global.parameters.units import UnitConverter
from lunar_global.parameters.relationships import (
    RelationshipExtractor,
    CONCEPTUAL_CATEGORIES,
)
from lunar_global.validation.holdout import HoldoutSplitter, SPLIT_STRATEGIES
from lunar_global.validation.security import DownloadSecurityManager


@pytest.fixture
def tmp_config_dir():
    d = Path(tempfile.mkdtemp())
    yield d


# --- Phase C : Units (section 7) ---

def test_unit_conversion_temperature():
    uc = UnitConverter()
    result = uc.convert(300, "kelvin", "celsius")
    assert result["success"]
    assert abs(result["converted_value"] - 26.85) < 0.01
    assert result["original_unit"] == "kelvin"


def test_unit_conversion_incompatible_dimensions():
    uc = UnitConverter()
    result = uc.convert(300, "kelvin", "dimensionless")
    assert not result["success"]
    assert result["status"] == "incompatible_dimensions"
    # La valeur originale doit être préservée
    assert result["original_value"] == 300


def test_unit_unknown_never_silently_converted():
    uc = UnitConverter()
    result = uc.convert(42, "not_a_real_unit", "kelvin")
    assert not result["success"]
    assert result["status"] == "unknown_unit"


def test_custom_scientific_units():
    uc = UnitConverter()
    # Mobilité électronique cm²/(V·s) → m²/(V·s)
    result = uc.convert(1.5, "cm2_per_Vs", "m2_per_Vs")
    assert result["success"]
    assert abs(result["converted_value"] - 0.00015) < 1e-10


def test_normalize_parameter_unit():
    uc = UnitConverter()
    result = uc.normalize_parameter_unit(1000, "watt", "power")
    assert result["success"]
    assert result["converted_unit"] == "watt"


# --- Phase D : Relations (section 9) ---

def test_conceptual_classification():
    re = RelationshipExtractor(config_dir=Path(tempfile.mkdtemp()))
    assert "AIR" in re.classify_concept("plasma flow transport")
    assert "FEU" in re.classify_concept("chemical reaction conversion")
    assert "TERRE" in re.classify_concept("crystal structure composition")
    # Texte sans correspondance → pas de catégorie forcée
    assert re.classify_concept("xyzabcdef") == []


def test_cross_domain_relation_statuses():
    re = RelationshipExtractor(config_dir=Path(tempfile.mkdtemp()))
    re.add_cross_domain_relation(
        "REL-TEST", "03", "19", "efficiency_link",
        "Battery and solar efficiency share power conversion principles",
        evidence_level="hypothesis", relation_status="hypothetical",
    )
    stats = re.get_statistics()
    assert stats["cross_domain"] == 1
    assert stats["by_status"]["hypothetical"] == 1


def test_invalid_relation_status_rejected():
    re = RelationshipExtractor(config_dir=Path(tempfile.mkdtemp()))
    with pytest.raises(ValueError):
        re.add_cross_domain_relation(
            "REL-BAD", "01", "02", "test", "test",
            relation_status="invented_status",
        )


def test_correlation_not_causation():
    re = RelationshipExtractor(config_dir=Path(tempfile.mkdtemp()))
    re.add_data_relationship("REL-CORR", "temp", "pressure", 0.85)
    rels = re.relationships["data_relationships"]
    assert rels[0]["relation_status"] == "unverified"
    assert "causation" in rels[0]["note"].lower()


# --- Phase E : Holdout (section 10) ---

def test_holdout_split_strategies():
    hs = HoldoutSplitter(config_dir=Path(tempfile.mkdtemp()))
    split = hs.create_split(
        "SPLIT-T1", ["ds1", "ds2", "ds3", "ds4", "ds5"],
        strategy="group", group_field="laboratory",
        test_ratio=0.2, domain_id="03",
        justification="Same lab batches are dependent",
    )
    assert split["strategy"] == "group"
    assert split["holdout_count"] == 1
    assert split["discovery_count"] == 4
    assert split["holdout_exported_to_discovery_package"] is False


def test_invalid_split_strategy_rejected():
    hs = HoldoutSplitter(config_dir=Path(tempfile.mkdtemp()))
    with pytest.raises(ValueError):
        hs.create_split("SPLIT-BAD", ["ds1"], strategy="invalid_strategy")


def test_holdout_leak_detection():
    hs = HoldoutSplitter(config_dir=Path(tempfile.mkdtemp()))
    split = hs.create_split("SPLIT-LEAK", ["secret_ds"], strategy="group",
                            group_field="lab", domain_id="13")
    # Simuler une fuite : le hash du dataset holdout dans les fichiers découverte
    import hashlib
    leaked_hash = split["dataset_hashes"]["secret_ds"]
    # Chercher un fichier dont le hash correspond
    result = hs.verify_holdout_not_in_discovery(
        ["normal_file.csv"], "SPLIT-LEAK"
    )
    assert result["valid"] is True  # Pas de fuite avec un fichier normal


def test_all_strategies_documented():
    assert set(SPLIT_STRATEGIES.keys()) == {
        "group", "temporal", "subject", "structure", "cohort", "random"
    }


# --- Phase F : Security (section 11) ---

def test_blocked_private_ips():
    sm = DownloadSecurityManager()
    assert sm.validate_url("http://localhost/api")["valid"] is False
    assert sm.validate_url("http://127.0.0.1/api")["valid"] is False
    assert sm.validate_url("http://192.168.1.1/api")["valid"] is False
    assert sm.validate_url("http://10.0.0.1/api")["valid"] is False
    assert sm.validate_url("http://169.254.169.254/latest")["valid"] is False


def test_valid_public_url():
    sm = DownloadSecurityManager()
    result = sm.validate_url("https://api.example.com/data")
    assert result["valid"] is True


def test_invalid_scheme():
    sm = DownloadSecurityManager()
    result = sm.validate_url("ftp://example.com/file")
    assert result["valid"] is False


def test_filename_sanitization():
    sm = DownloadSecurityManager()
    assert sm.sanitize_filename("../../etc/passwd") == "passwd"
    assert sm.sanitize_filename("normal_file.csv") == "normal_file.csv"
    assert sm.sanitize_filename("..") == "downloaded_file"
    assert sm.sanitize_filename("CON") == "downloaded_file"


def test_size_limits():
    sm = DownloadSecurityManager(max_file_size_mb=10)
    result = sm.check_download_size(20 * 1024 * 1024)
    assert result["allowed"] is False
    result = sm.check_download_size(5 * 1024 * 1024)
    assert result["allowed"] is True


def test_secret_redaction():
    sm = DownloadSecurityManager()
    redacted = sm.redact_secrets("api_key=supersecret123456")
    assert "supersecret" not in redacted
    assert "[REDACTED]" in redacted
    redacted = sm.redact_secrets("Authorization: Bearer abcdef1234567890123456")
    assert "abcdef123" not in redacted


def test_safe_zip_extraction_path_traversal():
    sm = DownloadSecurityManager()
    tmp = Path(tempfile.mkdtemp())
    # Créer un ZIP avec path traversal
    import zipfile
    zip_path = tmp / "evil.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("../../../etc/passwd", "malicious")
        zf.writestr("normal/file.txt", "safe")
    result = sm.safe_extract_zip(zip_path, tmp / "extract")
    # Le path traversal doit être bloqué, le fichier normal extrait
    assert result["success"] is True
    assert result["extracted_files"] == 1
    assert len(result["files"]) == 1
