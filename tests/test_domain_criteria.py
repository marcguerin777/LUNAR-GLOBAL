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


# === Tests des validateurs stricts par source ===

from lunar_global.validation.domain_criteria import (
    NasaNtrsValidator, ZenodoValidator, RcsbPdbValidator, NciGdcValidator,
    _NcbiUidValidator, WhoDataValidator, WorldBankCountryValidator,
    WorldBankIndicatorValidator, EurostatValidator, get_domain_validator,
)


def test_nasa_ntrs_valid():
    records = [{
        "id": "21074846094639", "stiType": "ACCEPTED_MANUSCRIPT",
        "status": "CURATED", "distribution": "PUBLIC",
        "created": "2026-11-30T06:49:49.327263+00:00",
        "distributionDate": "2026-11-29T06:49:49.327164+00:00",
        "downloadsAvailable": False, "title": "Test",
    }]
    report = NasaNtrsValidator().validate({"results": records})
    assert report["status"] == "passed"


def test_nasa_ntrs_bad_id_fails():
    records = [{"id": "ABC", "stiType": "X", "downloadsAvailable": True}]
    report = NasaNtrsValidator().validate({"results": records})
    assert report["status"] == "failed"
    assert "id_format" in report["failed_checks"]


def test_nasa_ntrs_bad_status_fails():
    records = [{
        "id": "12345", "stiType": "X", "status": "INVALID_STATUS",
        "downloadsAvailable": True,
    }]
    report = NasaNtrsValidator().validate({"results": records})
    assert "status_reference" in report["failed_checks"]


def test_nasa_ntrs_empty_fails():
    report = NasaNtrsValidator().validate({"results": []})
    assert report["status"] == "failed"
    assert "non_empty" in report["failed_checks"]


def test_zenodo_valid():
    records = [{
        "id": 17636264, "recid": "17636264", "doi": "10.5281/zenodo.17636264",
        "state": "done", "status": "published",
        "created": "2025-11-18T02:06:45.856850+00:00",
        "modified": "2025-11-18T02:06:46.044931+00:00",
        "metadata": {"resource_type": {"type": "dataset"}},
    }]
    report = ZenodoValidator().validate({"results": records, "domain_id": "07"})
    assert report["status"] == "passed"


def test_zenodo_bad_doi_fails():
    records = [{
        "id": 123, "doi": "not-a-doi", "state": "done",
        "metadata": {"resource_type": {"type": "dataset"}},
    }]
    report = ZenodoValidator().validate({"results": records})
    assert "doi_format" in report["failed_checks"]


def test_zenodo_missing_metadata_fails():
    records = [{"id": 123, "state": "done"}]
    report = ZenodoValidator().validate({"results": records})
    assert "metadata_resource_type" in report["failed_checks"]


def test_rcsb_pdb_valid():
    records = [{"identifier": "4HHB", "score": 1.0}, {"identifier": "1QK1"}]
    report = RcsbPdbValidator().validate({"results": records})
    assert report["status"] == "passed"


def test_rcsb_pdb_bad_id_fails():
    records = [{"identifier": "TOOLONG"}, {"identifier": "AB"}]
    report = RcsbPdbValidator().validate({"results": records})
    assert "pdb_id_format" in report["failed_checks"]


def test_nci_gdc_valid():
    records = [{
        "id": "6e3b6b72-142d-4b8d-a462-28a205796e41",
        "case_id": "6e3b6b72-142d-4b8d-a462-28a205796e41",
        "disease_type": "Adenomas and Adenocarcinomas",
        "primary_site": "Bronchus and lung",
        "lost_to_followup": "No",
        "created_datetime": "2025-01-06T15:49:54.784153-06:00",
        "updated_datetime": "2025-01-06T15:49:54.784153-06:00",
    }]
    report = NciGdcValidator().validate({"results": records})
    assert report["status"] == "passed"


