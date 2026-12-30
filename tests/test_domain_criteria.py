"""Tests du validateur de données CISA KEV (domaine 25).

Couvre les critères réels et le cas anti-faux-positif (liste vide).
"""

import pytest

from lunar_global.validation.domain_criteria import CisaKevValidator


def make_catalog(n: int = 3, **overrides) -> dict:
    vulnerabilities = [
        {
            "cveID": f"CVE-2024-{1000 + i}",
            "vendorProject": "Vendor",
            "product": "Product",
            "vulnerabilityName": "Test vuln",
            "dateAdded": "2024-01-01",
            "dueDate": "2024-02-01",
            "knownRansomwareCampaignUse": "Known",
            "cwes": ["CWE-79"],
        }
        for i in range(n)
    ]
    catalog = {
        "title": "CISA KEV",
        "catalogVersion": "2024.01.15",
        "count": n,
        "vulnerabilities": vulnerabilities,
    }
    catalog.update(overrides)
    return catalog


@pytest.fixture
def validator():
    return CisaKevValidator()


def test_valid_catalog_passes(validator):
    report = validator.validate(make_catalog())
    assert report["status"] == "passed"
    assert report["failed_checks"] == []
    assert report["vulnerabilities_count"] == 3


def test_empty_list_fails_no_false_positive(validator):
    """Liste vide = ÉCHEC, jamais de validation triviale (anti-faux-positif)."""
    report = validator.validate(make_catalog(vulnerabilities=[]))
    assert report["status"] == "failed"
    assert "non_empty" in report["failed_checks"]


def test_old_key_supported(validator):
    """L'ancienne clé knownExploitedVulnerabilities reste supportée."""
    catalog = make_catalog()
    catalog["knownExploitedVulnerabilities"] = catalog.pop("vulnerabilities")
    report = validator.validate(catalog)
    assert report["status"] == "passed"
    assert report["vulnerabilities_count"] == 3


def test_invalid_cve_format_fails(validator):
    catalog = make_catalog()
    catalog["vulnerabilities"][0]["cveID"] = "NOT-A-CVE"
    report = validator.validate(catalog)
    assert report["status"] == "failed"
    assert "cve_format_mitre" in report["failed_checks"]


def test_duplicate_cve_fails(validator):
    catalog = make_catalog()
    catalog["vulnerabilities"][1]["cveID"] = catalog["vulnerabilities"][0]["cveID"]
    report = validator.validate(catalog)
    assert report["status"] == "failed"
    assert "cve_uniqueness" in report["failed_checks"]


def test_date_incoherence_fails(validator):
    """dueDate < dateAdded doit échouer."""
    catalog = make_catalog()
    catalog["vulnerabilities"][0]["dueDate"] = "2023-01-01"  # avant dateAdded
    report = validator.validate(catalog)
    assert report["status"] == "failed"
    assert "date_coherence" in report["failed_checks"]


def test_ransomware_reference_values(validator):
    catalog = make_catalog()
    catalog["vulnerabilities"][0]["knownRansomwareCampaignUse"] = "Maybe"
    report = validator.validate(catalog)
    assert report["status"] == "failed"
    assert "ransomware_reference_values" in report["failed_checks"]


def test_count_consistency(validator):
    catalog = make_catalog(count=999)  # count déclaré faux
    report = validator.validate(catalog)
    assert report["status"] == "failed"
    assert "count_consistency" in report["failed_checks"]


def test_missing_required_field_fails(validator):
    catalog = make_catalog()
    del catalog["vulnerabilities"][0]["vendorProject"]
    report = validator.validate(catalog)
    assert report["status"] == "failed"
    assert "required_fields_present" in report["failed_checks"]


def test_get_domain_validator():
    from lunar_global.validation.domain_criteria import get_domain_validator
    assert get_domain_validator("25") is not None
    assert get_domain_validator("99") is None
