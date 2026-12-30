"""Tests stricts — troisième série de corrections (revue commit 0c12a69).

Couvre explicitement :
- URLs, méthodes HTTP et paramètres des connecteurs RCSB / Materials Project
- Checksums Zenodo : valide, invalide, algorithme non supporté
- Quotas de volume PARTAGÉS entre collecteurs successifs
- Unités scientifiques : dimensions et valeurs numériques
- SQLite : collision dataset_id entre deux sources
- NCBI : niveaux metadata/record/raw data, GEO FTP, SRA Toolkit
"""

import hashlib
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
from lunar_global.collectors.ncbi import NCBICollector
from lunar_global.collectors.zenodo import ZenodoCollector
from lunar_global.collectors.fred import FREDCollector
from lunar_global.validation.integrity import IntegrityChecker
from lunar_global.validation.security import SharedVolumeTracker, DownloadSecurityManager
from lunar_global.parameters.units import UnitConverter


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


def make_response(status_code: int, url: str, json_data) -> httpx.Response:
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


# === 1. RCSB : URLs, méthodes HTTP et paramètres exacts ===

class TestRCSBUrls:
    def test_search_uses_search_api_v2_post(self, config, db, provenance):
        """Search API = https://search.rcsb.org/rcsbsearch/v2/query en POST."""
        source = make_source(source_id="rcsb", connector="rcsb")
        collector = RCSBCollector(config, db, provenance, source)
        captured = {}

        def mock_req(method, url, **kwargs):
            captured["method"] = method
            captured["url"] = url
            captured["json"] = kwargs.get("json")
            return make_response(200, url, {"result_set": [], "total_count": 0})

        with patch.object(collector, "_make_request", side_effect=mock_req):
            collector.search({"term": "kinase"}, max_pages=1)

        assert captured["method"] == "POST"
        assert captured["url"] == "https://search.rcsb.org/rcsbsearch/v2/query"
        # Paramètres de pagination envoyés dans le body
        paginate = captured["json"]["request_options"]["paginate"]
        assert paginate["start"] == 0
        assert paginate["rows"] == 10

    def test_fetch_metadata_uses_data_api_rest_v1(self, config, db, provenance):
        """Data API = https://data.rcsb.org/rest/v1/core/entry/{id} en GET."""
        source = make_source(source_id="rcsb", connector="rcsb")
        collector = RCSBCollector(config, db, provenance, source)
        captured = {}

        def mock_req(method, url, **kwargs):
            captured["method"] = method
            captured["url"] = url
            return make_response(200, url, {"entry": {}})

        with patch.object(collector, "_make_request", side_effect=mock_req):
            collector.fetch_metadata("1abc")

        assert captured["method"] == "GET"
        assert captured["url"] == "https://data.rcsb.org/rest/v1/core/entry/1ABC"

    def test_download_uses_files_rcsb_pdb(self, config, db, provenance, tmp_path):
        """Téléchargement = https://files.rcsb.org/download/{id}.pdb."""
        source = make_source(source_id="rcsb", connector="rcsb")
        collector = RCSBCollector(config, db, provenance, source)
        captured = {}

        def mock_dl(url, file_path, **kwargs):
            captured["url"] = url
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text("ATOM test")
            return {"file_path": str(file_path), "file_size": 9, "sha256": "abc"}

        with patch.object(collector, "_download_file", side_effect=mock_dl):
            collector.download("1abc", str(tmp_path))

        assert captured["url"] == "https://files.rcsb.org/download/1ABC.pdb"


# === 2. Materials Project : routes et pagination exactes ===

