"""Lecture prudente de métadonnées scientifiques et temporelles."""

from __future__ import annotations

import gzip
import importlib
import shlex
from pathlib import Path
from typing import Any

import pandas as pd


def _text_lines(path: Path) -> list[str]:
    if path.suffix.lower() == ".gz":
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as stream:
            return stream.readlines()
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _pdb_metadata(path: Path) -> dict[str, Any]:
    lines = _text_lines(path)
    sequences: dict[str, list[str]] = {}
    resolution = None
    method = None
    accession = path.name.split(".")[0]
    for line in lines:
        record = line[:6].strip()
        if record == "HEADER":
            accession = line[62:66].strip() or accession
        elif record == "EXPDTA":
            method = line[10:].strip() or method
        elif record == "REMARK" and "RESOLUTION" in line:
            fields = line.split()
            for index, field in enumerate(fields):
                if field == "RESOLUTION." and index + 1 < len(fields):
                    resolution = fields[index + 1]
        elif record == "SEQRES":
            chain = line[11:12].strip()
            sequences.setdefault(chain, []).append(line[19:].strip())
    return {
        "format": "pdb",
        "accession": accession,
        "method": method,
        "resolution": resolution,
        "chains": sorted(sequences),
        "sequences": {chain: "".join(parts) for chain, parts in sequences.items()},
    }


