"""Tests de compatibilité et de bout en bout pour RCSB, Materials Project,
FRED et Eurostat — plus scénarios orchestrateur complets (point 9 de la revue).
"""

from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from lunar_global.configuration import Configuration, Source
from lunar_global.database import Database
from lunar_global.provenance import ProvenanceManager
from lunar_global.collectors.base import CollectionResult
from lunar_global.collectors.rcsb import RCSBCollector
from lunar_global.collectors.materials_project import MaterialsProjectCollector
from lunar_global.collectors.fred import FREDCollector
from lunar_global.collectors.eurostat import EurostatCollector
from lunar_global.orchestrator import Orchestrator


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


@pytest.fixture
def isolated_orch(project_root, tmp_path):
    """Orchestrator avec une config ISOLÉE (chemins tmp absolus).

    Évite de polluer state/lunar_engine.db du repo : Orchestrator
    recharge la config depuis les fichiers YAML, donc on copie
    config/ dans tmp et on réécrit settings.yaml avec des chemins tmp.
    """
    import shutil
    import yaml

    tmp_config = tmp_path / "config"
    shutil.copytree(project_root / "config", tmp_config)

    settings_path = tmp_config / "settings.yaml"
    with open(settings_path) as f:
        settings = yaml.safe_load(f)

    settings.setdefault("paths", {}).update({
        "raw_dir": str(tmp_path / "raw"),
        "metadata_dir": str(tmp_path / "metadata"),
        "state_dir": str(tmp_path / "state"),
        "logs_dir": str(tmp_path / "logs"),
        "reports_dir": str(tmp_path / "reports"),
        "exports_dir": str(tmp_path / "exports"),
        "lunar_package_dir": str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT"),
        "holdout_package_dir": str(tmp_path / "exports" / "VALIDATION_HOLDOUT"),
    })
    settings.setdefault("database", {})["path"] = str(tmp_path / "test.db")
    settings.setdefault("logging", {})["file"] = str(tmp_path / "logs" / "test.log")

    with open(settings_path, "w") as f:
        yaml.safe_dump(settings, f)

    return Orchestrator(config_dir=tmp_config)


def make_response(status_code: int, url: str, json_data: dict) -> httpx.Response:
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


class TestRCSBCompat:
    def test_search_normalizes_dataset_ids(self, config, db, provenance):
        source = make_source(source_id="rcsb", connector="rcsb")
        collector = RCSBCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://data.rcsb.org/search", {
                "result_set": [{"identifier": "1ABC"}, {"identifier": "2XYZ"}],
                "total_count": 2,
            })
            result = collector.search({"term": "kinase"}, max_pages=1)
            assert result.success
            assert result.data["dataset_ids"] == ["1ABC", "2XYZ"]
            assert result.data["total"] == 2

    def test_search_real_pagination(self, config, db, provenance):
        """La pagination RCSB (start/rows) doit réellement paginer."""
        source = make_source(source_id="rcsb", connector="rcsb")
        collector = RCSBCollector(config, db, provenance, source)
        call_bodies = []

        def mock_req(method, url, **kwargs):
            call_bodies.append(kwargs.get("json", {}))
            start = call_bodies[-1]["request_options"]["paginate"]["start"]
            if start == 0:
                return make_response(200, url, {
                    "result_set": [{"identifier": "1ABC"}, {"identifier": "2XYZ"}],
                    "total_count": 3,
                })
            return make_response(200, url, {
                "result_set": [{"identifier": "3DEF"}],
                "total_count": 3,
            })

        with patch.object(collector, "_make_request", side_effect=mock_req):
            result = collector.search({"term": "kinase", "rows": 2}, max_pages=5)
            assert result.success
            assert len(call_bodies) == 2  # 2 pages réellement fetcher
            assert result.data["dataset_ids"] == ["1ABC", "2XYZ", "3DEF"]
            assert result.data["pages_fetched"] == 2

    def test_download_normalizes_file_path(self, config, db, provenance, tmp_path):
        source = make_source(source_id="rcsb", connector="rcsb")
        collector = RCSBCollector(config, db, provenance, source)
        with patch.object(collector, "_download_file") as mock_dl:
            target = tmp_path / "01" / "rcsb" / "1ABC.pdb"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("ATOM ...")
            mock_dl.return_value = {"file_path": str(target), "file_size": 8, "sha256": "abc"}
            result = collector.download("1ABC", str(tmp_path))
            assert result.success
            assert "file_path" in result.data
            assert "sha256" in result.data