class TestMaterialsProjectApi:
    def test_search_uses_materials_summary_with_limit_skip(self, config, db, provenance):
        """Route /materials/summary avec _limit/_skip (API actuelle)."""
        source = make_source(source_id="materials_project", connector="materials_project")
        collector = MaterialsProjectCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        captured = {}

        def mock_req(method, url, **kwargs):
            captured["method"] = method
            captured["url"] = url
            captured["params"] = kwargs.get("params", {})
            return make_response(200, url, {"data": [], "meta": {}})

        with patch.object(collector, "_make_request", side_effect=mock_req):
            collector.search({"criteria": "{}"}, max_pages=1)

        assert captured["method"] == "GET"
        assert captured["url"] == "https://api.materialsproject.org/materials/summary"
        params = captured["params"]
        assert params["_limit"] == 10
        assert params["_skip"] == 0
        assert "API_KEY" in params
        # Les anciens paramètres ne doivent PLUS être utilisés
        assert "limit" not in params
        assert "skip" not in params

    def test_pagination_two_pages_exact_params(self, config, db, provenance):
        """Pagination sur DEUX pages avec vérification exacte des paramètres."""
        source = make_source(source_id="materials_project", connector="materials_project")
        collector = MaterialsProjectCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        calls = []

        def mock_req(method, url, **kwargs):
            params = kwargs.get("params", {})
            calls.append({"url": url, "params": dict(params)})
            if params["_skip"] == 0:
                return make_response(200, url, {"data": [
                    {"material_id": "mp-1"}, {"material_id": "mp-2"},
                ]})
            return make_response(200, url, {"data": [{"material_id": "mp-3"}]})

        with patch.object(collector, "_make_request", side_effect=mock_req):
            result = collector.search({"criteria": "{}", "limit": 2}, max_pages=5)

        assert result.success
        assert len(calls) == 2  # DEUX pages réellement fetcher
        assert calls[0]["url"] == "https://api.materialsproject.org/materials/summary"
        assert calls[0]["params"]["_limit"] == 2
        assert calls[0]["params"]["_skip"] == 0
        assert calls[1]["params"]["_skip"] == 2  # deuxième page : skip=limit
        assert result.data["dataset_ids"] == ["mp-1", "mp-2", "mp-3"]
        assert result.data["pages_fetched"] == 2

    def test_fetch_metadata_uses_summary_route(self, config, db, provenance):
        source = make_source(source_id="materials_project", connector="materials_project")
        collector = MaterialsProjectCollector(config, db, provenance, source)
        collector.api_key = "test-key"
        captured = {}

        def mock_req(method, url, **kwargs):
            captured["url"] = url
            return make_response(200, url, {"data": {"material_id": "mp-1"}})

        with patch.object(collector, "_make_request", side_effect=mock_req):
            collector.fetch_metadata("mp-1")

        assert captured["url"] == "https://api.materialsproject.org/materials/summary/mp-1"


# === 4. Checksums Zenodo : valide / invalide / algo non supporté ===

class TestSourceChecksumVerification:
    def test_sha256_valid(self, tmp_path):
        checker = IntegrityChecker()
        f = tmp_path / "data.bin"
        content = b"hello world"
        f.write_bytes(content)
        sha = hashlib.sha256(content).hexdigest()
        result = checker.check_file_with_source_checksum(f, f"sha256:{sha}")
        assert result["valid"] is True
        assert result["source_verified"] is True
        assert result["verified"] is True
        assert result["algorithm"] == "sha256"

    def test_md5_valid(self, tmp_path):
        checker = IntegrityChecker()
        f = tmp_path / "data.bin"
        content = b"hello world"
        f.write_bytes(content)
        md5 = hashlib.md5(content).hexdigest()
        result = checker.check_file_with_source_checksum(f, f"md5:{md5}")
        assert result["valid"] is True
        assert result["source_verified"] is True
        assert result["algorithm"] == "md5"

    def test_checksum_invalid(self, tmp_path):
        checker = IntegrityChecker()
        f = tmp_path / "data.bin"
        f.write_bytes(b"hello world")
        result = checker.check_file_with_source_checksum(f, f"sha256:{'0' * 64}")
        assert result["valid"] is False
        assert result["source_verified"] is False
        assert result["verified"] is True  # comparaison FAITE mais a échoué

    def test_unsupported_algorithm_not_verified(self, tmp_path):
        """Algo non supporté : source_verified DOIT rester False."""
        checker = IntegrityChecker()
        f = tmp_path / "data.bin"
        f.write_bytes(b"hello world")
        result = checker.check_file_with_source_checksum(f, "crc32:deadbeef")
        assert result["valid"] is False
        assert result["source_verified"] is False
        assert result["verified"] is False  # comparaison NON faite
        assert "Unsupported" in result["error"]

    def test_malformed_checksum_not_verified(self, tmp_path):
        checker = IntegrityChecker()
        f = tmp_path / "data.bin"
        f.write_bytes(b"hello world")
        result = checker.check_file_with_source_checksum(f, "no-colon-here")
        assert result["valid"] is False
        assert result["source_verified"] is False


# === 5. Quotas de volume PARTAGÉS entre collecteurs ===