def _mmcif_loop_rows(lines: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    index = 0
    while index < len(lines):
        if lines[index].strip() != "loop_":
            index += 1
            continue
        index += 1
        headers: list[str] = []
        while index < len(lines) and lines[index].strip().startswith("_"):
            headers.append(lines[index].strip().split(None, 1)[0].lower())
            index += 1
        if not headers:
            continue
        tokens: list[str] = []
        while index < len(lines):
            stripped = lines[index].strip()
            if not stripped or stripped == "#" or stripped == "loop_" or stripped.startswith("_"):
                break
            if stripped.startswith(";"):
                value: list[str] = []
                first = stripped[1:]
                if first:
                    value.append(first)
                index += 1
                while index < len(lines) and lines[index].strip() != ";":
                    value.append(lines[index])
                    index += 1
                tokens.append("\n".join(value))
                index += 1
                continue
            tokens.extend(shlex.split(lines[index]))
            index += 1
        for start in range(0, len(tokens) - len(headers) + 1, len(headers)):
            rows.append(dict(zip(headers, tokens[start:start + len(headers)])))
    return rows


def _mmcif_metadata(path: Path) -> dict[str, Any]:
    values: dict[str, str] = {}
    sequences: dict[str, list[str]] = {}
    lines = _text_lines(path)
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("_"):
            continue
        parts = stripped.split(None, 1)
        if len(parts) != 2:
            continue
        key, value = parts
        values[key.lower()] = value.strip("'\"")
    for row in _mmcif_loop_rows(lines):
        if "_entity_poly.pdbx_strand_id" not in row:
            continue
        sequence = row.get("_entity_poly.pdbx_seq_one_letter_code_can") or row.get("_entity_poly.pdbx_seq_one_letter_code") or ""
        sequence = "".join(sequence.split())
        if not sequence or sequence == "?":
            continue
        for chain in row["_entity_poly.pdbx_strand_id"].split(","):
            chain = chain.strip()
            if chain:
                sequences[chain] = [sequence]
    return {
        "format": "mmcif",
        "accession": values.get("_entry.id"),
        "method": values.get("_exptl.method"),
        "resolution": values.get("_reflns.d_resolution_high") or values.get("_refine.ls_d_res_high"),
        "chains": sorted(sequences),
        "sequences": {chain: "".join(parts) for chain, parts in sequences.items()},
        "attributes": values,
    }


def _fasta_metadata(path: Path) -> dict[str, Any]:
    records = []
    header = None
    sequence: list[str] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith(">"):
            if header is not None:
                records.append({"id": header.split()[0][1:], "description": header[1:], "sequence": "".join(sequence)})
            header = line
            sequence = []
        elif header is not None:
            sequence.append(line.strip())
    if header is not None:
        records.append({"id": header.split()[0][1:], "description": header[1:], "sequence": "".join(sequence)})
    for record in records:
        record["length"] = len(record["sequence"])
    return {"format": "fasta", "records": records}


def _genbank_metadata(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="replace")
    def field(name: str) -> str | None:
        for line in text.splitlines():
            if line.startswith(name):
                return line[len(name):].strip()
        return None
    sequence = "".join(
        line.strip() for line in text.splitlines()
        if line and line[0] in "0123456789" and "ORIGIN" in text
    )
    origin = text.find("ORIGIN")
    if origin >= 0:
        sequence = "".join(
            "".join(character for character in line if character.isalpha())
            for line in text[origin + len("ORIGIN"):].splitlines()
            if not line.startswith("//")
        ).lower()
    return {
        "format": "genbank",
        "locus": field("LOCUS"),
        "accession": field("ACCESSION"),
        "version": field("VERSION"),
        "definition": field("DEFINITION"),
        "organism": field("  ORGANISM"),
        "sequence_length": len(sequence) if sequence else None,
    }


def _temporal_metadata(path: Path) -> dict[str, Any] | None:
    if path.suffix.lower() not in {".csv", ".tsv"}:
        return None
    frame = pd.read_csv(path, sep="\t" if path.suffix.lower() == ".tsv" else ",", nrows=10000)
    candidates = [column for column in frame.columns if any(token in column.lower() for token in ("time", "date", "timestamp"))]
    if not candidates:
        return None
    column = candidates[0]
    values = pd.to_datetime(frame[column], errors="coerce", utc=True).dropna().sort_values()
    if values.empty:
        return {"column": column, "status": "no_parseable_timestamps"}
    differences = values.diff().dropna()
    return {
        "column": column,
        "timezone": "UTC",
        "records": int(len(values)),
        "start": values.iloc[0].isoformat(),
        "end": values.iloc[-1].isoformat(),
        "median_interval_seconds": float(differences.median().total_seconds()) if not differences.empty else None,
        "missing_or_irregular_intervals": int((differences > differences.median() * 1.5).sum()) if not differences.empty else 0,
    }


def _multidimensional_metadata(path: Path) -> dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix in {".h5", ".hdf5", ".nc"}:
        try:
            h5py = importlib.import_module("h5py")
        except ImportError:
            return {"format": suffix[1:], "status": "unsupported", "reason": "Install h5py to read this format"}
        with h5py.File(path, "r") as handle:
            return {
                "format": suffix[1:],
                "status": "completed",
                "dimensions": dict(handle.attrs),
                "datasets": {
                    name: {"shape": list(value.shape), "dtype": str(value.dtype), "attributes": dict(value.attrs)}
                    for name, value in handle.items()
                    if isinstance(value, h5py.Dataset)
                },
            }
    if suffix == ".mat":
        try:
            scipy_io = importlib.import_module("scipy.io")
        except ImportError:
            return {"format": "mat", "status": "unsupported", "reason": "Install scipy to read this format"}
        content = scipy_io.loadmat(path)
        return {
            "format": "mat",
            "status": "completed",
            "variables": {
                key: {"shape": list(value.shape), "dtype": str(value.dtype)}
                for key, value in content.items() if not key.startswith("__")
            },
        }
    return {"format": suffix, "status": "unsupported", "reason": "Unsupported scientific format"}


def extract_scientific_metadata(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix in {".pdb", ".ent"}:
        return _pdb_metadata(file_path)
    if suffix in {".cif", ".mmcif", ".gz"} and ("cif" in file_path.name.lower() or suffix == ".cif"):
        return _mmcif_metadata(file_path)
    if suffix in {".fasta", ".fa", ".fas"}:
        return _fasta_metadata(file_path)
    if suffix in {".gb", ".gbk", ".genbank"}:
        return _genbank_metadata(file_path)
    if suffix in {".h5", ".hdf5", ".nc", ".mat"}:
        return _multidimensional_metadata(file_path)
    temporal = _temporal_metadata(file_path)
    if temporal is not None:
        return {"format": suffix[1:], "status": "completed", "temporal": temporal}
    return {"format": suffix[1:] or "unknown", "status": "unsupported", "reason": "No dedicated parser"}
