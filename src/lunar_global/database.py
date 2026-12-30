"""Gestion de la base de données SQLite locale."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Generator

from .configuration import Configuration


class Database:
    """Gestionnaire de base de données SQLite pour l'indexation locale."""

    def __init__(self, config: Configuration):
        self.config = config
        self.db_path = Path(config.settings.database_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        """Initialise les tables de la base de données."""
        with self.get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS sources (
                    source_id TEXT PRIMARY KEY,
                    domain_id TEXT,
                    name TEXT,
                    status TEXT,
                    last_checked TEXT,
                    retrieval_method TEXT,
                    data_role TEXT,
                    notes TEXT
                );

                CREATE TABLE IF NOT EXISTS datasets (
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
                    -- Point 8 de la revue : clé primaire COMPOSITE
                    -- (source_id, dataset_id) pour éviter les collisions
                    -- entre sources qui partagent le même identifiant.
                    PRIMARY KEY (source_id, dataset_id),
                    FOREIGN KEY (source_id) REFERENCES sources(source_id)
                );

                CREATE TABLE IF NOT EXISTS files (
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
                    -- Point 8 (revue migration) : la FK doit être COMPOSITE,
                    -- datasets(dataset_id) seul n'est plus une clé unique.
                    FOREIGN KEY (source_id, dataset_id)
                        REFERENCES datasets(source_id, dataset_id)
                );

                CREATE TABLE IF NOT EXISTS parameters (
                    parameter_id TEXT PRIMARY KEY,
                    domain_id TEXT,
                    name TEXT,
                    quantity TEXT,
                    original_unit TEXT,
                    normalized_unit TEXT,
                    data_type TEXT,
                    source_ids TEXT,
                    extracted_at TEXT
                );

                CREATE TABLE IF NOT EXISTS checkpoints (
                    checkpoint_id TEXT PRIMARY KEY,
                    step_name TEXT,
                    status TEXT,
                    created_at TEXT,
                    completed_at TEXT,
                    error_message TEXT,
                    metadata TEXT
                );

                CREATE TABLE IF NOT EXISTS collection_log (
                    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    level TEXT,
                    source_id TEXT,
                    message TEXT,
                    details TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_datasets_source ON datasets(source_id);
                CREATE INDEX IF NOT EXISTS idx_datasets_domain ON datasets(domain_id);
                CREATE INDEX IF NOT EXISTS idx_files_dataset ON files(dataset_id);
                CREATE INDEX IF NOT EXISTS idx_checkpoints_step ON checkpoints(step_name);
                CREATE INDEX IF NOT EXISTS idx_log_timestamp ON collection_log(timestamp);
            """)
            conn.commit()
            self._migrate_schema(conn)

    def _migrate_schema(self, conn: sqlite3.Connection) -> None:
        """Migre les schémas existants de manière COHÉRENTE (point 8).

        - datasets : si l'ancienne PK était dataset_id seul, recrée la
          table avec PRIMARY KEY (source_id, dataset_id)
        - files : recrée la table avec la FK COMPOSITE
          FOREIGN KEY (source_id, dataset_id) REFERENCES datasets(...)
          et la colonne source_id si absente

        Les DEUX tables sont migrées ensemble : recréer datasets invalide
        les FK de files (SQLite met à jour les références lors d'un
        RENAME), donc files est toujours recréée dans la même migration.
        """
        # --- Détection de l'état actuel ---
        dataset_pk = [
            row["name"] for row in conn.execute("PRAGMA table_info(datasets)")
            if row["pk"]
        ]
        needs_dataset_migration = dataset_pk == ["dataset_id"]

        file_cols = [
            row["name"] for row in conn.execute("PRAGMA table_info(files)")
        ]
        # Colonnes locales de files qui forment la FK vers datasets
        fk_local_cols = {
            fk["from"]
            for fk in conn.execute("PRAGMA foreign_key_list(files)")
            if fk["table"] == "datasets"
        }
        needs_file_migration = (
            "source_id" not in file_cols
            or fk_local_cols != {"source_id", "dataset_id"}
        )

        # Recréer datasets invalide les FK de files (RENAME met à jour
        # les références vers datasets_old) : files doit alors être
        # recréée dans la même migration.
        if needs_dataset_migration:
            needs_file_migration = True

        # --- Étape 0 : backfill files.source_id (TOUJOURS exécuté,
        # idempotent) ---
        # Une base passée par une migration antérieure peut avoir la
        # colonne source_id DÉJÀ PRÉSENTE mais remplie de NULL. Le
        # backfill cible donc les lignes NULL/vide, PAS seulement les
        # bases sans colonne. Il ne met à jour que les fichiers dont le
        # dataset_id correspond à EXACTEMENT UN dataset : en cas de
        # doublon (PK composite avec mêmes dataset_id entre sources),
        # on NE DEVINE PAS — la ligne reste NULL et sera signalée.
        # Exécuté AVANT toute reconstruction, tant que les associations
        # dataset_id → source_id sont encore lisibles dans datasets.
        file_cols_now = [
            row["name"] for row in conn.execute("PRAGMA table_info(files)")
        ]
        if "source_id" not in file_cols_now:
            conn.execute("ALTER TABLE files ADD COLUMN source_id TEXT")
        conn.execute("""
            UPDATE files SET source_id = (
                SELECT d.source_id FROM datasets d
                WHERE d.dataset_id = files.dataset_id
            )
            WHERE (files.source_id IS NULL OR files.source_id = '')
              AND (SELECT COUNT(*) FROM datasets d
                   WHERE d.dataset_id = files.dataset_id) = 1
        """)
        conn.commit()

        if not needs_dataset_migration and not needs_file_migration:
            return

        conn.commit()
        conn.execute("PRAGMA foreign_keys=off")

        # --- Étape 2 : recréer datasets avec la PK composite ---
        if needs_dataset_migration:
            conn.executescript("""
                ALTER TABLE datasets RENAME TO datasets_old;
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
                INSERT INTO datasets
                    (dataset_id, source_id, domain_id, name, url, status,
                     downloaded_at, file_path, file_size, sha256, license)
                SELECT dataset_id, source_id, domain_id, name, url, status,
                       downloaded_at, file_path, file_size, sha256, license
                FROM datasets_old;
                DROP TABLE datasets_old;
            """)

        # --- Étape 3 : recréer files avec la FK composite ---
        # (la colonne source_id a déjà été garantie et backfillée à l'étape 0)
        if needs_file_migration:
            conn.executescript("""
                ALTER TABLE files RENAME TO files_old;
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
                    FOREIGN KEY (source_id, dataset_id)
                        REFERENCES datasets(source_id, dataset_id)
                );
                INSERT INTO files
                    (file_id, dataset_id, source_id, original_name,
                     stored_path, file_size, mime_type, sha256,
                     integrity_status, retrieved_at)
                SELECT file_id, dataset_id, source_id, original_name,
                       stored_path, file_size, mime_type, sha256,
                       integrity_status, retrieved_at
                FROM files_old;
                DROP TABLE files_old;
            """)

        # --- Étape 4 : recréer les index perdus lors des RENAME/DROP ---
        conn.executescript("""
            CREATE INDEX IF NOT EXISTS idx_datasets_source ON datasets(source_id);
            CREATE INDEX IF NOT EXISTS idx_datasets_domain ON datasets(domain_id);
            CREATE INDEX IF NOT EXISTS idx_files_dataset ON files(dataset_id);
        """)

        conn.execute("PRAGMA foreign_keys=on")
        conn.commit()

    @contextmanager
    def get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """Contexte de gestion pour une connexion SQLite."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def register_source(self, source_data: dict[str, Any]) -> None:
        """Enregistre ou met à jour une source."""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO sources
                (source_id, domain_id, name, status, last_checked, retrieval_method, data_role, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                source_data.get("source_id"),
                source_data.get("domain_id"),
                source_data.get("name"),
                source_data.get("status"),
                datetime.utcnow().isoformat(),
                source_data.get("retrieval_method"),
                source_data.get("data_role"),
                source_data.get("notes"),
            ))
            conn.commit()

    def register_dataset(self, dataset_data: dict[str, Any]) -> None:
        """Enregistre ou met à jour un dataset."""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO datasets
                (dataset_id, source_id, domain_id, name, url, status, downloaded_at, file_path, file_size, sha256, license)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                dataset_data.get("dataset_id"),
                dataset_data.get("source_id"),
                dataset_data.get("domain_id"),
                dataset_data.get("name"),
                dataset_data.get("url"),
                dataset_data.get("status", "identified"),
                datetime.utcnow().isoformat(),
                dataset_data.get("file_path"),
                dataset_data.get("file_size"),
                dataset_data.get("sha256"),
                dataset_data.get("license"),
            ))
            conn.commit()

    def register_file(self, file_data: dict[str, Any]) -> None:
        """Enregistre ou met à jour un fichier.

        Point 8 de la revue : le file_id est suffixé avec dataset_id et
        source_id lorsqu'ils sont fournis, pour garantir l'unicité même
        quand deux sources partagent le même identifiant de dataset ou
        le même contenu de fichier.
        """
        file_id = file_data.get("file_id")
        dataset_id = file_data.get("dataset_id")
        source_id = file_data.get("source_id")
        if source_id and dataset_id:
            file_id = f"{file_id}__{dataset_id}__{source_id}"

        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO files
                (file_id, dataset_id, source_id, original_name, stored_path, file_size, mime_type, sha256, integrity_status, retrieved_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                file_id,
                dataset_id,
                source_id,
                file_data.get("original_name"),
                file_data.get("stored_path"),
                file_data.get("file_size"),
                file_data.get("mime_type"),
                file_data.get("sha256"),
                file_data.get("integrity_status", "pending"),
                datetime.utcnow().isoformat(),
            ))
            conn.commit()

    def register_parameter(self, param_data: dict[str, Any]) -> None:
        """Enregistre un paramètre extrait."""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO parameters
                (parameter_id, domain_id, name, quantity, original_unit, normalized_unit, data_type, source_ids, extracted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                param_data.get("parameter_id"),
                param_data.get("domain_id"),
                param_data.get("name"),
                param_data.get("quantity"),
                param_data.get("original_unit"),
                param_data.get("normalized_unit"),
                param_data.get("data_type"),
                param_data.get("source_ids"),
                datetime.utcnow().isoformat(),
            ))
            conn.commit()

    def create_checkpoint(self, checkpoint_id: str, step_name: str, metadata: dict[str, Any] | None = None) -> None:
        """Crée un checkpoint d'exécution."""
        import json
        with self.get_connection() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO checkpoints
                (checkpoint_id, step_name, status, created_at, metadata)
                VALUES (?, ?, ?, ?, ?)
            """, (
                checkpoint_id,
                step_name,
                "in_progress",
                datetime.utcnow().isoformat(),
                json.dumps(metadata or {}),
            ))
            conn.commit()

    def complete_checkpoint(self, checkpoint_id: str, error_message: str | None = None) -> None:
        """Marque un checkpoint comme terminé."""
        with self.get_connection() as conn:
            if error_message:
                conn.execute("""
                    UPDATE checkpoints SET status = ?, completed_at = ?, error_message = ?
                    WHERE checkpoint_id = ?
                """, ("error", datetime.utcnow().isoformat(), error_message, checkpoint_id))
            else:
                conn.execute("""
                    UPDATE checkpoints SET status = ?, completed_at = ?
                    WHERE checkpoint_id = ?
                """, ("completed", datetime.utcnow().isoformat(), checkpoint_id))
            conn.commit()

    def log(self, level: str, message: str, source_id: str | None = None, details: str | None = None) -> None:
        """Ajoute une entrée au journal de collecte."""
        with self.get_connection() as conn:
            conn.execute("""
                INSERT INTO collection_log (timestamp, level, source_id, message, details)
                VALUES (?, ?, ?, ?, ?)
            """, (
                datetime.utcnow().isoformat(),
                level,
                source_id,
                message,
                details,
            ))
            conn.commit()

    def get_sources_by_status(self, status: str) -> list[dict[str, Any]]:
        """Récupère les sources par statut."""
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM sources WHERE status = ?", (status,))
            return [dict(row) for row in cursor.fetchall()]

    def get_sources_with_collection_state(self) -> list[dict[str, Any]]:
        """Récupère les sources avec leur last_checked et leur nombre de
        datasets, pour l'actualisation incrémentale (commande `update`)."""
        with self.get_connection() as conn:
            cursor = conn.execute("""
                SELECT s.source_id, s.domain_id, s.status, s.last_checked,
                       COUNT(d.dataset_id) as dataset_count
                FROM sources s
                LEFT JOIN datasets d ON d.source_id = s.source_id
                GROUP BY s.source_id
            """)
            return [dict(row) for row in cursor.fetchall()]

    def get_datasets_by_domain(self, domain_id: str) -> list[dict[str, Any]]:
        """Récupère les datasets d'un domaine."""
        with self.get_connection() as conn:
            cursor = conn.execute("SELECT * FROM datasets WHERE domain_id = ?", (domain_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_dataset_record(self, source_id: str, dataset_id: str) -> dict[str, Any] | None:
        """Récupère un dataset avec sa source pour la reprise incrémentale."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM datasets WHERE source_id = ? AND dataset_id = ?",
                (source_id, dataset_id),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_files_by_dataset(self, source_id: str, dataset_id: str) -> list[dict[str, Any]]:
        """Liste les fichiers d'un dataset précis, sans collision d'identifiant."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT * FROM files WHERE source_id = ? AND dataset_id = ?",
                (source_id, dataset_id),
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_files_by_domain(self, domain_id: str) -> list[dict[str, Any]]:
        """Liste tous les fichiers des datasets d'un domaine, y compris les multi-fichiers."""
        with self.get_connection() as conn:
            cursor = conn.execute(
                """SELECT f.* FROM files f
                   JOIN datasets d
                     ON d.source_id = f.source_id AND d.dataset_id = f.dataset_id
                   WHERE d.domain_id = ?""",
                (domain_id,),
            )
            return [dict(row) for row in cursor.fetchall()]

    def get_all_file_paths(self) -> list[str]:
        """Liste tous les stored_path des fichiers enregistrés (point 8).

        Utilisé par validate() pour comparer les chemins SQLite
        avec les fichiers réellement présents sur disque.
        """
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT stored_path FROM files WHERE stored_path IS NOT NULL "
                "AND stored_path != ''"
            )
            return [row["stored_path"] for row in cursor.fetchall()]

    def get_statistics(self) -> dict[str, Any]:
        """Récupère les statistiques globales."""
        with self.get_connection() as conn:
            stats = {}
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM sources")
            stats["total_sources"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM sources WHERE status = 'available'")
            stats["available_sources"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM sources WHERE status = 'authentication_required'")
            stats["auth_required_sources"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM sources WHERE status = 'catalog_only'")
            stats["catalog_only_sources"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM datasets")
            stats["total_datasets"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM datasets WHERE status = 'downloaded'")
            stats["downloaded_datasets"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM files")
            stats["total_files"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT SUM(file_size) as total FROM files")
            result = cursor.fetchone()["total"]
            stats["total_size_bytes"] = result if result else 0
            
            cursor = conn.execute("SELECT COUNT(DISTINCT domain_id) as count FROM datasets")
            stats["domains_represented"] = cursor.fetchone()["count"]
            
            cursor = conn.execute("SELECT COUNT(*) as count FROM parameters")
            stats["total_parameters"] = cursor.fetchone()["count"]

            return stats

    def get_domain_coverage(self) -> list[dict[str, Any]]:
        """Couverture réelle par domaine : sources, datasets, fichiers,
        paramètres enregistrés en base."""
        coverage = []
        with self.get_connection() as conn:
            cursor = conn.execute(
                "SELECT domain_id, COUNT(*) as n FROM sources GROUP BY domain_id"
            )
            sources_by_domain = {r["domain_id"]: r["n"] for r in cursor.fetchall()}
            cursor = conn.execute(
                "SELECT domain_id, COUNT(*) as n, "
                "SUM(CASE WHEN status = 'downloaded' THEN 1 ELSE 0 END) as downloaded "
                "FROM datasets GROUP BY domain_id"
            )
            datasets_by_domain = {
                r["domain_id"]: {"total": r["n"], "downloaded": r["downloaded"] or 0}
                for r in cursor.fetchall()
            }
            cursor = conn.execute(
                "SELECT domain_id, COUNT(*) as n FROM parameters GROUP BY domain_id"
            )
            params_by_domain = {r["domain_id"]: r["n"] for r in cursor.fetchall()}

        all_domain_ids = set(sources_by_domain) | set(datasets_by_domain) | set(params_by_domain)
        for domain_id in sorted(all_domain_ids):
            ds = datasets_by_domain.get(domain_id, {"total": 0, "downloaded": 0})
            coverage.append({
                "domain_id": domain_id,
                "sources_registered": sources_by_domain.get(domain_id, 0),
                "datasets_total": ds["total"],
                "datasets_downloaded": ds["downloaded"],
                "parameters_registered": params_by_domain.get(domain_id, 0),
            })
        return coverage
