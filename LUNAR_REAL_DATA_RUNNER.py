#!/usr/bin/env python3
"""Acquisition contrôlée des cibles publiques du catalogue LUNAR."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import inspect
import json
import mimetypes
import re
import shutil
import sys
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from lunar_global.configuration import Configuration
from lunar_global.database import Database
from lunar_global.orchestrator import Orchestrator
from lunar_global.roadmap import (
    build_source_capability_matrix,
    normalize_evidence,
    utc_now,
    validate_inputs,
)

CATALOG = ROOT / "LUNAR_REAL_DATA_ACQUISITION_CATALOG.json"
MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024
MAX_EXPANDED_BYTES = 5 * 1024 * 1024 * 1024
TIMEOUT = httpx.Timeout(180.0, connect=30.0)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")[:80] or "dataset"


def dump(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


def portable_path(value: str | None, root: Path) -> str | None:
    if not value:
        return value
    path = Path(value)
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return value


def _safe_destination(root: Path, member_name: str) -> Path:
    if not member_name or member_name.startswith(("/", "\\")):
        raise ValueError(f"Unsafe archive member: {member_name}")
    destination = (root / member_name).resolve()
    if root.resolve() not in destination.parents and destination != root.resolve():
        raise ValueError(f"Unsafe archive member: {member_name}")
    if destination.exists() and destination.is_symlink():
        raise ValueError(f"Symlink archive member: {member_name}")
    return destination


def extract_zip_safely(archive: Path, dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    result: list[Path] = []
    total = 0
    with zipfile.ZipFile(archive) as zip_file:
        for member in zip_file.infolist():
            if member.is_dir():
                continue
            mode = (member.external_attr >> 16) & 0o170000
            if mode == 0o120000 or (mode and mode != 0o100000):
                raise ValueError(f"Special archive member: {member.filename}")
            output = _safe_destination(dest, member.filename)
            total += member.file_size
            if total > MAX_EXPANDED_BYTES:
                raise ValueError("Expanded archive exceeds safety limit")
            output.parent.mkdir(parents=True, exist_ok=True)
            with zip_file.open(member) as source, output.open("wb") as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
            result.append(output)
    return result


def extract_tar_safely(archive: Path, dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    result: list[Path] = []
    total = 0
    with tarfile.open(archive, "r:*") as tar_file:
        for member in tar_file.getmembers():
            if not member.isfile():
                if member.isdir():
                    continue
                raise ValueError(f"Special tar member: {member.name}")
            output = _safe_destination(dest, member.name)
            total += member.size
            if total > MAX_EXPANDED_BYTES:
                raise ValueError("Expanded archive exceeds safety limit")
            output.parent.mkdir(parents=True, exist_ok=True)
            source = tar_file.extractfile(member)
            if source is None:
                raise ValueError(f"Unreadable tar member: {member.name}")
            with source, output.open("wb") as target:
                shutil.copyfileobj(source, target, 1024 * 1024)
            result.append(output)
    return result


def extract_gzip_safely(archive: Path, dest: Path) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    normalized_name = archive.name[:-5] if archive.name.endswith(".part") else archive.name
    output = dest / Path(normalized_name).with_suffix("").name
    total = 0
    with gzip.open(archive, "rb") as source, output.open("wb") as target:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            total += len(chunk)
            if total > MAX_EXPANDED_BYTES:
                raise ValueError("Expanded gzip exceeds safety limit")
            target.write(chunk)
    return [output]


def resolve_db_source(config, db, source_id, domain_id, name, landing_url):
    configured = next(
        (
            source for source in config.sources
            if source.source_id == source_id and str(source.domain_id).zfill(2) == domain_id
        ),
        None,
    )
    db_source_id = source_id
    if configured:
        record = configured.model_dump()
    else:
        db_source_id = f"{source_id}_d{domain_id}"
        record = {
            "source_id": db_source_id,
            "domain_id": domain_id,
            "name": name or source_id,
            "status": "available",
            "retrieval_method": "direct_download",
            "data_role": "both",
            "notes": f"Curated official data target. Landing page: {landing_url}",
        }
    db.register_source(record)
    return db_source_id, record


def register_success(config, db, target, row):
    domain_id = str(target["domain_id"]).zfill(2)
    source_id, source_record = resolve_db_source(
        config, db, target["source_id"], domain_id, target.get("dataset"), target.get("landing_url")
    )
    dataset_id = slug(target["dataset"])
    archive = Path(row["path"])
    db.register_dataset({
        "dataset_id": dataset_id,
        "source_id": source_id,
        "domain_id": domain_id,
        "name": target["dataset"],
        "url": row.get("final_url") or target["url"],
        "status": "downloaded",
        "file_path": str(archive),
        "file_size": archive.stat().st_size,
        "sha256": row["sha256"],
        "license": source_record.get("license"),
    })
    for index, item in enumerate(row["files"]):
        file_path = Path(item["path"])
        db.register_file({
            "file_id": f"{dataset_id}_{index}_{file_path.name}",
            "dataset_id": dataset_id,
            "source_id": source_id,
            "original_name": file_path.name,
            "stored_path": str(file_path),
            "file_size": file_path.stat().st_size,
            "mime_type": mimetypes.guess_type(file_path.name)[0],
            "sha256": item["sha256"],
            "integrity_status": "sha256_recorded_reference_unknown",
        })
    manifest = {
        "domain_id": domain_id,
        "source_id": source_id,
        "dataset_id": dataset_id,
        "name": target["dataset"],
        "requested_url": target["url"],
        "final_url": row.get("final_url"),
        "landing_url": target.get("landing_url"),
        "retrieved_at": row.get("retrieved_at") or utc_now(),
        "http_status": row.get("http_status"),
        "content_type": row.get("content_type"),
        "size_bytes": archive.stat().st_size,
        "sha256": row["sha256"],
        "reference_checksum": "unknown",
        "integrity_status": "sha256_recorded_reference_unknown",
        "license": source_record.get("license"),
        "evidence_type": normalize_evidence(target.get("evidence")),
        "catalog_evidence": target.get("evidence"),
        "access": target.get("access"),
        "fit": target.get("fit"),
        "files": [
            {
                "name": Path(item["path"]).name,
                "role": item["role"],
                "size_bytes": item["size_bytes"],
                "sha256": item["sha256"],
            }
            for item in row["files"]
        ],
    }
    dump(
        Path(config.settings.metadata_dir) / domain_id / source_id / dataset_id / "manifest.json",
        manifest,
    )


def _response_is_unexpected_html(response: httpx.Response, url: str) -> bool:
    content_type = response.headers.get("content-type", "").lower()
    suffix = Path(urlparse(url).path).suffix.lower()
    return "text/html" in content_type and suffix not in {".html", ".htm"}


def acquire(client, target, raw_root, allow_large, force_refresh=False, expected_sha256=None, expected_size=None):
    domain_id = str(target["domain_id"]).zfill(2)
    base = {
        "domain_id": domain_id,
        "source_id": target["source_id"],
        "dataset": target["dataset"],
        "requested_url": target.get("url"),
        "landing_url": target.get("landing_url"),
        "access": target.get("access"),
        "evidence": target.get("evidence"),
        "evidence_type": normalize_evidence(target.get("evidence")),
        "fit": target.get("fit"),
        "attempted_at": utc_now(),
    }
    if target.get("access") not in {"public_download", "public_api"}:
        return {**base, "status": "not_attempted", "reason": "Dedicated API query, key, or manual resolution required."}
    if target.get("large") and not allow_large:
        return {**base, "status": "skipped_large", "reason": "Re-run with --allow-large after checking disk capacity."}
    url = target.get("url") or ""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        return {**base, "status": "blocked_invalid_url", "reason": "Only explicit HTTPS endpoints are allowed."}
    if parsed.path.endswith("/"):
        return {**base, "status": "not_attempted", "reason": "Directory or landing page, not a direct file endpoint."}

    dataset_id = slug(target["dataset"])
    source_id = slug(target["source_id"])
    folder = raw_root / domain_id / source_id / dataset_id
    folder.mkdir(parents=True, exist_ok=True)
    filename = Path(parsed.path).name or f"{dataset_id}.data"
    destination = folder / filename.replace("%20", "_")
    if destination.is_file() and destination.stat().st_size and not force_refresh:
        digest = sha256(destination)
        size = destination.stat().st_size
        if expected_sha256 and expected_size is not None and digest.lower() == expected_sha256.lower() and size == expected_size:
            return {
                **base,
                "status": "already_present",
                "path": str(destination),
                "sha256": digest,
                "reference_checksum": expected_sha256,
                "integrity_status": "recorded_hash_compared",
                "files": [{"path": str(destination), "sha256": digest, "size_bytes": size, "role": "original_download"}],
                "size_bytes": size,
            }

    temporary = destination.with_suffix(destination.suffix + ".part")
    extracting = folder / ".extracting"
    shutil.rmtree(extracting, ignore_errors=True)
    try:
        with client.stream("GET", url, follow_redirects=True) as response:
            response.raise_for_status()
            if _response_is_unexpected_html(response, url):
                raise ValueError("HTTP 200 returned HTML instead of the expected dataset")
            length = int(response.headers.get("content-length", "0") or 0)
            if length > MAX_DOWNLOAD_BYTES:
                raise ValueError(f"Download over {MAX_DOWNLOAD_BYTES} bytes")
            total = 0
            with temporary.open("wb") as stream:
                for part in response.iter_bytes(1024 * 1024):
                    total += len(part)
                    if total > MAX_DOWNLOAD_BYTES:
                        raise ValueError(f"Stream over {MAX_DOWNLOAD_BYTES} bytes")
                    stream.write(part)
            http_status = response.status_code
            content_type = response.headers.get("content-type")
            final_url = str(response.url)
        if temporary.stat().st_size == 0:
            raise ValueError("Empty download")
        if destination.suffix.lower() == ".json" or target.get("access") == "public_api":
            json.loads(temporary.read_text(encoding="utf-8"))

        extracted_pending: list[tuple[Path, Path, str]] = []
        if zipfile.is_zipfile(temporary):
            extracted_pending = [
                (path, extracting / path.relative_to(extracting), sha256(path))
                for path in extract_zip_safely(temporary, extracting)
            ]
        elif tarfile.is_tarfile(temporary):
            extracted_pending = [
                (path, extracting / path.relative_to(extracting), sha256(path))
                for path in extract_tar_safely(temporary, extracting)
            ]
        elif destination.suffix.lower() == ".gz":
            extracted_pending = [
                (path, extracting / path.relative_to(extracting), sha256(path))
                for path in extract_gzip_safely(temporary, extracting)
            ]

        original_hash = sha256(temporary)
        temporary.replace(destination)
        final_extracted: list[Path] = []
        if extracted_pending:
            shutil.rmtree(folder / "extracted", ignore_errors=True)
            extracting.replace(folder / "extracted")
            final_extracted = [folder / "extracted" / path.relative_to(extracting) for path, _, _ in extracted_pending]
        files = [{
            "path": str(destination),
            "sha256": original_hash,
            "size_bytes": destination.stat().st_size,
            "role": "original_download",
        }]
        for (_, _, digest), path in zip(extracted_pending, final_extracted):
            files.append({"path": str(path), "sha256": digest, "size_bytes": path.stat().st_size, "role": "unpacked_archive_member"})
        return {
            **base,
            "status": "downloaded",
            "http_status": http_status,
            "content_type": content_type,
            "final_url": final_url,
            "retrieved_at": utc_now(),
            "path": str(destination),
            "sha256": original_hash,
            "reference_checksum": "unknown",
            "integrity_status": "sha256_recorded_reference_unknown",
            "size_bytes": destination.stat().st_size,
            "files": files,
            "extracted_files": len(final_extracted),
        }
    except Exception as exc:
        temporary.unlink(missing_ok=True)
        shutil.rmtree(extracting, ignore_errors=True)
        return {**base, "status": "failed", "error": str(exc)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=["sample", "standard", "full"], default="full")
    parser.add_argument("--domains", nargs="*", help="IDs 01..30; default all")
    parser.add_argument("--allow-large", action="store_true")
    parser.add_argument("--force-refresh", action="store_true")
    parser.add_argument("--run-engine-collect", action="store_true")
    parser.add_argument("--skip-prepare", action="store_true")
    parser.add_argument("--skip-package", action="store_true")
    args = parser.parse_args()

    validation = validate_inputs(ROOT)
    if not validation["valid"]:
        raise SystemExit(json.dumps(validation, ensure_ascii=False))
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    selected = {str(value).zfill(2) for value in (args.domains or [domain["id"] for domain in catalog["domains"]])}
    targets = [target for target in catalog["verified_public_acquisition_targets"] if target["domain_id"] in selected]
    if args.profile == "sample":
        targets = [target for target in targets if target.get("priority") == "P0" and not target.get("large")]
    elif args.profile == "standard":
        targets = [target for target in targets if target.get("priority") in {"P0", "P1"} and not target.get("large")]

    config = Configuration(config_dir=ROOT / "config")
    db = Database(config)
    raw_root = Path(config.settings.raw_dir).resolve()
    rows = []
    with httpx.Client(timeout=TIMEOUT, headers={"User-Agent": "LUNAR-GLOBAL/1.0 research-data-engine"}) as client:
        for target in targets:
            dataset_id = slug(target["dataset"])
            domain_id = str(target["domain_id"]).zfill(2)
            with db.get_connection() as connection:
                previous = connection.execute(
                    "SELECT sha256, file_size FROM datasets WHERE source_id IN (?, ?) AND dataset_id = ?",
                    (target["source_id"], f"{target['source_id']}_d{domain_id}", dataset_id),
                ).fetchone()
            row = acquire(
                client, target, raw_root, args.allow_large, args.force_refresh,
                expected_sha256=previous["sha256"] if previous else None,
                expected_size=previous["file_size"] if previous else None,
            )
            rows.append(row)
            if row.get("status") in {"downloaded", "already_present"}:
                register_success(config, db, target, row)

    for row in rows:
        row["path"] = portable_path(row.get("path"), ROOT)
        for file_item in row.get("files", []):
            file_item["path"] = portable_path(file_item.get("path"), ROOT)

    previous_report = {}
    report_path = ROOT / "reports" / "direct_data_acquisition.json"
    if report_path.exists():
        try:
            previous_report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous_report = {}
    previous_rows = [
        row for row in previous_report.get("downloads", [])
        if str(row.get("domain_id", "")).zfill(2) not in selected
    ]
    for row in previous_rows:
        row["path"] = portable_path(row.get("path"), ROOT)
        for file_item in row.get("files", []):
            file_item["path"] = portable_path(file_item.get("path"), ROOT)
    report_rows = previous_rows + rows
    report = {
        "started_at": utc_now(),
        "profile": args.profile,
        "domains": sorted(selected),
        "downloads": report_rows,
        "downloaded": sum(row["status"] in {"downloaded", "already_present"} for row in report_rows),
        "not_downloaded": sum(row["status"] not in {"downloaded", "already_present"} for row in report_rows),
        "bytes_downloaded": sum(row.get("size_bytes", 0) for row in report_rows if row["status"] == "downloaded"),
        "sha256_recorded": sum(bool(row.get("sha256")) for row in report_rows),
        "reference_checksums_verified": 0,
        "note": "Only explicit public endpoints are attempted. A calculated SHA-256 is not a source-verified checksum.",
    }
    dump(ROOT / "reports" / "direct_data_acquisition.json", report)
    build_source_capability_matrix(ROOT, ROOT / "reports" / "source_capability_matrix.csv")

    orchestrator = Orchestrator(config_dir=ROOT / "config")
    engine = {}
    if args.run_engine_collect:
        for domain_id in sorted(selected):
            try:
                parameters = inspect.signature(orchestrator.collect).parameters
                kwargs = {"profile": args.profile, "domain_ids": [domain_id]}
                if "force_refresh" in parameters:
                    kwargs["force_refresh"] = args.force_refresh
                engine[domain_id] = orchestrator.collect(**kwargs)
            except Exception as exc:
                engine[domain_id] = {"status": "failed", "error": str(exc)}
    if not args.skip_prepare:
        try:
            report["prepare"] = orchestrator.prepare()
        except Exception as exc:
            report["prepare"] = {"status": "failed", "error": str(exc)}
    try:
        report["validate"] = orchestrator.validate()
    except Exception as exc:
        report["validate"] = {"status": "failed", "error": str(exc)}
    if not args.skip_package:
        try:
            report["package"] = orchestrator.package()
        except Exception as exc:
            report["package"] = {"status": "failed", "error": str(exc)}
    report["engine_collection"] = engine
    report["completed_at"] = utc_now()
    dump(ROOT / "reports" / "direct_data_acquisition.json", report)
    print(json.dumps({
        "report": "reports/direct_data_acquisition.json",
        "downloaded": report["downloaded"],
        "not_downloaded": report["not_downloaded"],
        "package_status": report.get("package", {}).get("status"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