def test_nci_gdc_bad_uuid_fails():
    records = [{"id": "not-a-uuid", "disease_type": "X", "primary_site": "Y"}]
    report = NciGdcValidator().validate({"results": records})
    assert "uuid_format" in report["failed_checks"]


def test_nci_gdc_bad_lost_to_followup_fails():
    records = [{
        "id": "6e3b6b72-142d-4b8d-a462-28a205796e41",
        "disease_type": "X", "primary_site": "Y",
        "lost_to_followup": "Maybe",
    }]
    report = NciGdcValidator().validate({"results": records})
    assert "lost_to_followup_reference" in report["failed_checks"]


def test_ncbi_uid_valid():
    v = _NcbiUidValidator("13", "GenBank")
    report = v.validate({"results": ["3443402915", "200359495"]})
    assert report["status"] == "passed"


def test_ncbi_uid_bad_fails():
    v = _NcbiUidValidator("15", "GEO")
    report = v.validate({"results": ["ABC", "-5", "0"]})
    assert "uid_format" in report["failed_checks"]


def test_ncbi_uid_empty_fails():
    v = _NcbiUidValidator("13", "GenBank")
    report = v.validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def test_who_data_valid():
    records = [{
        "IndicatorCode": "ABORTION_ADMISSIONS",
        "IndicatorName": "Abortion admissions per 1000 women",
        "Language": "EN",
    }]
    report = WhoDataValidator().validate({"results": records})
    assert report["status"] == "passed"


def test_who_data_bad_language_fails():
    records = [{
        "IndicatorCode": "TEST_CODE", "IndicatorName": "Test",
        "Language": "XX",
    }]
    report = WhoDataValidator().validate({"results": records})
    assert "language_reference" in report["failed_checks"]


def test_world_bank_country_valid():
    records = [{
        "id": "ABW", "iso2Code": "AW", "name": "Aruba",
        "incomeLevel": {"id": "HIC"}, "region": {"id": "LCN"},
        "latitude": "12.5167", "longitude": "-70.0167",
    }]
    report = WorldBankCountryValidator().validate(
        {"results": records, "domain_id": "18"})
    assert report["status"] == "passed"


def test_world_bank_filters_aggregates():
    # AFE = agrégat régional (region.id=NA, pas de GPS) → exclu
    # ABW = vrai pays → validé
    records = [
        {"id": "AFE", "iso2Code": "ZH", "name": "Aggregat",
         "incomeLevel": {"id": "NA"}, "region": {"id": "NA"},
         "latitude": "", "longitude": ""},
        {"id": "ABW", "iso2Code": "AW", "name": "Aruba",
         "incomeLevel": {"id": "HIC"}, "region": {"id": "LCN"},
         "latitude": "12.5", "longitude": "-70.0"},
    ]
    report = WorldBankCountryValidator().validate({"results": records})
    assert report["status"] == "passed"
    assert report["records_count"] == 1  # seul ABW validé


def test_world_bank_only_aggregates_fails():
    records = [
        {"id": "AFE", "region": {"id": "NA"}, "latitude": ""},
        {"id": "AFR", "region": {"id": "NA"}, "latitude": ""},
    ]
    report = WorldBankCountryValidator().validate({"results": records})
    assert report["status"] == "failed"
    assert "non_empty" in report["failed_checks"]


def test_world_bank_bad_income_fails():
    records = [{
        "id": "ABW", "iso2Code": "AW", "name": "Aruba",
        "incomeLevel": {"id": "WRONG"}, "region": {"id": "LCN"},
        "latitude": "12.5", "longitude": "-70.0",
    }]
    report = WorldBankCountryValidator().validate({"results": records})
    assert "incomeLevel_reference" in report["failed_checks"]


def test_world_bank_bad_gps_fails():
    records = [{
        "id": "ABW", "iso2Code": "AW", "name": "Aruba",
        "incomeLevel": {"id": "HIC"}, "region": {"id": "LCN"},
        "latitude": "999", "longitude": "-70.0",
    }]
    report = WorldBankCountryValidator().validate({"results": records})
    assert "gps_coordinates_valid" in report["failed_checks"]


