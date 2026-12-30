"""Régressions : extraction réelle des valeurs sans unités ou niveaux de preuve inventés."""

import json

from lunar_global.parameters.extractor import ParameterExtractor


class _Config:
    parameters = []


def test_nested_json_values_are_extracted_with_real_statistics(tmp_path):
    path = tmp_path / "nested.json"
    path.write_text(json.dumps({
        "results": [
            {"measurement": {"plasma_temperature_K": 1_000_000, "density_m3": 2.1}},
            {"measurement": {"plasma_temperature_K": 1_500_000, "density_m3": 2.8}},
        ]
    }), encoding="utf-8")

    extractor = ParameterExtractor(_Config())
    params = extractor.extract_from_file(path, domain_id="01", source_id="unknown_source")
    by_name = {item["source_column"]: item for item in params}

    temp = by_name["results.measurement.plasma_temperature_K"]
    assert temp["observed_count"] == 2
    assert temp["observed_min"] == 1_000_000
    assert temp["observed_max"] == 1_500_000
    assert temp["sample_values"] == [1_000_000, 1_500_000]
    assert temp["original_unit"] == "K"
    assert temp["evidence_level"] == "unknown"


def test_numeric_field_does_not_imply_observational_evidence():
    extractor = ParameterExtractor(_Config())
    assert extractor._infer_evidence_level("unmapped_source", "numeric") == "unknown"


def test_unit_is_not_guessed_from_parameter_name():
    assert ParameterExtractor._extract_unit("plasma_temperature") is None
    assert ParameterExtractor._extract_unit("critical_temperature") is None
    assert ParameterExtractor._extract_unit("temperature_K") == "K"
    assert ParameterExtractor._extract_unit("temperature (°C)") == "°C"


def test_csv_extraction_covers_all_rows_and_preserves_source_id(tmp_path):
    path = tmp_path / "measurements.csv"
    path.write_text("temperature_K\n" + "\n".join(str(i) for i in range(175)), encoding="utf-8")

    extractor = ParameterExtractor(_Config())
    params = extractor.extract_from_file(path, domain_id="02", source_id="materials_project")

    assert len(params) == 1
    temperature = params[0]
    assert temperature["total_count"] == 175
    assert temperature["observed_min"] == 0
    assert temperature["observed_max"] == 174
    assert temperature["evidence_level"] == "computational"
    assert temperature["context_metadata"]["source_id"] == "materials_project"


def test_extraction_report_does_not_call_empty_file_success(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("{}", encoding="utf-8")
    report = ParameterExtractor(_Config()).extract_from_file_with_report(path, "01", "source")
    assert report["status"] == "no_parameters"
    assert report["parameter_count"] == 0
