"""Tests de migration SQLite — relation files ↔ datasets (revue migration).

Vérifie que :
- une ANCIENNE base (datasets PK dataset_id seul, files FK dataset_id
  simple, sans source_id) est migrée vers :
  datasets PK (source_id, dataset_id) et files FK composite
  (source_id, dataset_id) REFERENCES datasets(source_id, dataset_id)
- les données existantes sont préservées et files.source_id est rempli
- la contrainte composite est FONCTIONNELLE (foreign_keys=ON)
- une NOUVELLE base déclare la même contrainte
"""

import sqlite3
from pathlib import Path

import pytest

from lunar_global.configuration import Configuration
from lunar_global.database import Database


OLD_SCHEMA = """
CREATE TABLE sources (
    source_id TEXT PRIMARY KEY,
    domain_id TEXT,
    name TEXT,
    status TEXT,
    last_checked TEXT,
    retrieval_method TEXT,
    data_role TEXT,
    notes TEXT
);
CREATE TABLE datasets (
    dataset_id TEXT PRIMARY KEY,
    source_id TEXT,
    domain_id TEXT,
    name TEXT,
    url TEXT,
    status TEXT,
    downloaded_at TEXT,
    file_path TEXT,
    file_size INTEGER,
    sha256 TEXT,
    license TEXT,
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);
CREATE TABLE files (
    file_id TEXT PRIMARY KEY,
    dataset_id TEXT,
    original_name TEXT,
    stored_path TEXT,
    file_size INTEGER,
    mime_type TEXT,
    sha256 TEXT,
    integrity_status TEXT,
    retrieved_at TEXT,
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id)
);
"""


def _create_old_database(db_path: Path) -> None:
    """Crée une ancienne base avec données existantes."""
    conn = sqlite3.connect(str(db_path))
    conn.executescript(OLD_SCHEMA)
    conn.execute(
        "INSERT INTO sources (source_id, domain_id, name, status) "
        "VALUES ('src_a', '01', 'Source A', 'available')"
    )
    conn.execute(
        "INSERT INTO sources (source_id, domain_id, name, status) "
        "VALUES ('src_b', '02', 'Source B', 'available')"
    )
    conn.execute(
        "INSERT INTO datasets (dataset_id, source_id, domain_id, name, status, "
        "file_path, file_size, sha256) VALUES "
        "('DS-1', 'src_a', '01', 'Dataset A', 'downloaded', '/tmp/a.bin', 10, 'aaa')"
    )
    conn.execute(
        "INSERT INTO datasets (dataset_id, source_id, domain_id, name, status, "
        "file_path, file_size, sha256) VALUES "
        "('DS-2', 'src_b', '02', 'Dataset B', 'downloaded', '/tmp/b.bin', 20, 'bbb')"
    )
    conn.execute(
        "INSERT INTO files (file_id, dataset_id, original_name, stored_path, "
        "file_size, sha256) VALUES "
        "('F-1', 'DS-1', 'a.bin', '/tmp/a.bin', 10, 'aaa')"
    )
    conn.execute(
        "INSERT INTO files (file_id, dataset_id, original_name, stored_path, "
        "file_size, sha256) VALUES "
        "('F-2', 'DS-2', 'b.bin', '/tmp/b.bin', 20, 'bbb')"
    )
    conn.commit()
    conn.close()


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
    return cfg


def _dataset_pk(conn) -> list[str]:
    return [
        row[1] for row in conn.execute("PRAGMA table_info(datasets)") if row[5]
    ]


def _files_fk_to_datasets(conn) -> set[tuple[str, str]]:
    """Retourne l'ensemble (from_col, to_col) des FK files→datasets."""
    return {
        (row[3], row[4])
        for row in conn.execute("PRAGMA foreign_key_list(files)")
        if row[2] == "datasets"
    }