def test_world_bank_indicator_valid():
    records = [{"id": "SP.POP.TOTL", "name": "Population, total"}]
    report = WorldBankIndicatorValidator().validate({"results": records})
    assert report["status"] == "passed"


def test_world_bank_indicator_bad_id_fails():
    records = [{"id": "bad id with spaces!", "name": "Test"}]
    report = WorldBankIndicatorValidator().validate({"results": records})
    assert "indicator_id_format" in report["failed_checks"]


def test_eurostat_valid():
    records = [{"code": "env_wasmun", "id": "env_wasmun", "data": {}}]
    report = EurostatValidator().validate({"results": records})
    assert report["status"] == "passed"


def test_eurostat_bad_code_fails():
    records = [{"code": "Invalid Code!", "data": {}}]
    report = EurostatValidator().validate({"results": records})
    assert "dataset_code_format" in report["failed_checks"]


def test_eurostat_missing_structure_fails():
    records = [{"code": "env_wasmun"}]
    report = EurostatValidator().validate({"results": records})
    assert "jsonstat_structure" in report["failed_checks"]


def test_get_domain_validator_with_source():
    assert get_domain_validator("05", "nasa_ntrs").__class__.__name__ == "NasaNtrsValidator"
    assert get_domain_validator("07", "zenodo").__class__.__name__ == "ZenodoValidator"
    assert get_domain_validator("10", "rcsb_pdb").__class__.__name__ == "RcsbPdbValidator"
    assert get_domain_validator("11", "nci_gdc").__class__.__name__ == "NciGdcValidator"
    assert get_domain_validator("13", "genbank").__class__.__name__ == "_NcbiUidValidator"
    assert get_domain_validator("15", "ncbi_geo").__class__.__name__ == "_NcbiUidValidator"
    assert get_domain_validator("16", "who_data").__class__.__name__ == "WhoDataValidator"
    assert get_domain_validator("18", "world_bank").__class__.__name__ == "WorldBankCountryValidator"
    assert get_domain_validator("26", "world_bank").__class__.__name__ == "WorldBankCountryValidator"
    assert get_domain_validator("28", "world_bank_supply").__class__.__name__ == "WorldBankIndicatorValidator"
    assert get_domain_validator("23", "eurostat_wasmun").__class__.__name__ == "EurostatValidator"
    assert get_domain_validator("25", "cisa_kev").__class__.__name__ == "CisaKevValidator"
    assert get_domain_validator("12", "clinical_trials").__class__.__name__ == "ClinicalTrialsValidator"


# === Tests des validateurs USGS, Jolpica F1, Comtrade ===

from lunar_global.validation.domain_criteria import (
    UsgsWaterValidator, JolpicaF1Validator, UnComtradeValidator,
)


def _usgs_record():
    return {
        "name": "USGS:01646500:00060:00000",
        "sourceInfo": {"siteCode": [{"value": "01646500"}]},
        "variable": {"variableCode": [{"value": "00060"}]},
        "values": [{"value": [
            {"value": "58600", "dateTime": "2026-12-29T12:30:00.000-05:00"},
            {"value": "58700", "dateTime": "2026-12-29T12:45:00.000-05:00"},
        ]}],
    }


def test_usgs_valid():
    report = UsgsWaterValidator().validate({"results": [_usgs_record()]})
    assert report["status"] == "passed"


def test_usgs_bad_name_fails():
    rec = _usgs_record()
    rec["name"] = "BADNAME"
    report = UsgsWaterValidator().validate({"results": [rec]})
    assert "name_format" in report["failed_checks"]


def test_usgs_bad_site_fails():
    rec = _usgs_record()
    rec["sourceInfo"]["siteCode"] = [{"value": "123"}]
    report = UsgsWaterValidator().validate({"results": [rec]})
    assert "site_code_format" in report["failed_checks"]