class TestSharedVolumeQuota:
    def test_counter_not_reset_between_collectors(self, config, db, provenance):
        """Deux collecteurs avec le MÊME tracker partagé : le compteur
        ne repart PAS à zéro entre les sources (point 5 de la revue)."""
        tracker = SharedVolumeTracker(
            max_total_volume_bytes=1024 * 1024,  # 1 Mo
            max_domain_volume_bytes=512 * 1024,  # 512 Ko par domaine
        )
        source_a = make_source(source_id="src_a", domain_id="01", connector="zenodo")
        source_b = make_source(source_id="src_b", domain_id="01", connector="zenodo")
        collector_a = ZenodoCollector(config, db, provenance, source_a,
                                      volume_tracker=tracker)
        collector_b = ZenodoCollector(config, db, provenance, source_b,
                                      volume_tracker=tracker)

        # Les deux collecteurs DOIVENT partager le même tracker
        assert collector_a.security.volume_tracker is tracker
        assert collector_b.security.volume_tracker is tracker

        # Collector A télécharge 300 Ko
        collector_a.security.record_download(300 * 1024)
        assert tracker.total_downloaded == 300 * 1024
        # Collector B télécharge 300 Ko : le total CUMULE (600 Ko)
        collector_b.security.record_download(300 * 1024)
        assert tracker.total_downloaded == 600 * 1024
        assert tracker.domain_downloaded["01"] == 600 * 1024

        # La limite PAR DOMAINE (512 Ko) est dépassée → bloqué
        check = collector_b.security.check_total_volume()
        assert check["allowed"] is False
        assert "Domain volume limit" in check["error"]

    def test_global_limit_shared(self):
        tracker = SharedVolumeTracker(max_total_volume_bytes=1000)
        tracker.record(600, "01")
        tracker.record(500, "02")  # autre domaine, total global = 1100 > 1000
        check = tracker.check_limits("02")
        assert check["allowed"] is False
        assert "Total volume limit" in check["error"]

    def test_registry_shares_one_tracker(self, config, db, provenance):
        """Le registry fournit UN tracker unique à tous les collecteurs."""
        from lunar_global.collectors.registry import CollectorRegistry
        registry = CollectorRegistry(config, db, provenance)
        source_a = make_source(source_id="src_a", connector="zenodo")
        source_b = make_source(source_id="src_b", connector="zenodo")
        collector_a = registry.get_collector(source_a)
        collector_b = registry.get_collector(source_b)
        assert collector_a is not None and collector_b is not None
        assert collector_a.security.volume_tracker is collector_b.security.volume_tracker
        assert collector_a.security.volume_tracker is registry.volume_tracker


# === 6. Unités scientifiques ===

class TestScientificUnits:
    @pytest.fixture
    def converter(self):
        return UnitConverter()

    def test_concentration_dimensions(self, converter):
        """m_3/cm_3 = concentrations inverses (1/volume), pas des volumes."""
        assert converter.get_dimension("m_3") == "1 / [length] ** 3"
        assert converter.get_dimension("cm_3") == "1 / [length] ** 3"
        assert converter.get_dimension("meter**3") == "[length] ** 3"

    def test_concentration_numeric(self, converter):
        """1000 m⁻³ = 0.001 cm⁻³ (1 m³ = 10⁶ cm³)."""
        result = converter.convert(1000.0, "m_3", "cm_3")
        assert result["success"] is True
        assert result["converted_value"] == pytest.approx(0.001)

    def test_electron_mobility_units(self, converter):
        """Mobilité électronique cm²/(V·s) convertible en m²/(V·s)."""
        result = converter.convert(1.0, "cm2_per_Vs", "m2_per_Vs")
        assert result["success"] is True
        # 1 cm² = 0.0001 m²
        assert result["converted_value"] == pytest.approx(0.0001)

    def test_resistivity_units(self, converter):
        """Résistivité Ω·m convertible en Ω·cm."""
        result = converter.convert(1.0, "ohm_meter", "ohm_cm")
        assert result["success"] is True
        # 1 m = 100 cm
        assert result["converted_value"] == pytest.approx(100.0)

    def test_power_units(self, converter):
        result = converter.convert(1000.0, "watt", "kilowatt")
        assert result["success"] is True
        assert result["converted_value"] == pytest.approx(1.0)

    def test_incompatible_dimensions_rejected(self, converter):
        """Concentration (1/m³)vers puissance (W) doit être rejetée."""
        result = converter.convert(1.0, "m_3", "watt")
        assert result["success"] is False
        assert result["status"] == "incompatible_dimensions"

    def test_volume_not_convertible_to_concentration(self, converter):
        """Un VOLUME (m³) ne doit PAS être convertible en concentration (1/m³)."""
        result = converter.convert(1.0, "meter**3", "m_3")
        assert result["success"] is False
        assert result["status"] == "incompatible_dimensions"