def test_migration_old_database_rebuilds_composite_relation(config, tmp_path):
    """Migration complète : PK datasets composite + FK files composite,
    données préservées, source_id rempli par jointure."""
    db_path = tmp_path / "test.db"
    _create_old_database(db_path)

    # Instancier Database déclenche _init_db → _migrate_schema
    database = Database(config)

    conn = sqlite3.connect(str(db_path))
    try:
        # 1. datasets a la PK composite (source_id, dataset_id)
        assert set(_dataset_pk(conn)) == {"source_id", "dataset_id"}

        # 2. files a la FK COMPOSITE vers datasets(source_id, dataset_id)
        fks = _files_fk_to_datasets(conn)
        assert ("source_id", "source_id") in fks
        assert ("dataset_id", "dataset_id") in fks
        # L'ancienne FK simple dataset_id→dataset_id seule ne doit plus
        # être la seule relation
        assert len(fks) == 2

        # 3. Données datasets préservées
        datasets = conn.execute(
            "SELECT dataset_id, source_id FROM datasets ORDER BY dataset_id"
        ).fetchall()
        assert datasets == [("DS-1", "src_a"), ("DS-2", "src_b")]

        # 4. Données files préservées ET source_id rempli par jointure
        files = conn.execute(
            "SELECT file_id, dataset_id, source_id FROM files ORDER BY file_id"
        ).fetchall()
        assert files == [("F-1", "DS-1", "src_a"), ("F-2", "DS-2", "src_b")]

        # 5. Index recréés
        indexes = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            )
        }
        assert "idx_datasets_source" in indexes
        assert "idx_files_dataset" in indexes
    finally:
        conn.close()

    # 6. Après migration, deux sources peuvent partager le même dataset_id
    database.register_dataset({
        "dataset_id": "DS-1", "source_id": "src_b", "domain_id": "02",
        "name": "DS-1 from B", "status": "downloaded",
    })
    with database.get_connection() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM datasets WHERE dataset_id = 'DS-1'"
        ).fetchone()[0]
    assert count == 2  # DS-1/src_a (ancien) + DS-1/src_b (nouveau)


def test_migrated_foreign_key_is_enforced(config, tmp_path):
    """Avec foreign_keys=ON, la FK composite migrée est réellement
    fonctionnelle : insertion valide acceptée, orpheline rejetée."""
    db_path = tmp_path / "test.db"
    _create_old_database(db_path)
    Database(config)  # déclenche la migration

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        # Insertion VALIDE : (src_a, DS-1) existe dans datasets
        conn.execute(
            "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
            "stored_path) VALUES ('F-3', 'DS-1', 'src_a', 'c.bin', '/tmp/c.bin')"
        )
        conn.commit()

        # Insertion ORPHELINE : (src_b, DS-1) n'existe PAS dans datasets
        # (DS-1 n'appartient qu'à src_a après migration)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
                "stored_path) VALUES ('F-4', 'DS-1', 'src_b', 'd.bin', '/tmp/d.bin')"
            )
        conn.rollback()
    finally:
        conn.close()


def test_new_database_declares_composite_fk(config, tmp_path):
    """Une NOUVELLE base déclare directement la FK composite."""
    Database(config)  # crée la base from scratch

    conn = sqlite3.connect(str(tmp_path / "test.db"))
    try:
        assert set(_dataset_pk(conn)) == {"source_id", "dataset_id"}
        fks = _files_fk_to_datasets(conn)
        assert ("source_id", "source_id") in fks
        assert ("dataset_id", "dataset_id") in fks
    finally:
        conn.close()


INTERMEDIATE_SCHEMA = """
CREATE TABLE sources (
    source_id TEXT PRIMARY KEY,
    domain_id TEXT,
    name TEXT,
    status TEXT,
    last_checked TEXT,
    retrieval_method TEXT,
    data_role TEXT,
    notes TEXT
);
-- Base INTERMÉDIAIRE : datasets a DÉJÀ la PK composite
CREATE TABLE datasets (
    dataset_id TEXT,
    source_id TEXT,
    domain_id TEXT,
    name TEXT,
    url TEXT,
    status TEXT,
    downloaded_at TEXT,
    file_path TEXT,
    file_size INTEGER,
    sha256 TEXT,
    license TEXT,
    PRIMARY KEY (source_id, dataset_id),
    FOREIGN KEY (source_id) REFERENCES sources(source_id)
);
-- files a la colonne source_id PRÉSENTE mais les lignes sont NULL,
-- et l'ANCIENNE FK simple (incohérente : dataset_id n'est plus unique)
CREATE TABLE files (
    file_id TEXT PRIMARY KEY,
    dataset_id TEXT,
    source_id TEXT,
    original_name TEXT,
    stored_path TEXT,
    file_size INTEGER,
    mime_type TEXT,
    sha256 TEXT,
    integrity_status TEXT,
    retrieved_at TEXT,
    FOREIGN KEY (dataset_id) REFERENCES datasets(dataset_id)
);
"""