def test_usgs_empty_values_fails():
    rec = _usgs_record()
    rec["values"] = [{"value": []}]
    report = UsgsWaterValidator().validate({"results": [rec]})
    assert "values_present" in report["failed_checks"]


def test_usgs_bad_measure_value_fails():
    rec = _usgs_record()
    rec["values"][0]["value"][0]["value"] = "not-a-number"
    report = UsgsWaterValidator().validate({"results": [rec]})
    assert "measure_values_valid" in report["failed_checks"]


def test_usgs_empty_fails():
    report = UsgsWaterValidator().validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def _f1_driver():
    return {
        "driverId": "albon", "code": "ALB", "permanentNumber": "23",
        "givenName": "Alexander", "familyName": "Albon",
        "nationality": "Thai", "dateOfBirth": "1996-03-23",
    }


def test_jolpica_valid():
    report = JolpicaF1Validator().validate({"results": [_f1_driver()]})
    assert report["status"] == "passed"


def test_jolpica_bad_driver_id_fails():
    d = _f1_driver()
    d["driverId"] = "Invalid ID!"
    report = JolpicaF1Validator().validate({"results": [d]})
    assert "driver_id_format" in report["failed_checks"]


def test_jolpica_bad_code_fails():
    d = _f1_driver()
    d["code"] = "TOOLONG"
    report = JolpicaF1Validator().validate({"results": [d]})
    assert "code_format" in report["failed_checks"]


def test_jolpica_missing_name_fails():
    d = _f1_driver()
    del d["nationality"]
    report = JolpicaF1Validator().validate({"results": [d]})
    assert "names_present" in report["failed_checks"]


def test_jolpica_bad_dob_fails():
    d = _f1_driver()
    d["dateOfBirth"] = "not-a-date"
    report = JolpicaF1Validator().validate({"results": [d]})
    assert "date_of_birth_iso" in report["failed_checks"]


def test_jolpica_empty_fails():
    report = JolpicaF1Validator().validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def _comtrade_record():
    return {
        "reporterCode": 36, "cmdCode": "TOTAL", "partnerCode": 0,
        "refPeriodId": 20220101, "refYear": 2022, "period": "2022",
        "typeCode": "C", "freqCode": "A", "primaryValue": "309300244763.119",
    }


def test_comtrade_valid():
    report = UnComtradeValidator().validate({"results": [_comtrade_record()]})
    assert report["status"] == "passed"


def test_comtrade_bad_reporter_fails():
    r = _comtrade_record()
    r["reporterCode"] = "ABC"
    report = UnComtradeValidator().validate({"results": [r]})
    assert "reporter_code_format" in report["failed_checks"]


def test_comtrade_bad_year_fails():
    r = _comtrade_record()
    r["refYear"] = 1800
    report = UnComtradeValidator().validate({"results": [r]})
    assert "ref_year_valid" in report["failed_checks"]


def test_comtrade_bad_period_fails():
    r = _comtrade_record()
    r["period"] = "20-22"
    report = UnComtradeValidator().validate({"results": [r]})
    assert "period_format" in report["failed_checks"]


def test_comtrade_bad_type_fails():
    r = _comtrade_record()
    r["typeCode"] = "X"
    report = UnComtradeValidator().validate({"results": [r]})
    assert "type_code_reference" in report["failed_checks"]


def test_comtrade_bad_freq_fails():
    r = _comtrade_record()
    r["freqCode"] = "Z"
    report = UnComtradeValidator().validate({"results": [r]})
    assert "freq_code_reference" in report["failed_checks"]


def test_comtrade_bad_value_fails():
    r = _comtrade_record()
    r["primaryValue"] = "not-a-number"
    report = UnComtradeValidator().validate({"results": [r]})
    assert "primary_value_numeric" in report["failed_checks"]