class TestMaterialsProjectCompat:
    def test_search_normalizes_dataset_ids(self, config, db, provenance):
        source = make_source(source_id="materials_project", connector="materials_project")
        collector = MaterialsProjectCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://api.materialsproject.org/materials", [
                {"material_id": "mp-1", "formula": "Fe2O3"},
                {"material_id": "mp-2", "formula": "TiO2"},
            ])
            result = collector.search({"criteria": "{}"}, max_pages=1)
            assert result.success
            assert result.data["dataset_ids"] == ["mp-1", "mp-2"]

    def test_download_reuses_provided_metadata(self, config, db, provenance, tmp_path):
        """Point 4 de la revue : download() ne doit PAS rappeller fetch_metadata."""
        source = make_source(source_id="materials_project", connector="materials_project")
        collector = MaterialsProjectCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        metadata = {"material_id": "mp-1", "formula": "Fe2O3"}

        with patch.object(collector, "fetch_metadata") as mock_fetch:
            result = collector.download("mp-1", str(tmp_path), metadata=metadata)
            assert result.success
            mock_fetch.assert_not_called()  # PAS de nouvelle requête
            assert "file_path" in result.data

    def test_download_without_metadata_calls_fetch(self, config, db, provenance, tmp_path):
        source = make_source(source_id="materials_project", connector="materials_project")
        collector = MaterialsProjectCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        with patch.object(collector, "fetch_metadata") as mock_fetch, \
             patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://api.materialsproject.org/materials/mp-1", {
                "material_id": "mp-1"
            })
            mock_fetch.return_value = CollectionResult(
                success=True, message="ok",
                data={"metadata": {"material_id": "mp-1"}, "dataset_id": "mp-1"},
            )
            result = collector.download("mp-1", str(tmp_path))
            assert result.success
            mock_fetch.assert_called_once()


class TestFREDCompat:
    def test_search_normalizes_dataset_ids(self, config, db, provenance):
        source = make_source(source_id="fred", connector="fred")
        collector = FREDCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://api.stlouisfed.org/fred/series/search", {
                "seriess": [{"id": "GDP"}, {"id": "CPIAUCSL"}],
                "meta": {"total": 2},
            })
            result = collector.search({"search_text": "gdp"}, max_pages=1)
            assert result.success
            assert result.data["dataset_ids"] == ["GDP", "CPIAUCSL"]
            assert result.data["total"] == 2

    def test_search_real_pagination(self, config, db, provenance):
        """La pagination FRED (offset/limit) doit réellement paginer."""
        source = make_source(source_id="fred", connector="fred")
        collector = FREDCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        call_params = []

        def mock_req(method, url, **kwargs):
            call_params.append(kwargs.get("params", {}))
            offset = call_params[-1].get("offset", 0)
            if offset == 0:
                return make_response(200, url, {
                    "seriess": [{"id": "GDP"}, {"id": "CPI"}],
                    "meta": {"total": 3},
                })
            return make_response(200, url, {
                "seriess": [{"id": "UNRATE"}],
                "meta": {"total": 3},
            })

        with patch.object(collector, "_make_request", side_effect=mock_req):
            result = collector.search({"search_text": "", "limit": 2}, max_pages=5)
            assert result.success
            assert len(call_params) == 2
            assert result.data["dataset_ids"] == ["GDP", "CPI", "UNRATE"]

    def test_download_normalizes_file_path(self, config, db, provenance, tmp_path):
        source = make_source(source_id="fred", connector="fred")
        collector = FREDCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://api.stlouisfed.org/fred/series/observations", {
                "observations": [{"date": "2024-01-01", "value": "100"}]
            })
            result = collector.download("GDP", str(tmp_path))
            assert result.success
            assert "file_path" in result.data
            assert "sha256" in result.data


