#!/usr/bin/env python3
"""Scan a deliverable file, directory, or archive for non-prose hygiene leaks.

Checks directory trees, ZIP archives, Python bytecode, Jupyter notebooks,
PowerPoint decks, PDFs, Markdown links, and plain-text messages without
modifying inputs or executing untrusted code.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import stat
import xml.etree.ElementTree as ET
import zipfile


DEFAULT_MAX_ENTRY_BYTES = 32 * 1024 * 1024

RESIDUE_DIRS = frozenset({
    ".agents", ".agent", "_agents", "_agent", ".claude", ".codex",
    ".gemini", ".cursor", ".local", "scratchpad", "__pycache__",
    ".vscode", ".idea", ".venv", "venv", ".pytest_cache", ".mypy_cache",
    ".ruff_cache",
})
RESIDUE_FILES = frozenset({
    "AGENTS.md", "CLAUDE.md", "GEMINI.md", ".DS_Store", "Thumbs.db", ".env",
})
BACKUP_SEGMENT_RE = re.compile(r"^(?:backup(?:[-_].*)?|.*[-_]backup|.*\.bak|.*~)$", re.IGNORECASE)
LOCAL_PATH_BYTES_RE = re.compile(
    rb"(?:file://)?(?:/Users/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._@+%-]+)+|"
    rb"/home/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._@+%-]+)+|"
    rb"/private/(?:var|tmp)(?:/[A-Za-z0-9._@+%-]+)+|"
    rb"/var/folders(?:/[A-Za-z0-9._@+%-]+)+|"
    rb"[A-Za-z]:\\[Uu]sers\\[A-Za-z0-9._-]+(?:\\[A-Za-z0-9._@+%-]+)+)"
)
STANDARD_KERNEL_NAMES = frozenset({
    "python3", "python 3", "python", "ir", "r", "julia", "bash", "sagemath",
})
NOTEBOOK_PLACEHOLDER_RE = re.compile(
    r"(?:\b(?:TODO|FIXME|TBD)\b|\bto be (?:added|written|filled|completed)\b|"
    r"\[INSERT\b|<insert\b)",
    re.IGNORECASE,
)
FENCED_BLOCK_RE = re.compile(r"^(?:`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`]+`")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
PLAINTEXT_MARKDOWN_PATTERNS = (
    ("heading", re.compile(r"^#{1,6}\s+\S", re.MULTILINE)),
    ("bold", re.compile(r"\*\*[^*\n]+\*\*")),
    ("code-fence", re.compile(r"^`{3,}", re.MULTILINE)),
    ("markdown-link", re.compile(r"\[[^\]\n]+\]\(https?://[^)\s]+\)")),
)


def open_regular_bytes(path, max_bytes=None):
    """Read a regular non-symlink file safely without following symlinks."""
    path = Path(path)
    st = path.lstat()
    if stat.S_ISLNK(st.st_mode):
        raise ValueError(f"symlink inputs are not permitted: {path}")
    if not stat.S_ISREG(st.st_mode):
        raise ValueError(f"input must be a regular file or directory: {path}")
    if max_bytes is not None and st.st_size > max_bytes:
        raise ValueError(f"file exceeds size limit ({st.st_size} > {max_bytes}): {path}")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (st.st_dev, st.st_ino):
            raise ValueError(f"file changed while opening: {path}")
        return stream.read()


def check_residue_path(rel_posix):
    """Return a workspace-residue finding dict if rel_posix matches residue rules."""
    parts = PurePosixPath(rel_posix).parts
    if not parts:
        return None
    for part in parts[:-1]:
        if part in RESIDUE_DIRS or BACKUP_SEGMENT_RE.match(part):
            return {
                "location": rel_posix,
                "category": "workspace-residue",
                "detail": f"Deliverable contains workspace or backup directory '{part}'",
                "evidence": part,
            }
    name = parts[-1]
    if (name in RESIDUE_FILES or name in RESIDUE_DIRS
            or name.startswith(".env.")
            or name.endswith((".pyc", ".pyo"))
            or BACKUP_SEGMENT_RE.match(name)):
        return {
            "location": rel_posix,
            "category": "workspace-residue",
            "detail": f"Deliverable contains workspace, compiled, or backup file '{name}'",
            "evidence": name,
        }
    return None


def scan_embedded_paths(rel_posix, data, category):
    """Find embedded user-home or temp filesystem paths in binary artifacts."""
    seen = set()
    findings = []
    for match in LOCAL_PATH_BYTES_RE.finditer(data):
        text = match.group(0).decode("utf-8", errors="replace")
        if text in seen:
            continue
        seen.add(text)
        findings.append({
            "location": rel_posix,
            "category": category,
            "detail": f"Artifact embeds local filesystem path: {text}",
            "evidence": text,
        })
    return findings


def strip_markdown_code(text):
    """Yield (line_number, non_code_line) pairs outside fenced and inline code."""
    fence = None
    for number, raw in enumerate(text.splitlines(), 1):
        stripped = raw.lstrip()
        match = FENCED_BLOCK_RE.match(stripped)
        if match:
            token = match.group(0)[0]
            if fence is None:
                fence = token
                continue
            if fence == token:
                fence = None
                continue
        if fence is None:
            yield number, INLINE_CODE_RE.sub("", raw)


def scan_markdown_links(rel_posix, text, known_paths=None, enforce_root=True):
    """Check Markdown relative links for root escapes and missing internal targets."""
    findings = []
    parent = posixpath.dirname(rel_posix)
    for line_no, line in strip_markdown_code(text):
        for raw_target in MD_LINK_RE.findall(line):
            target = raw_target.strip()
            if not target:
                continue
            if target.startswith("<") and ">" in target:
                target = target[1:target.index(">")].strip()
            else:
                target = target.split()[0]
            if target.startswith(("http://", "https://", "mailto:", "data:", "#")):
                continue
            path_part = target.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                continue
            if path_part.startswith(("file://", "/")):
                findings.append({
                    "location": f"{rel_posix}:{line_no}",
                    "category": "escaping-link",
                    "detail": f"Link points to absolute or local file path: {target}",
                    "evidence": target,
                })
                continue
            joined = posixpath.normpath(posixpath.join(parent, path_part)) if parent else posixpath.normpath(path_part)
            if joined == ".." or joined.startswith("../"):
                if enforce_root or joined.startswith("../../"):
                    findings.append({
                        "location": f"{rel_posix}:{line_no}",
                        "category": "escaping-link",
                        "detail": f"Relative link escapes deliverable root: {target}",
                        "evidence": target,
                    })
                continue
            if known_paths is not None and joined not in known_paths:
                findings.append({
                    "location": f"{rel_posix}:{line_no}",
                    "category": "broken-link",
                    "detail": f"Relative link target is missing from deliverable: {target}",
                    "evidence": target,
                })
    return findings


def scan_notebook(rel_posix, data, known_paths=None, enforce_root=True):
    """Check a Jupyter notebook for execution metadata, kernel leaks, and link escapes."""
    findings = []
    try:
        notebook = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [{
            "location": rel_posix,
            "category": "notebook-metadata",
            "detail": f"Notebook is not valid UTF-8 JSON: {error}",
            "evidence": "invalid-json",
        }]
    if not isinstance(notebook, dict):
        return findings

    nb_meta = notebook.get("metadata") if isinstance(notebook.get("metadata"), dict) else {}
    kernelspec = nb_meta.get("kernelspec") if isinstance(nb_meta.get("kernelspec"), dict) else {}
    for key in ("display_name", "name"):
        value = kernelspec.get(key)
        if isinstance(value, str) and value.strip() and value.strip().lower() not in STANDARD_KERNEL_NAMES:
            findings.append({
                "location": rel_posix,
                "category": "notebook-metadata",
                "detail": f"Notebook kernelspec.{key} exposes custom environment name '{value}'",
                "evidence": value,
            })
    findings.extend(scan_embedded_paths(rel_posix, json.dumps(nb_meta).encode("utf-8"), "notebook-metadata"))

    cells = notebook.get("cells") if isinstance(notebook.get("cells"), list) else []
    exec_timing_cells = []
    counts = []
    unexecuted_code_cells = []
    for idx, cell in enumerate(cells):
        if not isinstance(cell, dict):
            continue
        cell_type = cell.get("cell_type")
        source = cell.get("source", "")
        if isinstance(source, list):
            source_text = "".join(str(part) for part in source)
        else:
            source_text = str(source)
        cell_meta = cell.get("metadata") if isinstance(cell.get("metadata"), dict) else {}
        if "execution" in cell_meta or "ExecuteTime" in cell_meta:
            exec_timing_cells.append(idx)
        if cell_type == "code" and source_text.strip():
            count = cell.get("execution_count")
            if isinstance(count, int):
                counts.append((idx, count))
            else:
                unexecuted_code_cells.append(idx)
        elif cell_type == "markdown":
            findings.extend(scan_markdown_links(
                rel_posix, source_text, known_paths=known_paths, enforce_root=enforce_root))
            match = NOTEBOOK_PLACEHOLDER_RE.search(source_text)
            if match:
                findings.append({
                    "location": f"{rel_posix}#cell-{idx}",
                    "category": "notebook-placeholder",
                    "detail": f"Markdown cell contains unfinished placeholder '{match.group(0)}'",
                    "evidence": match.group(0),
                })

    if exec_timing_cells:
        findings.append({
            "location": rel_posix,
            "category": "notebook-metadata",
            "detail": f"{len(exec_timing_cells)} cell(s) retain execution timestamp metadata",
            "evidence": f"cells {exec_timing_cells[:5]}",
        })
    if counts and unexecuted_code_cells:
        findings.append({
            "location": rel_posix,
            "category": "notebook-metadata",
            "detail": f"Notebook mixes executed cells with unexecuted code cell(s): {unexecuted_code_cells}",
            "evidence": f"unexecuted={unexecuted_code_cells}",
        })
    if len(counts) >= 2:
        values = [c for _, c in counts]
        expected = list(range(values[0], values[0] + len(values)))
        if values != expected:
            findings.append({
                "location": rel_posix,
                "category": "notebook-metadata",
                "detail": f"Code cell execution counts are non-consecutive: {values[:8]}",
                "evidence": str(values[:8]),
            })
    if cells:
        last = cells[-1]
        last_source = last.get("source", "") if isinstance(last, dict) else ""
        if isinstance(last_source, list):
            last_source = "".join(str(part) for part in last_source)
        if isinstance(last, dict) and not str(last_source).strip():
            findings.append({
                "location": f"{rel_posix}#cell-{len(cells) - 1}",
                "category": "notebook-metadata",
                "detail": "Notebook ends with an empty trailing cell",
                "evidence": "empty-trailing-cell",
            })
    return findings


def scan_pptx(rel_posix, data, max_entry_bytes):
    """Check a PowerPoint .pptx archive for hidden/skipped slides and embedded local paths."""
    findings = []
    slide_re = re.compile(r"^ppt/slides/slide([1-9][0-9]*)\.xml$")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in sorted(archive.infolist(), key=lambda item: item.filename):
                if info.is_dir():
                    continue
                if info.file_size > max_entry_bytes:
                    raise ValueError(f"pptx member exceeds size limit: {info.filename}")
                raw = archive.read(info.filename)
                match = slide_re.match(info.filename)
                if match:
                    try:
                        root = ET.fromstring(raw)
                    except ET.ParseError:
                        continue
                    if root.attrib.get("show") in ("0", "false", "False"):
                        slide_no = match.group(1)
                        findings.append({
                            "location": f"{rel_posix}#slide-{slide_no}",
                            "category": "hidden-slide",
                            "detail": f"Slide {slide_no} is marked hidden/skipped (show=0) but remains in the exported deck",
                            "evidence": f"slide{slide_no}.xml show={root.attrib.get('show')}",
                        })
                elif info.filename.startswith("ppt/") and info.filename.endswith((".xml", ".rels")):
                    findings.extend(scan_embedded_paths(f"{rel_posix}!{info.filename}", raw, "document-metadata"))
    except zipfile.BadZipFile as error:
        findings.append({
            "location": rel_posix,
            "category": "corrupt-archive",
            "detail": f"Invalid PPTX archive: {error}",
            "evidence": "bad-zip",
        })
    return findings


def scan_plaintext_markdown(rel_posix, text):
    """Detect raw Markdown syntax left inside an intended plain-text deliverable."""
    findings = []
    for label, pattern in PLAINTEXT_MARKDOWN_PATTERNS:
        match = pattern.search(text)
        if match:
            snippet = match.group(0).strip()
            findings.append({
                "location": rel_posix,
                "category": "markup-in-plaintext",
                "detail": f"Plain-text deliverable contains raw Markdown {label}: {snippet}",
                "evidence": snippet,
            })
    return findings


def scan_entry_content(rel_posix, data, known_paths, enforce_root, plain_text, max_entry_bytes):
    """Dispatch content-level checks by file extension."""
    findings = []
    lower = rel_posix.lower()
    if lower.endswith((".pyc", ".pyo")):
        findings.extend(scan_embedded_paths(rel_posix, data, "bytecode-path"))
    elif lower.endswith(".ipynb"):
        findings.extend(scan_notebook(rel_posix, data, known_paths=known_paths, enforce_root=enforce_root))
    elif lower.endswith(".pptx"):
        findings.extend(scan_pptx(rel_posix, data, max_entry_bytes=max_entry_bytes))
    elif lower.endswith(".pdf"):
        findings.extend(scan_embedded_paths(rel_posix, data, "document-metadata"))
    elif lower.endswith((".md", ".markdown")):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return findings
        if plain_text:
            findings.extend(scan_plaintext_markdown(rel_posix, text))
        else:
            findings.extend(scan_markdown_links(
                rel_posix, text, known_paths=known_paths, enforce_root=enforce_root))
    elif lower.endswith(".eml") or (plain_text and lower.endswith(".txt")):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return findings
        findings.extend(scan_plaintext_markdown(rel_posix, text))
    return findings


def scan_zip_bytes(label_prefix, data, plain_text, max_entry_bytes):
    """Scan an in-memory .zip archive without extracting files to disk."""
    findings = []
    entries = []
    known_paths = set()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for info in sorted(archive.infolist(), key=lambda item: item.filename):
            norm = posixpath.normpath(info.filename.replace("\\", "/")).lstrip("/")
            if not norm or norm == ".":
                continue
            if norm == ".." or norm.startswith("../"):
                findings.append({
                    "location": f"{label_prefix}{info.filename}",
                    "category": "escaping-link",
                    "detail": f"Archive entry escapes extraction root: {info.filename}",
                    "evidence": info.filename,
                })
                continue
            if not info.is_dir():
                known_paths.add(norm)
                parent = posixpath.dirname(norm)
                while parent and parent != ".":
                    known_paths.add(parent)
                    parent = posixpath.dirname(parent)
            entries.append((norm, info))

        files_scanned = 0
        for norm, info in entries:
            display = f"{label_prefix}{norm}"
            residue = check_residue_path(norm)
            if residue is not None:
                residue["location"] = display
                findings.append(residue)
            if info.is_dir():
                continue
            if info.file_size > max_entry_bytes:
                raise ValueError(f"archive member exceeds size limit ({info.file_size} > {max_entry_bytes}): {display}")
            files_scanned += 1
            raw = archive.read(info.filename)
            findings.extend(scan_entry_content(
                norm, raw, known_paths=known_paths, enforce_root=True,
                plain_text=plain_text, max_entry_bytes=max_entry_bytes))
            for item in findings:
                if item["location"] == norm or item["location"].startswith((norm + ":", norm + "#", norm + "!")):
                    item["location"] = f"{label_prefix}{item['location']}"
    return files_scanned, findings


def scan_directory(root, plain_text, max_entry_bytes):
    """Walk a directory tree safely without following symlinks."""
    root = Path(root)
    findings = []
    regular_files = []
    known_paths = set()

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames.sort()
        filenames.sort()
        rel_dir = Path(dirpath).relative_to(root)
        kept_dirs = []
        for dname in dirnames:
            full = Path(dirpath) / dname
            rel_posix = (rel_dir / dname).as_posix()
            st = full.lstat()
            if stat.S_ISLNK(st.st_mode):
                findings.append({
                    "location": rel_posix,
                    "category": "symlink",
                    "detail": "Deliverable directory contains a symbolic link",
                    "evidence": os.readlink(full),
                })
                continue
            known_paths.add(rel_posix)
            residue = check_residue_path(rel_posix)
            if residue is not None:
                findings.append(residue)
            kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        for fname in filenames:
            full = Path(dirpath) / fname
            rel_posix = (rel_dir / fname).as_posix()
            st = full.lstat()
            if stat.S_ISLNK(st.st_mode):
                findings.append({
                    "location": rel_posix,
                    "category": "symlink",
                    "detail": "Deliverable directory contains a symbolic link",
                    "evidence": os.readlink(full),
                })
                continue
            if not stat.S_ISREG(st.st_mode):
                raise ValueError(f"unsupported non-regular file in directory: {full}")
            known_paths.add(rel_posix)
            residue = check_residue_path(rel_posix)
            if residue is not None:
                findings.append(residue)
            regular_files.append((rel_posix, full))

    files_scanned = 0
    for rel_posix, full in regular_files:
        data = open_regular_bytes(full, max_bytes=max_entry_bytes)
        files_scanned += 1
        if rel_posix.lower().endswith(".zip"):
            nested_count, nested_findings = scan_zip_bytes(
                f"{rel_posix}!", data, plain_text=plain_text, max_entry_bytes=max_entry_bytes)
            files_scanned += nested_count
            findings.extend(nested_findings)
        else:
            findings.extend(scan_entry_content(
                rel_posix, data, known_paths=known_paths, enforce_root=True,
                plain_text=plain_text, max_entry_bytes=max_entry_bytes))

    return files_scanned, findings


def deduplicate(findings):
    seen = set()
    unique = []
    for item in findings:
        key = (item["location"], item["category"], item["evidence"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def write_exclusive_json(output, payload):
    """Write JSON report to a new non-existing file without overwriting anything."""
    output = Path(output)
    try:
        output.lstat()
    except FileNotFoundError:
        pass
    else:
        raise ValueError(f"output already exists: {output}")
    content = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    created_identity = None
    try:
        with output.open("xb") as stream:
            created = os.fstat(stream.fileno())
            created_identity = (created.st_dev, created.st_ino)
            stream.write(content)
    except Exception:
        if created_identity is not None:
            try:
                current = output.lstat()
                if (current.st_dev, current.st_ino) == created_identity:
                    output.unlink()
            except FileNotFoundError:
                pass
        raise


def scan_target(target, output=None, plain_text=False, max_entry_bytes=DEFAULT_MAX_ENTRY_BYTES):
    """Scan a directory, .zip archive, or single file and return a JSON-serializable report."""
    if max_entry_bytes <= 0:
        raise ValueError("max_entry_bytes must be positive")
    target = Path(target)
    st = target.lstat()
    if stat.S_ISLNK(st.st_mode):
        raise ValueError(f"symlink inputs are not permitted: {target}")

    if stat.S_ISDIR(st.st_mode):
        target_type = "directory"
        digest = None
        files_scanned, findings = scan_directory(target, plain_text=plain_text, max_entry_bytes=max_entry_bytes)
    elif stat.S_ISREG(st.st_mode):
        data = open_regular_bytes(target, max_bytes=max_entry_bytes)
        digest = hashlib.sha256(data).hexdigest()
        lower = target.name.lower()
        if lower.endswith(".zip"):
            target_type = "zip"
            files_scanned, findings = scan_zip_bytes(
                "", data, plain_text=plain_text, max_entry_bytes=max_entry_bytes)
        else:
            target_type = "file"
            files_scanned = 1
            findings = []
            residue = check_residue_path(target.name)
            if residue is not None:
                findings.append(residue)
            findings.extend(scan_entry_content(
                target.name, data, known_paths=None, enforce_root=False,
                plain_text=plain_text, max_entry_bytes=max_entry_bytes))
    else:
        raise ValueError(f"input must be a regular file or directory: {target}")

    findings = deduplicate(findings)
    report = {
        "target": str(target.resolve()),
        "target_type": target_type,
        "sha256": digest,
        "files_scanned": files_scanned,
        "finding_count": len(findings),
        "verdict": "CLEAN" if not findings else "FINDINGS",
        "findings": findings,
    }
    if output is not None:
        write_exclusive_json(output, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="file, directory, or .zip archive to inspect")
    parser.add_argument("--output", type=Path,
                        help="optional new JSON report file outside the target; never overwritten")
    parser.add_argument("--plain-text", action="store_true",
                        help="treat .txt and .md files as plain-text messages and flag raw Markdown syntax")
    parser.add_argument("--max-entry-bytes", type=int, default=DEFAULT_MAX_ENTRY_BYTES,
                        help="maximum size in bytes per scanned file or archive member")
    args = parser.parse_args()
    try:
        report = scan_target(
            args.target, output=args.output, plain_text=args.plain_text,
            max_entry_bytes=args.max_entry_bytes)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
