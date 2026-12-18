import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parent / "real-documents" / "run_native.py"


class RunNativeDryRunTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.doc = self.root / "sample.md"
        self.doc.write_text("# Sample\n\nBody text.\n", encoding="utf-8")
        self.manifest = self.root / "cases.json"
        self.manifest.write_text(
            json.dumps([
                {"id": "style-spoken", "source": "sample.md", "mode": "spoken"},
                {"id": "style-academic-alias", "source": "sample.md", "mode": "academic"},
                {"id": "review-doc-care", "source": "sample.md", "mode": "doc-care"},
                {"id": "review-package", "source": "sample.md", "mode": "package"},
                {"id": "review-leak", "source": "sample.md", "mode": "leak"},
            ]),
            encoding="utf-8",
        )

    def test_dry_run_supports_claude_codex_and_agy_backends(self):
        for backend in ("claude", "codex", "agy"):
            with self.subTest(backend=backend):
                out = self.root / f"out-{backend}"
                result = subprocess.run(
                    [sys.executable, str(RUNNER), str(self.manifest),
                     "--output", str(out), "--backend", backend, "--dry-run"],
                    capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                snapshot = json.loads((out / "snapshot.json").read_text(encoding="utf-8"))
                self.assertEqual(snapshot["backend"], backend)
                self.assertIn("anti-slop", snapshot["plugin_files"])
                self.assertIn("public-hygiene", snapshot["plugin_files"])

                spoken_run = out / "runs" / "style-spoken"
                # work/ must contain only the case target file, with no staged plugin residue.
                self.assertEqual(
                    sorted(p.name for p in (spoken_run / "work").iterdir()),
                    ["sample.md"],
                )
                prompt = (spoken_run / "prompt.txt").read_text(encoding="utf-8")
                invocation = json.loads((spoken_run / "invocation.json").read_text(encoding="utf-8"))
                if backend == "agy":
                    self.assertTrue(prompt.startswith("/spoken-voice "))
                    self.assertTrue(
                        (out / "runs/style-academic-alias/prompt.txt")
                        .read_text(encoding="utf-8")
                        .startswith("/deslop ")
                    )
                    self.assertIn("--add-dir", invocation["command"])
                    self.assertTrue(
                        (spoken_run / "agy-plugin-ws/.agents/plugins/anti-slop/plugin.json").is_file()
                    )
                elif backend == "claude":
                    self.assertTrue(prompt.startswith("/anti-slop:spoken-voice "))
                else:
                    self.assertIn("anti-slop:spoken-voice", prompt)

    def test_baseline_dry_run_supports_spoken_mode_on_agy(self):
        out = self.root / "out-agy-baseline"
        result = subprocess.run(
            [sys.executable, str(RUNNER), str(self.manifest),
             "--case", "style-spoken", "--baseline",
             "--output", str(out), "--backend", "agy", "--dry-run"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        invocation = json.loads(
            (out / "runs" / "style-spoken" / "invocation.json").read_text(encoding="utf-8")
        )
        self.assertIn("--disable-slash-commands", invocation["command"])
        self.assertFalse((out / "runs" / "style-spoken" / "agy-plugin-ws").exists())

    def test_child_id_regex_ignores_path_uuids(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("run_native", RUNNER)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        content = (
            'Subagent launched at /brain/634bde5f-0614-4253-8397-f5389eca0b75/scratch '
            'with {"conversationId": "a1b2c3d4-1111-2222-3333-444455556666"}'
        )
        self.assertEqual(
            module.CHILD_ID_RE.findall(content),
            ["a1b2c3d4-1111-2222-3333-444455556666"],
        )


if __name__ == "__main__":
    unittest.main()