class TestEurostatCompat:
    def test_search_signature_accepts_max_pages(self, config, db, provenance):
        source = make_source(source_id="eurostat", connector="eurostat")
        collector = EurostatCollector(config, db, provenance, source)
        with patch.object(collector, "_make_request") as mock_req:
            mock_req.return_value = make_response(200, "https://ec.europa.eu/eurostat/api/statistics/1.0/data/demo_gdp", {
                "id": ["unit", "geo"], "value": {"1": "100"}
            })
            # Nouvelle signature : max_pages accepté
            result = collector.search({"dataset": "demo_gdp"}, max_pages=3)
            assert result.success
            assert "dataset_ids" in result.data
            assert result.data["dataset_ids"] == ["demo_gdp"]

    def test_download_accepts_metadata_param(self, config, db, provenance, tmp_path):
        source = make_source(source_id="eurostat", connector="eurostat")
        collector = EurostatCollector(config, db, provenance, source)
        metadata = {"id": ["unit"], "value": {"1": "100"}}
        with patch.object(collector, "fetch_metadata") as mock_fetch:
            result = collector.download("demo_gdp", str(tmp_path), metadata=metadata)
            assert result.success
            mock_fetch.assert_not_called()  # réutilise les métadonnées
            assert "file_path" in result.data

    def test_download_signature_has_metadata(self, config, db, provenance, tmp_path):
        """Vérifie que download() a bien le paramètre metadata (point 2)."""
        import inspect
        source = make_source(source_id="eurostat", connector="eurostat")
        collector = EurostatCollector(config, db, provenance, source)
        sig = inspect.signature(collector.download)
        assert "metadata" in sig.parameters
        sig_search = inspect.signature(collector.search)
        assert "max_pages" in sig_search.parameters


class TestBaseCollectorAbstractSignature:
    """Point 2 de la revue : BaseCollector.search doit déclarer max_pages."""

    def test_abstract_search_has_max_pages(self):
        import inspect
        from lunar_global.collectors.base import BaseCollector
        sig = inspect.signature(BaseCollector.search)
        assert "max_pages" in sig.parameters

    def test_abstract_download_has_metadata(self):
        import inspect
        from lunar_global.collectors.base import BaseCollector
        sig = inspect.signature(BaseCollector.download)
        assert "metadata" in sig.parameters


