import importlib.util
import json
from pathlib import Path
import py_compile
import subprocess
import sys
import tempfile
import unittest
import zipfile


SCRIPT = (Path(__file__).resolve().parents[2] / "plugins/public-hygiene/scripts"
          / "scan_package_hygiene.py")
SPEC = importlib.util.spec_from_file_location("scan_package_hygiene", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def build_minimal_pptx(path: Path, second_slide_hidden: bool, embedded_path: str = ""):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "ppt/slides/slide1.xml",
            '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>',
        )
        attrs = ' show="0"' if second_slide_hidden else ""
        archive.writestr(
            "ppt/slides/slide2.xml",
            f'<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"{attrs}/>',
        )
        if embedded_path:
            archive.writestr(
                "ppt/slides/_rels/slide1.xml.rels",
                f'<Relationships><Relationship Target="{embedded_path}"/></Relationships>',
            )


class ScanPackageHygieneTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_zip_catches_bytecode_paths_workspace_residue_and_bad_links(self):
        src = self.root / "consent.py"
        pyc = self.root / "consent.cpython-312.pyc"
        src.write_text("x = 1\n", encoding="utf-8")
        py_compile.compile(
            str(src), cfile=str(pyc),
            dfile="/Users/alice/private-course/crawler/consent.py",
        )
        archive_path = self.root / "submission.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("AGENTS.md", "# local instructions\n")
            archive.writestr(".claude/settings.json", "{}\n")
            archive.writestr("backup-original/answer.md", "old\n")
            archive.write(pyc, "crawler_src/__pycache__/consent.cpython-312.pyc")
            archive.writestr(
                "answer.md",
                "See [lecture](../../../slides/ApplCryp8.pdf) and [notes](docs/missing.md).\n",
            )
        before_bytes = archive_path.read_bytes()

        report = MODULE.scan_target(archive_path)
        self.assertEqual(archive_path.read_bytes(), before_bytes)
        self.assertEqual(report["verdict"], "FINDINGS")
        categories = {item["category"] for item in report["findings"]}
        self.assertIn("workspace-residue", categories)
        self.assertIn("bytecode-path", categories)
        self.assertIn("escaping-link", categories)
        self.assertIn("broken-link", categories)
        self.assertTrue(any(
            "/Users/alice/private-course/crawler/consent.py" in item["evidence"]
            for item in report["findings"]
            if item["category"] == "bytecode-path"
        ))

    def test_notebook_catches_execution_metadata_custom_kernel_counts_and_placeholders(self):
        nb_path = self.root / "report.ipynb"
        notebook = {
            "metadata": {
                "kernelspec": {
                    "display_name": "otp-venv (3.12.11)",
                    "language": "python",
                    "name": "python3",
                }
            },
            "nbformat": 4,
            "nbformat_minor": 5,
            "cells": [
                {
                    "cell_type": "markdown",
                    "metadata": {},
                    "source": ["# Report\n", "*Group members to be added.*\n"],
                },
                {
                    "cell_type": "code",
                    "execution_count": 1,
                    "metadata": {"execution": {"iopub.status.busy": "2026-11-17T04:00:26Z"}},
                    "outputs": [],
                    "source": ["x = 1\n"],
                },
                {
                    "cell_type": "code",
                    "execution_count": 14,
                    "metadata": {},
                    "outputs": [],
                    "source": ["y = 2\n"],
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "outputs": [],
                    "source": ["z = 3\n"],
                },
                {
                    "cell_type": "code",
                    "execution_count": None,
                    "metadata": {},
                    "outputs": [],
                    "source": [],
                },
            ],
        }
        nb_path.write_text(json.dumps(notebook), encoding="utf-8")
        report = MODULE.scan_target(nb_path)
        self.assertEqual(report["verdict"], "FINDINGS")
        details = "\n".join(item["detail"] for item in report["findings"])
        self.assertIn("otp-venv (3.12.11)", details)
        self.assertIn("execution timestamp metadata", details)
        self.assertIn("non-consecutive", details)
        self.assertIn("unexecuted code cell", details)
        self.assertIn("empty trailing cell", details)
        self.assertTrue(any(item["category"] == "notebook-placeholder" for item in report["findings"]))

    def test_pptx_hidden_slide_and_pdf_embedded_path(self):
        deck = self.root / "talk.pptx"
        build_minimal_pptx(deck, second_slide_hidden=True, embedded_path="file:///Users/alice/Desktop/fig.png")
        deck_report = MODULE.scan_target(deck)
        self.assertEqual(deck_report["verdict"], "FINDINGS")
        self.assertTrue(any(
            item["category"] == "hidden-slide" and item["location"] == "talk.pptx#slide-2"
            for item in deck_report["findings"]
        ))
        self.assertTrue(any(item["category"] == "document-metadata" for item in deck_report["findings"]))

        pdf = self.root / "paper.pdf"
        pdf.write_bytes(b"%PDF-1.7\n/URI (file:///home/alice/secret/notes.pdf)\n%%EOF\n")
        pdf_report = MODULE.scan_target(pdf)
        self.assertEqual(pdf_report["verdict"], "FINDINGS")
        self.assertEqual(pdf_report["findings"][0]["category"], "document-metadata")

    def test_plaintext_mode_flags_raw_markdown_only_when_requested(self):
        draft = self.root / "disclosure.md"
        draft.write_text("# Disclosure notice\n\nPlease inspect **port 8081**.\n", encoding="utf-8")
        normal = MODULE.scan_target(draft, plain_text=False)
        self.assertEqual(normal["verdict"], "CLEAN")

        plain = MODULE.scan_target(draft, plain_text=True)
        self.assertEqual(plain["verdict"], "FINDINGS")
        self.assertTrue(all(item["category"] == "markup-in-plaintext" for item in plain["findings"]))

    def test_clean_directory_and_zip_pass_without_false_alarms(self):
        pkg = self.root / "clean-pkg"
        (pkg / "docs").mkdir(parents=True)
        (pkg / "docs" / "method.md").write_text("Method details.\n", encoding="utf-8")
        (pkg / "README.md").write_text(
            "See [method](docs/method.md) and [site](https://example.org).\n\n"
            "```markdown\n[ignored](../../../outside.md)\n```\n",
            encoding="utf-8",
        )
        clean_nb = {
            "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"}},
            "nbformat": 4,
            "nbformat_minor": 5,
            "cells": [
                {"cell_type": "markdown", "metadata": {}, "source": ["# Clean report\n"]},
                {"cell_type": "code", "execution_count": 1, "metadata": {}, "outputs": [], "source": ["a = 1\n"]},
                {"cell_type": "code", "execution_count": 2, "metadata": {}, "outputs": [], "source": ["b = 2\n"]},
            ],
        }
        (pkg / "report.ipynb").write_text(json.dumps(clean_nb), encoding="utf-8")
        build_minimal_pptx(pkg / "slides.pptx", second_slide_hidden=False)

        dir_report = MODULE.scan_target(pkg)
        self.assertEqual(dir_report["verdict"], "CLEAN", dir_report["findings"])
        self.assertEqual(dir_report["finding_count"], 0)

        zip_path = self.root / "clean.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            for file_path in sorted(pkg.rglob("*")):
                if file_path.is_file():
                    archive.write(file_path, file_path.relative_to(pkg).as_posix())
        zip_report = MODULE.scan_target(zip_path)
        self.assertEqual(zip_report["verdict"], "CLEAN", zip_report["findings"])

    def test_cli_exclusive_output_symlink_rejection_and_size_limit(self):
        clean_file = self.root / "note.txt"
        clean_file.write_text("Plain text message.\n", encoding="utf-8")
        out_path = self.root / "scan-001.json"

        ok = subprocess.run(
            [sys.executable, str(SCRIPT), str(clean_file), "--output", str(out_path)],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        saved = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["verdict"], "CLEAN")

        # Existing output path is never overwritten.
        dup = subprocess.run(
            [sys.executable, str(SCRIPT), str(clean_file), "--output", str(out_path)],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(dup.returncode, 2)
        self.assertEqual(json.loads(out_path.read_text(encoding="utf-8")), saved)

        # Symlink target is rejected.
        link = self.root / "alias.txt"
        link.symlink_to(clean_file)
        sym = subprocess.run(
            [sys.executable, str(SCRIPT), str(link)],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(sym.returncode, 2)

        # Oversized entry is rejected cleanly.
        small_cap = subprocess.run(
            [sys.executable, str(SCRIPT), str(clean_file), "--max-entry-bytes", "4"],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(small_cap.returncode, 2)


if __name__ == "__main__":
    unittest.main()