def test_comtrade_empty_fails():
    report = UnComtradeValidator().validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def test_get_domain_validator_new_sources():
    assert get_domain_validator("22", "usgs_water").__class__.__name__ == "UsgsWaterValidator"
    assert get_domain_validator("27", "jolpica_f1").__class__.__name__ == "JolpicaF1Validator"
    assert get_domain_validator("29", "un_comtrade").__class__.__name__ == "UnComtradeValidator"


# === Tests du validateur World Bank indicator data ===

from lunar_global.validation.domain_criteria import WorldBankIndicatorDataValidator


def _wb_data_record(iso3="ABW", date="2023", value=12.5, ind="EG.ELC.NUCL.ZS"):
    return {
        "indicator": {"id": ind, "value": "Test indicator"},
        "country": {"id": "AW", "value": "Aruba"},
        "countryiso3code": iso3,
        "date": date,
        "value": value,
        "unit": "", "obs_status": "", "decimal": 0,
    }


def test_wb_indicator_data_valid():
    records = [_wb_data_record("ABW", "2023", 12.5), _wb_data_record("AFG", "2022", 0.0)]
    report = WorldBankIndicatorDataValidator().validate(
        {"results": records, "domain_id": "09"})
    assert report["status"] == "passed"


def test_wb_indicator_data_filters_null_values():
    records = [
        _wb_data_record("ABW", "2023", 12.5),
        _wb_data_record("AFG", "2023", None),  # valeur null → exclus du comptage
    ]
    report = WorldBankIndicatorDataValidator().validate({"results": records})
    assert report["status"] == "passed"
    assert report["records_count"] == 1


def test_wb_indicator_data_only_null_fails():
    records = [_wb_data_record("ABW", "2023", None)]
    report = WorldBankIndicatorDataValidator().validate({"results": records})
    assert report["status"] == "failed"
    assert "non_empty" in report["failed_checks"]


def test_wb_indicator_data_bad_date_fails():
    records = [_wb_data_record("ABW", "23-2023", 12.5)]
    report = WorldBankIndicatorDataValidator().validate({"results": records})
    assert "date_format" in report["failed_checks"]


def test_wb_indicator_data_bad_value_fails():
    records = [_wb_data_record("ABW", "2023", "not-a-number")]
    report = WorldBankIndicatorDataValidator().validate({"results": records})
    assert "value_numeric" in report["failed_checks"]


def test_wb_indicator_data_bad_iso3_fails():
    records = [_wb_data_record("TOOLONG", "2023", 12.5)]
    report = WorldBankIndicatorDataValidator().validate({"results": records})
    assert "iso3_format" in report["failed_checks"]


def test_wb_indicator_data_empty_fails():
    report = WorldBankIndicatorDataValidator().validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def test_get_domain_validator_wb_indicator_sources():
    for sid in ("world_bank_nuclear", "world_bank_cereal_yield",
                "world_bank_electricity_access", "world_bank_forest_area",
                "world_bank_energy_use"):
        v = get_domain_validator("09", sid)
        assert v.__class__.__name__ == "WorldBankIndicatorDataValidator", sid


# === Tests du validateur OpenAlex ===

from lunar_global.validation.domain_criteria import OpenAlexValidator


def _openalex_work():
    return {
        "id": "https://openalex.org/W2036030858",
        "doi": "https://doi.org/10.1103/revmodphys.65.255",
        "title": "Nuclear fusion in dense plasmas",
        "publication_year": 1993,
        "cited_by_count": 325,
        "type": "article",
        "language": "en",
        "authorships": [
            {"author": {"id": "https://openalex.org/A5108748646",
                        "display_name": "Setsuo Ichimaru"}},
        ],
    }


def test_openalex_valid():
    report = OpenAlexValidator().validate(
        {"results": [_openalex_work()], "domain_id": "01"})
    assert report["status"] == "passed"


def test_openalex_bad_id_fails():
    w = _openalex_work()
    w["id"] = "not-an-openalex-id"
    report = OpenAlexValidator().validate({"results": [w]})
    assert "openalex_id_format" in report["failed_checks"]