class TestOrchestratorEndToEnd:
    """Scénarios bout en bout : Orchestrator → search → IDs → metadata
    → download → intégrité → SQLite (points 7 et 9 de la revue)."""

    def _make_zenodo_source(self):
        from lunar_global.configuration import Source as SourceModel
        return SourceModel(
            source_id="zenodo", domain_id="01", name="Zenodo",
            official_url="https://zenodo.org", api_url="https://zenodo.org/api/records",
            access_type="rest_api", license="CC0-1.0",
            terms_url="https://zenodo.org/terms", connector="zenodo",
            status="available", retrieval_method="api", data_role="discovery",
        )

    def test_full_cycle_zenodo_mocked(self, isolated_orch, tmp_path):
        """Cycle complet STRICT : le checksum source est le VRAI sha256 du
        fichier, le statut final DOIT être integrity_verified, et les
        fichiers doivent être enregistrés en SQLite (point 7 de la revue).
        """
        import hashlib

        orch = isolated_orch
        from lunar_global.collectors.zenodo import ZenodoCollector

        source = self._make_zenodo_source()
        collector = ZenodoCollector(orch.config, orch.db, orch.provenance, source)
        raw_dir = Path(orch.config.settings.raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)

        # Écrire le fichier AVANT de définir le payload pour utiliser le
        # VRAI checksum source (pas de valeur fictive)
        target = raw_dir / "01" / "zenodo" / "data.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        content = b"a,b,c\n1,2,3\n"
        target.write_bytes(content)
        real_sha256 = hashlib.sha256(content).hexdigest()

        search_payload = {
            "hits": {
                "hits": [{"id": 12345, "metadata": {"title": "Test dataset"}}],
                "total": 1,
            }
        }
        meta_payload = {
            "id": 12345,
            "metadata": {"title": "Test dataset"},
            "files": [{
                "key": "data.csv", "size": len(content),
                # VRAI checksum fourni par la source Zenodo
                "checksum": f"sha256:{real_sha256}",
                "links": {"self": "https://zenodo.org/api/records/12345/files/data.csv/content"},
            }],
        }

        def mock_make_request(method, url, **kwargs):
            if "/records" in url and "12345" not in url:
                return make_response(200, url, search_payload)
            return make_response(200, url, meta_payload)

        with patch.object(collector, "_make_request", side_effect=mock_make_request), \
             patch.object(collector, "_download_file") as mock_dl:
            mock_dl.return_value = {
                "file_path": str(target), "file_size": len(content),
                "sha256": real_sha256,
            }

            cycle = orch._run_collector_cycle(collector, source, "sample", raw_dir)

        # IDs extraits via la normalisation
        id_steps = [s for s in cycle["steps"] if s["step"] == "id_extraction"]
        assert id_steps and id_steps[0]["ids_extracted"] == 1
        assert cycle["datasets_discovered"] >= 1

        # STRICT : le statut final DOIT être integrity_verified
        assert cycle["final_status"] == "integrity_verified"

        # La vérification source a RÉELLEMENT été faite et a réussi
        integrity_steps = [s for s in cycle["steps"] if s["step"] == "integrity"]
        assert integrity_steps
        assert all(s["status"] == "completed" for s in integrity_steps)
        assert all(s.get("source_verified") is True for s in integrity_steps)
        assert all(s.get("source_comparison_done") is True for s in integrity_steps)

        # Les fichiers sont bien enregistrés en SQLite
        db_paths = orch.db.get_all_file_paths()
        assert str(target) in db_paths

    def test_zenodo_md5_source_checksum_verified(self, isolated_orch, tmp_path):
        """Point 4 de la revue : un checksum source en MD5 doit être
        RÉELLEMENT comparé en MD5 (pas ignoré avec source_verified=True
        falsifié)."""
        import hashlib

        orch = isolated_orch
        from lunar_global.collectors.zenodo import ZenodoCollector

        source = self._make_zenodo_source()
        collector = ZenodoCollector(orch.config, orch.db, orch.provenance, source)
        raw_dir = Path(orch.config.settings.raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)

        target = raw_dir / "01" / "zenodo" / "data.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        content = b"a,b,c\n1,2,3\n"
        target.write_bytes(content)
        real_md5 = hashlib.md5(content).hexdigest()
        real_sha256 = hashlib.sha256(content).hexdigest()

        meta_payload = {
            "id": 12345,
            "metadata": {"title": "Test"},
            "files": [{
                "key": "data.csv", "size": len(content),
                "checksum": f"md5:{real_md5}",  # checksum source en MD5
                "links": {"self": "https://zenodo.org/api/records/12345/files/data.csv/content"},
            }],
        }
        search_payload = {"hits": {"hits": [{"id": 12345}], "total": 1}}

        def mock_make_request(method, url, **kwargs):
            if "/records" in url and "12345" not in url:
                return make_response(200, url, search_payload)
            return make_response(200, url, meta_payload)

        with patch.object(collector, "_make_request", side_effect=mock_make_request), \
             patch.object(collector, "_download_file") as mock_dl:
            mock_dl.return_value = {
                "file_path": str(target), "file_size": len(content),
                "sha256": real_sha256,
            }
            cycle = orch._run_collector_cycle(collector, source, "sample", raw_dir)

        assert cycle["final_status"] == "integrity_verified"
        integrity_steps = [s for s in cycle["steps"] if s["step"] == "integrity"]
        assert integrity_steps[0]["source_verified"] is True
        assert integrity_steps[0]["source_comparison_done"] is True

    def test_zenodo_bad_source_checksum_fails(self, isolated_orch, tmp_path):
        """Un checksum source FAUX doit faire ÉCHOUER la vérification
        (pas de faux positif)."""
        import hashlib

        orch = isolated_orch
        from lunar_global.collectors.zenodo import ZenodoCollector

        source = self._make_zenodo_source()
        collector = ZenodoCollector(orch.config, orch.db, orch.provenance, source)
        raw_dir = Path(orch.config.settings.raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)

        target = raw_dir / "01" / "zenodo" / "data.csv"
        target.parent.mkdir(parents=True, exist_ok=True)
        content = b"a,b,c\n1,2,3\n"
        target.write_bytes(content)
        real_sha256 = hashlib.sha256(content).hexdigest()
        fake_sha256 = "0" * 64  # checksum source intentionnellement faux

        meta_payload = {
            "id": 12345,
            "metadata": {"title": "Test"},
            "files": [{
                "key": "data.csv", "size": len(content),
                "checksum": f"sha256:{fake_sha256}",
                "links": {"self": "https://zenodo.org/api/records/12345/files/data.csv/content"},
            }],
        }
        search_payload = {"hits": {"hits": [{"id": 12345}], "total": 1}}

        def mock_make_request(method, url, **kwargs):
            if "/records" in url and "12345" not in url:
                return make_response(200, url, search_payload)
            return make_response(200, url, meta_payload)

        with patch.object(collector, "_make_request", side_effect=mock_make_request), \
             patch.object(collector, "_download_file") as mock_dl:
            mock_dl.return_value = {
                "file_path": str(target), "file_size": len(content),
                "sha256": real_sha256,
            }
            cycle = orch._run_collector_cycle(collector, source, "sample", raw_dir)

        # La vérification source a ÉCHOUÉ : le dataset ne doit PAS être
        # compté comme integrity_verified
        assert cycle["final_status"] != "integrity_verified"
        assert cycle["files_integrity_verified"] == 0
        integrity_steps = [s for s in cycle["steps"] if s["step"] == "integrity"]
        assert any(s["status"] == "failed" for s in integrity_steps)
