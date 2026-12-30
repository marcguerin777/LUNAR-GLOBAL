"""Tests de compatibilité orchestrateur ↔ collecteurs spécialisés.

Vérifie que l'orchestrator peut appeler les méthodes search() et download()
de tous les collecteurs spécialisés avec les arguments qu'il utilise,
et que les résultats sont normalisés au format attendu.
"""

from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from lunar_global.configuration import Configuration, Source
from lunar_global.database import Database
from lunar_global.provenance import ProvenanceManager
from lunar_global.collectors.base import CollectionResult
from lunar_global.collectors.clinical_trials import ClinicalTrialsCollector
from lunar_global.collectors.ncbi import NCBICollector, NCBI_DB_MAP
from lunar_global.collectors.zenodo import ZenodoCollector


@pytest.fixture
def project_root():
    return Path(__file__).parent.parent


@pytest.fixture
def config(project_root, tmp_path):
    cfg = Configuration(config_dir=project_root / "config")
    cfg.settings.database_path = str(tmp_path / "test.db")
    cfg.settings.raw_dir = str(tmp_path / "raw")
    cfg.settings.metadata_dir = str(tmp_path / "metadata")
    cfg.settings.state_dir = str(tmp_path / "state")
    cfg.settings.logs_dir = str(tmp_path / "logs")
    cfg.settings.logging_file = str(tmp_path / "logs" / "test.log")
    cfg.settings.reports_dir = str(tmp_path / "reports")
    cfg.settings.exports_dir = str(tmp_path / "exports")
    cfg.settings.lunar_package_dir = str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT")
    cfg.settings.holdout_package_dir = str(tmp_path / "exports" / "VALIDATION_HOLDOUT")
    return cfg


@pytest.fixture
def db(config):
    return Database(config)


@pytest.fixture
def provenance(config):
    return ProvenanceManager(config)


def make_response(status_code: int, url: str, json_data: dict) -> httpx.Response:
    """Crée une réponse httpx avec une request attachée."""
    request = httpx.Request("GET", url)
    return httpx.Response(status_code, json=json_data, request=request)


def make_source(**kwargs):
    defaults = {
        "source_id": "test_source",
        "domain_id": "01",
        "name": "Test Source",
        "official_url": "https://example.com",
        "api_url": "https://api.example.com/search",
        "access_type": "rest_api",
        "license": "CC0-1.0",
        "terms_url": "https://example.com/terms",
        "connector": "generic_rest",
        "status": "available",
        "retrieval_method": "api",
        "data_role": "discovery",
    }
    defaults.update(kwargs)
    return Source(**defaults)


class TestZenodoCompat:
    """ZenodoCollector doit être compatible avec l'orchestrator."""

    def test_search_accepts_max_pages(self, config, db, provenance):
        source = make_source(source_id="zenodo", connector="zenodo")
        collector = ZenodoCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://zenodo.org/api/records", {
                "hits": {"hits": [], "total": 0}
            })
            result = collector.search({"q": "test"}, max_pages=5)
            assert isinstance(result, CollectionResult)
            assert result.success
            assert "dataset_ids" in result.data

    def test_search_returns_dataset_ids(self, config, db, provenance):
        source = make_source(source_id="zenodo", connector="zenodo")
        collector = ZenodoCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://zenodo.org/api/records", {
                "hits": {
                    "hits": [
                        {"id": 123, "metadata": {"title": "Test"}},
                        {"id": 456, "metadata": {"title": "Test2"}},
                    ],
                    "total": 2
                }
            })
            result = collector.search({"q": "test"}, max_pages=1)
            assert result.data["dataset_ids"] == ["123", "456"]
            assert result.data["total"] == 2

    def test_download_accepts_metadata_param(self, config, db, provenance, tmp_path):
        source = make_source(source_id="zenodo", connector="zenodo")
        collector = ZenodoCollector(config, db, provenance, source)
        metadata = {
            "id": 123,
            "title": "Test",
            "files": [
                {"key": "data.csv", "size": 100, "links": {"self": "https://zenodo.org/api/records/123/files/data.csv/content"}}
            ],
        }
        with patch.object(collector, "_download_file") as mock_dl:
            target = tmp_path / "data.csv"
            target.write_text("test")
            mock_dl.return_value = {"file_path": str(target), "file_size": 4, "sha256": "abc"}

            result = collector.download("123", str(tmp_path), metadata=metadata)
            assert result.success
            assert "file_path" in result.data
            assert "files" in result.data

    def test_download_without_metadata_calls_fetch(self, config, db, provenance, tmp_path):
        """Sans metadata, download() doit appeler fetch_metadata()."""
        source = make_source(source_id="zenodo", connector="zenodo")
        collector = ZenodoCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req, \
             patch.object(collector, "_download_file") as mock_dl:
            mock_req.return_value = make_response(200, "https://zenodo.org/api/records/123", {
                "id": 123,
                "metadata": {"title": "Test"},
                "files": [
                    {"key": "data.csv", "size": 100, "links": {"self": "https://zenodo.org/api/records/123/files/data.csv/content"}}
                ],
            })
            target = tmp_path / "data.csv"
            target.write_text("test")
            mock_dl.return_value = {"file_path": str(target), "file_size": 4, "sha256": "abc"}

            result = collector.download("123", str(tmp_path))
            assert result.success
            assert mock_req.called  # fetch_metadata a été appelé