# === 8. SQLite : collision dataset_id entre sources ===

class TestDatasetIdCollision:
    def test_same_dataset_id_different_sources_kept(self, config, tmp_path):
        """Deux sources avec le MÊME dataset_id : les DEUX enregistrements
        doivent être conservés (clé composite source_id + dataset_id)."""
        database = Database(config)

        database.register_dataset({
            "dataset_id": "SHARED-ID",
            "source_id": "source_a",
            "domain_id": "01",
            "name": "Dataset from source A",
            "url": "https://a.example.com",
            "status": "downloaded",
            "file_path": "/tmp/a.bin",
            "file_size": 10,
            "sha256": "aaa",
            "license": "CC0",
        })
        database.register_dataset({
            "dataset_id": "SHARED-ID",
            "source_id": "source_b",
            "domain_id": "02",
            "name": "Dataset from source B",
            "url": "https://b.example.com",
            "status": "downloaded",
            "file_path": "/tmp/b.bin",
            "file_size": 20,
            "sha256": "bbb",
            "license": "CC0",
        })

        with database.get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM datasets WHERE dataset_id = 'SHARED-ID'"
            ).fetchall()
        assert len(rows) == 2  # LES DEUX enregistrements sont conservés
        source_ids = {row["source_id"] for row in rows}
        assert source_ids == {"source_a", "source_b"}

    def test_register_file_unique_per_source(self, config, tmp_path):
        """Deux fichiers avec le même file_id fourni mais des sources
        différentes ne s'écrasent pas mutuellement."""
        database = Database(config)

        database.register_file({
            "file_id": "FILE-abc123",
            "dataset_id": "DS-1",
            "source_id": "source_a",
            "original_name": "a.bin",
            "stored_path": "/tmp/a.bin",
            "file_size": 10,
            "sha256": "aaa",
        })
        database.register_file({
            "file_id": "FILE-abc123",
            "dataset_id": "DS-1",
            "source_id": "source_b",
            "original_name": "b.bin",
            "stored_path": "/tmp/b.bin",
            "file_size": 20,
            "sha256": "bbb",
        })

        with database.get_connection() as conn:
            rows = conn.execute("SELECT * FROM files").fetchall()
        assert len(rows) == 2


# === 3. NCBI : niveaux et honnêteté ===