def _create_intermediate_database(db_path: Path) -> None:
    """Crée la base intermédiaire : source_id présent mais NULL."""
    conn = sqlite3.connect(str(db_path))
    conn.executescript(INTERMEDIATE_SCHEMA)
    conn.execute(
        "INSERT INTO sources (source_id, domain_id, name, status) "
        "VALUES ('src_a', '01', 'Source A', 'available')"
    )
    conn.execute(
        "INSERT INTO sources (source_id, domain_id, name, status) "
        "VALUES ('src_b', '02', 'Source B', 'available')"
    )
    conn.execute(
        "INSERT INTO datasets (dataset_id, source_id, domain_id, name, status) "
        "VALUES ('DS-1', 'src_a', '01', 'Dataset A', 'downloaded')"
    )
    conn.execute(
        "INSERT INTO datasets (dataset_id, source_id, domain_id, name, status) "
        "VALUES ('DS-2', 'src_b', '02', 'Dataset B', 'downloaded')"
    )
    # Fichiers avec source_id NULL (laissés par l'ancienne migration)
    conn.execute(
        "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
        "stored_path) VALUES ('F-1', 'DS-1', NULL, 'a.bin', '/tmp/a.bin')"
    )
    conn.execute(
        "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
        "stored_path) VALUES ('F-2', 'DS-2', NULL, 'b.bin', '/tmp/b.bin')"
    )
    conn.commit()
    conn.close()


def test_migration_intermediate_backfills_null_source_id(config, tmp_path):
    """Scénario intermédiaire (revue) : datasets PK composite DÉJÀ en
    place, files.source_id PRÉSENT mais NULL, ancienne FK simple.
    La migration doit BACKFILLER source_id, pas seulement quand la
    colonne est absente."""
    db_path = tmp_path / "test.db"
    _create_intermediate_database(db_path)

    Database(config)  # déclenche la migration

    conn = sqlite3.connect(str(db_path))
    try:
        # 1. source_id backfillé depuis datasets
        files = conn.execute(
            "SELECT file_id, dataset_id, source_id FROM files ORDER BY file_id"
        ).fetchall()
        assert files == [("F-1", "DS-1", "src_a"), ("F-2", "DS-2", "src_b")]

        # 2. FK composite en place
        fks = _files_fk_to_datasets(conn)
        assert ("source_id", "source_id") in fks
        assert ("dataset_id", "dataset_id") in fks

        # 3. PRAGMA foreign_key_check : AUCUNE anomalie
        violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        assert violations == []
    finally:
        conn.close()

    # 4. FK composite FONCTIONNELLE avec foreign_keys=ON
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        conn.execute(
            "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
            "stored_path) VALUES ('F-3', 'DS-1', 'src_a', 'c.bin', '/tmp/c.bin')"
        )
        conn.commit()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
                "stored_path) VALUES ('F-4', 'DS-1', 'src_b', 'd.bin', '/tmp/d.bin')"
            )
        conn.rollback()
    finally:
        conn.close()


def test_backfill_ne_devine_pas_en_cas_d_ambiguite(config, tmp_path):
    """Si deux sources partagent le MÊME dataset_id, un fichier avec
    source_id NULL ne doit PAS être backfillé arbitrairement : la
    jointure serait ambiguë. La ligne reste NULL (honnêteté)."""
    db_path = tmp_path / "test.db"
    _create_intermediate_database(db_path)

    # Ajouter un SECOND dataset avec le MÊME dataset_id DS-1 mais une
    # autre source → la jointure sur DS-1 devient ambiguë
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "INSERT INTO datasets (dataset_id, source_id, domain_id, name, status) "
        "VALUES ('DS-1', 'src_b', '02', 'Dataset A bis', 'downloaded')"
    )
    conn.execute(
        "INSERT INTO files (file_id, dataset_id, source_id, original_name, "
        "stored_path) VALUES ('F-AMB', 'DS-1', NULL, 'amb.bin', '/tmp/amb.bin')"
    )
    conn.commit()
    conn.close()

    Database(config)  # migration

    conn = sqlite3.connect(str(db_path))
    try:
        # F-AMB ne doit PAS avoir été backfillé arbitrairement
        row = conn.execute(
            "SELECT source_id FROM files WHERE file_id = 'F-AMB'"
        ).fetchone()
        assert row[0] is None
        # Les fichiers non ambigus sont backfillés normalement
        row2 = conn.execute(
            "SELECT source_id FROM files WHERE file_id = 'F-2'"
        ).fetchone()
        assert row2[0] == "src_b"
    finally:
        conn.close()