class TestNCBICompat:
    """NCBICollector doit être compatible avec l'orchestrator."""

    def test_search_accepts_max_pages(self, config, db, provenance):
        source = make_source(source_id="pubmed", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", {
                "esearchresult": {"count": "0", "idlist": []}
            })
            result = collector.search({"term": "test", "db": "pubmed"}, max_pages=5)
            assert isinstance(result, CollectionResult)
            assert result.success
            assert "dataset_ids" in result.data

    def test_search_returns_dataset_ids(self, config, db, provenance):
        source = make_source(source_id="pubmed", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", {
                "esearchresult": {"count": "2", "idlist": ["111", "222"]}
            })
            result = collector.search({"term": "test", "db": "pubmed"}, max_pages=1)
            assert result.data["dataset_ids"] == ["111", "222"]
            assert result.data["total"] == 2

    def test_download_accepts_metadata_param(self, config, db, provenance, tmp_path):
        source = make_source(source_id="pubmed", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        metadata = {"uid": "111", "title": "Test", "records": [{"uid": "111"}]}
        with patch.object(collector, "_make_request") as mock_req, \
             patch.object(collector, "_download_file_from_response") as mock_dl:
            mock_req.return_value = make_response(200, "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi", {
                "records": [{"uid": "111", "title": "Test"}]
            })
            target = tmp_path / "111.json"
            target.write_text("{\"records\": []}")
            mock_dl.return_value = {"file_path": str(target), "file_size": 20, "sha256": "abc123"}

            result = collector.download("111", str(tmp_path), metadata=metadata)
            assert result.success
            assert "file_path" in result.data

    def test_db_mapping(self):
        """Vérifie que le mapping des bases NCBI est correct (revue point C)."""
        assert NCBI_DB_MAP["ncbi_geo"] == "gds"
        assert NCBI_DB_MAP["genbank"] == "nuccore"
        assert NCBI_DB_MAP["ncbi_sra"] == "sra"
        assert NCBI_DB_MAP["pubmed"] == "pubmed"


class TestClinicalTrialsCompat:
    """ClinicalTrialsCollector doit être compatible avec l'orchestrator."""

    def test_search_accepts_max_pages(self, config, db, provenance):
        source = make_source(source_id="clinicaltrials", connector="clinical_trials")
        collector = ClinicalTrialsCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://clinicaltrials.gov/api/v2/studies", {
                "studies": [],
                "totalCount": 0
            })
            result = collector.search({"query": "cancer"}, max_pages=5)
            assert isinstance(result, CollectionResult)
            assert result.success
            assert "dataset_ids" in result.data

    def test_search_returns_dataset_ids(self, config, db, provenance):
        source = make_source(source_id="clinicaltrials", connector="clinical_trials")
        collector = ClinicalTrialsCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://clinicaltrials.gov/api/v2/studies", {
                "studies": [
                    {"protocolSection": {"identificationModule": {"nctId": "NCT001"}}},
                    {"protocolSection": {"identificationModule": {"nctId": "NCT002"}}},
                ],
                "totalCount": 2
            })
            result = collector.search({"query": "cancer"}, max_pages=1)
            assert result.data["dataset_ids"] == ["NCT001", "NCT002"]
            assert result.data["total"] == 2

    def test_download_accepts_metadata_param(self, config, db, provenance, tmp_path):
        source = make_source(source_id="clinicaltrials", connector="clinical_trials")
        collector = ClinicalTrialsCollector(config, db, provenance, source)
        metadata = {"protocolSection": {"identificationModule": {"nctId": "NCT001"}}}
        result = collector.download("NCT001", str(tmp_path), metadata=metadata)
        assert result.success
        assert "file_path" in result.data

    def test_pagination_uses_next_page_token(self, config, db, provenance):
        """Vérifie que la pagination utilise nextPageToken/pageToken (revue point D)."""
        source = make_source(source_id="clinicaltrials", connector="clinical_trials")
        collector = ClinicalTrialsCollector(config, db, provenance, source)
        call_params = []

        def mock_req(method, url, **kwargs):
            call_params.append(kwargs.get("params", {}))
            if len(call_params) == 1:
                return make_response(200, url, {
                    "studies": [{"protocolSection": {"identificationModule": {"nctId": "NCT001"}}}],
                    "nextPageToken": "token123"
                })
            else:
                return make_response(200, url, {
                    "studies": [{"protocolSection": {"identificationModule": {"nctId": "NCT002"}}}],
                })

        with patch.object(collector, "_make_request", side_effect=mock_req):
            result = collector.search({"query": "cancer"}, max_pages=2)
            assert result.success
            assert len(call_params) == 2
            assert call_params[1].get("pageToken") == "token123"
            assert result.data["dataset_ids"] == ["NCT001", "NCT002"]


class TestOrchestratorCollectorIntegration:
    """Tests d'intégration : l'orchestrator utilise les collecteurs correctement."""

    def test_orchestrator_can_call_zenodo_search(self, config, db, provenance):
        source = make_source(source_id="zenodo", connector="zenodo")
        collector = ZenodoCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://zenodo.org/api/records", {
                "hits": {"hits": [{"id": 1}], "total": 1}
            })
            result = collector.search({"q": "test"}, max_pages=10)
            assert isinstance(result, CollectionResult)
            assert "dataset_ids" in result.data

    def test_orchestrator_can_call_zenodo_download(self, config, db, provenance, tmp_path):
        source = make_source(source_id="zenodo", connector="zenodo")
        collector = ZenodoCollector(config, db, provenance, source)
        metadata = {
            "id": 1,
            "files": [{"key": "f.csv", "size": 10, "links": {"self": "http://x"}}],
        }
        with patch.object(collector, "_download_file") as mock_dl:
            target = tmp_path / "f.csv"
            target.write_text("data")
            mock_dl.return_value = {"file_path": str(target), "file_size": 4, "sha256": "abc"}

            result = collector.download("1", str(tmp_path), metadata=metadata)
            assert isinstance(result, CollectionResult)
            assert "file_path" in result.data