class TestNcbiDataLevels:
    def test_geo_extract_ftp_directory_from_efetch_text(self, config, db, provenance):
        """L'extraction du répertoire FTP se fait depuis le TEXTE EFetch
        (validé en réel : ESummary ne contient AUCUNE URL)."""
        source = make_source(source_id="ncbi_geo", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        efetch_text = (
            "1. NHGRI_Melanoma_class\n"
            "Organism:\tHomo sapiens\n"
            "ftp://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/\n"
        )
        url = collector._extract_geo_ftp_directory(efetch_text)
        assert url == "https://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/"

    def test_geo_extract_ftp_directory_absent(self, config, db, provenance):
        source = make_source(source_id="ncbi_geo", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        assert collector._extract_geo_ftp_directory("pas de lien ici") is None

    def test_geo_list_directory(self, config, db, provenance):
        """Le listing retourne les URLs absolues des fichiers, pas les
        sous-répertoires ni les liens externes."""
        source = make_source(source_id="ncbi_geo", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        html = (
            '<a href="/geo/series/GSEnnn/">Parent</a>'
            '<a href="GSE1_series_matrix.txt.gz">fichier</a>'
            '<a href="subdir/">sous-répertoire</a>'
            '<a href="https://www.hhs.gov/x">externe</a>'
        )
        with patch.object(collector, "_make_request") as mock_req:
            request = httpx.Request("GET", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/matrix/")
            mock_req.return_value = httpx.Response(200, text=html, request=request)
            files = collector._list_geo_directory(
                "https://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/matrix/"
            )
        assert files == [
            "https://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/matrix/GSE1_series_matrix.txt.gz"
        ]

    def test_geo_download_level_with_ftp_files(self, config, db, provenance, tmp_path):
        """GEO avec lien FTP dans le EFetch : raw_data_downloaded seulement
        si les fichiers matrix/soft sont RÉELLEMENT téléchargés."""
        source = make_source(source_id="ncbi_geo", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)

        with patch.object(collector, "_stream_efetch_to_file") as mock_efetch, \
             patch.object(collector, "_list_geo_directory") as mock_list, \
             patch.object(collector, "_download_file") as mock_dl:

            def mock_stream(url, params, file_path):
                # Écrire le vrai contenu EFetch au chemin demandé (comme le
                # fait la vraie méthode _stream_efetch_to_file)
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(
                    "ftp://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/"
                )
                return {
                    "file_path": str(file_path), "file_size": 60, "sha256": "abc"
                }

            mock_efetch.side_effect = mock_stream

            def fake_list(url):
                if url.endswith("matrix/"):
                    return [
                        "https://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/matrix/GSE1_series_matrix.txt.gz"
                    ]
                return []  # soft/ : aucun fichier dans ce test

            mock_list.side_effect = fake_list

            def mock_download(url, file_path, **kwargs):
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_bytes(b"GEO matrix data")
                return {"file_path": str(file_path), "file_size": 15, "sha256": "def"}

            mock_dl.side_effect = mock_download
            result = collector.download("GDS123", str(tmp_path), metadata={"t": "x"})

        assert result.success
        assert result.data["download_level"] == "raw_data_downloaded"
        assert "raw_data_downloaded" in result.data["levels_achieved"]
        assert "metadata_downloaded" in result.data["levels_achieved"]
        assert "record_downloaded" in result.data["levels_achieved"]
        assert len(result.data["raw_data_files"]) == 1

    def test_geo_no_ftp_links_stays_record_level(self, config, db, provenance, tmp_path):
        """GEO sans lien FTP exploitable : le niveau reste record_downloaded,
        JAMAIS raw_data_downloaded."""
        source = make_source(source_id="ncbi_geo", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)

        with patch.object(collector, "_stream_efetch_to_file") as mock_efetch:
            def mock_stream(url, params, file_path):
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text("Aucun lien FTP ici")
                return {
                    "file_path": str(file_path), "file_size": 18, "sha256": "abc"
                }

            mock_efetch.side_effect = mock_stream
            result = collector.download("GDS123", str(tmp_path), metadata={"t": "x"})

        assert result.success
        assert result.data["download_level"] == "record_downloaded"
        assert "raw_data_downloaded" not in result.data["levels_achieved"]
        assert result.data["raw_data_files"] == []
        assert result.data["full_data_required"] == "ftp_directory"

    def test_sra_xml_is_not_presented_as_sequences(self, config, db, provenance, tmp_path):
        """SRA : le XML EFetch ne doit JAMAIS être raw_data_downloaded.
        Sans SRA Toolkit, le niveau reste record_downloaded."""
        source = make_source(source_id="ncbi_sra", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)

        with patch.object(collector, "_stream_efetch_to_file") as mock_efetch, \
             patch("shutil.which", return_value=None):  # SRA Toolkit absent
            mock_efetch.return_value = {
                "file_path": str(tmp_path / "rec.xml"), "file_size": 10, "sha256": "abc"
            }
            result = collector.download("SRR123", str(tmp_path), metadata={"study": "x"})

        assert result.success
        assert result.data["download_level"] == "record_downloaded"
        assert "raw_data_downloaded" not in result.data["levels_achieved"]
        assert result.data["full_data_required"] == "sra_toolkit"
        assert "prefetch" in result.data["note"]
        assert "fasterq-dump" in result.data["note"]

    def test_pubmed_level_record_downloaded(self, config, db, provenance, tmp_path):
        source = make_source(source_id="pubmed", connector="ncbi")
        collector = NCBICollector(config, db, provenance, source)
        with patch.object(collector, "_stream_efetch_to_file") as mock_efetch:
            mock_efetch.return_value = {
                "file_path": str(tmp_path / "rec.xml"), "file_size": 10, "sha256": "abc"
            }
            result = collector.download("12345", str(tmp_path), metadata={"title": "T"})
        assert result.success
        assert result.data["download_level"] == "record_downloaded"
        assert result.data["levels_achieved"] == ["metadata_downloaded", "record_downloaded"]
