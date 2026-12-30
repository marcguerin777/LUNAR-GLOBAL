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
    assert get_domain_validator("12") is not None
    assert get_domain_validator("99") is None


# === ClinicalTrialsValidator (domaine 12) ===


def make_study(nct="NCT12345678", start="2020-01", completion="2021-12",
               phase="PHASE3", status="COMPLETED", enrollment=100):
    return {
        "protocolSection": {
            "identificationModule": {"nctId": nct},
            "statusModule": {
                "overallStatus": status,
                "startDateStruct": {"date": start},
                "completionDateStruct": {"date": completion},
            },
            "designModule": {
                "phases": [phase],
                "enrollmentInfo": {"count": enrollment},
            },
        }
    }


@pytest.fixture
def ct_validator():
    from lunar_global.validation.domain_criteria import ClinicalTrialsValidator
    return ClinicalTrialsValidator()


def test_ct_valid_catalog_passes(ct_validator):
    report = ct_validator.validate([make_study()])
    assert report["status"] == "passed"
    assert report["studies_count"] == 1


def test_ct_empty_fails(ct_validator):
    report = ct_validator.validate([])
    assert report["status"] == "failed"
    assert "non_empty" in report["failed_checks"]


def test_ct_partial_dates_supported(ct_validator):
    """Dates partielles ClinicalTrials (AAAA, AAAA-MM) doivent être acceptées."""
    report = ct_validator.validate([
        make_study(start="2020", completion="2021-12"),
        make_study(nct="NCT87654321", start="2020-01", completion="2021"),
    ])
    assert report["status"] == "passed"


def test_ct_date_incoherence_fails(ct_validator):
    report = ct_validator.validate([
        make_study(start="2022-01", completion="2021-12")
    ])
    assert report["status"] == "failed"
    assert "date_coherence" in report["failed_checks"]


def test_ct_invalid_nct_fails(ct_validator):
    report = ct_validator.validate([make_study(nct="BAD-ID")])
    assert report["status"] == "failed"
    assert "nct_format" in report["failed_checks"]


def test_ct_duplicate_nct_fails(ct_validator):
    report = ct_validator.validate([make_study(), make_study()])
    assert report["status"] == "failed"
    assert "nct_uniqueness" in report["failed_checks"]


def test_ct_bad_phase_fails(ct_validator):
    report = ct_validator.validate([make_study(phase="PHASE99")])
    assert report["status"] == "failed"
    assert "phases_reference" in report["failed_checks"]


def test_ct_bad_enrollment_fails(ct_validator):
    report = ct_validator.validate([make_study(enrollment=-5)])
    assert report["status"] == "failed"
    assert "enrollment_valid" in report["failed_checks"]


# === GenericRecordsValidator (enregistrements scalaires et dicts) ===


def test_generic_scalar_ids_valid():
    from lunar_global.validation.domain_criteria import GenericRecordsValidator
    v = GenericRecordsValidator(
        domain_id="13", records_key="value", id_field="id",
        id_pattern=r"^\d+$",
    )
    report = v.validate({"value": ["12345", "67890"]})
    assert report["status"] == "passed"


def test_generic_scalar_ids_invalid_format():
    from lunar_global.validation.domain_criteria import GenericRecordsValidator
    v = GenericRecordsValidator(
        domain_id="13", records_key="value", id_field="id",
        id_pattern=r"^\d+$",
    )
    report = v.validate({"value": ["12345", "ABC"]})
    assert report["status"] == "failed"
    assert "id_format" in report["failed_checks"]


def test_generic_scalar_duplicates_fail():
    from lunar_global.validation.domain_criteria import GenericRecordsValidator
    v = GenericRecordsValidator(
        domain_id="13", records_key="value", id_field="id",
    )
    report = v.validate({"value": ["12345", "12345"]})
    assert report["status"] == "failed"
    assert "id_uniqueness" in report["failed_checks"]


def test_generic_empty_fails():
    from lunar_global.validation.domain_criteria import GenericRecordsValidator
    v = GenericRecordsValidator(domain_id="99", records_key="value", id_field="id")
    report = v.validate({"value": []})
    assert report["status"] == "failed"
    assert "non_empty" in report["failed_checks"]