def test_openalex_bad_doi_fails():
    w = _openalex_work()
    w["doi"] = "not-a-doi"
    report = OpenAlexValidator().validate({"results": [w]})
    assert "doi_format" in report["failed_checks"]


def test_openalex_null_doi_ok():
    w = _openalex_work()
    w["doi"] = None
    report = OpenAlexValidator().validate({"results": [w]})
    assert report["status"] == "passed"


def test_openalex_missing_title_fails():
    w = _openalex_work()
    del w["title"]
    report = OpenAlexValidator().validate({"results": [w]})
    assert "title_present" in report["failed_checks"]


def test_openalex_bad_year_fails():
    w = _openalex_work()
    w["publication_year"] = 999
    report = OpenAlexValidator().validate({"results": [w]})
    assert "publication_year_valid" in report["failed_checks"]


def test_openalex_negative_cites_fails():
    w = _openalex_work()
    w["cited_by_count"] = -5
    report = OpenAlexValidator().validate({"results": [w]})
    assert "cited_by_count_valid" in report["failed_checks"]


def test_openalex_bad_author_id_fails():
    w = _openalex_work()
    w["authorships"][0]["author"]["id"] = "bad-author-id"
    report = OpenAlexValidator().validate({"results": [w]})
    assert "author_id_format" in report["failed_checks"]


def test_openalex_empty_fails():
    report = OpenAlexValidator().validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def test_get_domain_validator_openalex():
    v = get_domain_validator("01", "openalex")
    assert v.__class__.__name__ == "OpenAlexValidator"


# === Tests du validateur PubChem (données de référence) ===

from lunar_global.validation.domain_criteria import PubChemValidator


def _pubchemCompound():
    return {
        "CID": 2519,
        "MolecularFormula": "C8H10N4O2",
        "MolecularWeight": "194.19",
        "CanonicalSMILES": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "IsomericSMILES": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "XLogP": -0.1,
        "IUPACName": "1,3,7-trimethylpurine-2,6-dione",
    }


def test_pubchem_valid():
    report = PubChemValidator().validate(
        {"results": [_pubchemCompound()], "domain_id": "10"})
    assert report["status"] == "passed"


def test_pubchem_bad_cid_fails():
    c = _pubchemCompound()
    c["CID"] = -5
    report = PubChemValidator().validate({"results": [c]})
    assert "cid_format" in report["failed_checks"]


def test_pubchem_duplicate_cid_fails():
    report = PubChemValidator().validate(
        {"results": [_pubchemCompound(), _pubchemCompound()]})
    assert "cid_uniqueness" in report["failed_checks"]


def test_pubchem_bad_formula_fails():
    c = _pubchemCompound()
    c["MolecularFormula"] = "not a formula!!"
    report = PubChemValidator().validate({"results": [c]})
    assert "molecular_formula_format" in report["failed_checks"]


def test_pubchem_bad_weight_fails():
    c = _pubchemCompound()
    c["MolecularWeight"] = "-10"
    report = PubChemValidator().validate({"results": [c]})
    assert "molecular_weight_positive" in report["failed_checks"]


def test_pubchem_bad_xlogp_fails():
    c = _pubchemCompound()
    c["XLogP"] = "not-a-number"
    report = PubChemValidator().validate({"results": [c]})
    assert "xlogp_numeric" in report["failed_checks"]


def test_pubchem_null_optional_fields_ok():
    c = _pubchemCompound()
    c["XLogP"] = None
    c["CanonicalSMILES"] = None
    report = PubChemValidator().validate({"results": [c]})
    assert report["status"] == "passed"


def test_pubchem_empty_fails():
    report = PubChemValidator().validate({"results": []})
    assert "non_empty" in report["failed_checks"]


def test_get_domain_validator_pubchem():
    v = get_domain_validator("02", "pubchem")
    assert v.__class__.__name__ == "PubChemValidator"
