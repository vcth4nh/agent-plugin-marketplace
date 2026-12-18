import json
from pathlib import Path
import re
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
PLUGINS_ROOT = REPO_ROOT / "plugins"
AGY_PLUGINS = ("anti-slop", "public-hygiene")
AGY_ALLOWED_TOOLS = frozenset({"read_file", "write_file", "run_command", "send_message"})
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")


def split_frontmatter(path: Path) -> tuple[dict[str, object], str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise AssertionError(f"{path}: missing opening YAML frontmatter delimiter")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise AssertionError(f"{path}: missing closing YAML frontmatter delimiter")

    fields: dict[str, object] = {}
    current_list_key: str | None = None
    for raw in lines[1:end_idx]:
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("- "):
            if current_list_key is None:
                raise AssertionError(f"{path}: list item without key: {raw!r}")
            fields[current_list_key].append(stripped[2:].strip())
            continue
        if ":" not in raw:
            raise AssertionError(f"{path}: malformed frontmatter line: {raw!r}")
        key, value = raw.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value == "":
            fields[key] = []
            current_list_key = key
        else:
            fields[key] = value
            current_list_key = None

    body = "".join(lines[end_idx + 1:])
    return fields, body


class PluginManifestAndAgentTests(unittest.TestCase):
    def test_antigravity_and_claude_manifests_align(self):
        marketplace = json.loads(
            (REPO_ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        marketplace_by_name = {entry["name"]: entry for entry in marketplace["plugins"]}
        self.assertEqual(
            sorted(p.name for p in PLUGINS_ROOT.iterdir() if p.is_dir()),
            list(AGY_PLUGINS),
        )
        self.assertEqual(sorted(marketplace_by_name), list(AGY_PLUGINS))

        for plugin in AGY_PLUGINS:
            with self.subTest(plugin=plugin):
                plugin_dir = PLUGINS_ROOT / plugin
                claude_manifest = json.loads(
                    (plugin_dir / ".claude-plugin/plugin.json").read_text(encoding="utf-8")
                )
                agy_manifest = json.loads(
                    (plugin_dir / ".antigravity-plugin/plugin.json").read_text(encoding="utf-8")
                )
                mp_entry = marketplace_by_name[plugin]

                self.assertEqual(
                    agy_manifest.get("$schema"),
                    "https://antigravity.google/schemas/v1/plugin.json",
                )
                for key in ("name", "version", "license", "author", "keywords"):
                    self.assertEqual(agy_manifest[key], claude_manifest[key], key)
                self.assertEqual(agy_manifest["version"], mp_entry["version"])
                self.assertTrue(agy_manifest.get("displayName"))
                prompts = agy_manifest.get("suggestedPrompts", [])
                self.assertIsInstance(prompts, list)
                self.assertLessEqual(len(prompts), 3)

    def test_public_hygiene_agents_have_identical_bodies_and_valid_frontmatter(self):
        plugin_dir = PLUGINS_ROOT / "public-hygiene"
        claude_manifest = json.loads(
            (plugin_dir / ".claude-plugin/plugin.json").read_text(encoding="utf-8")
        )
        agy_agents = sorted(p.name for p in (plugin_dir / "agents").glob("*.md"))
        claude_agents = sorted(p.name for p in (plugin_dir / "claude-agents").glob("*.md"))
        self.assertEqual(agy_agents, ["cold-reader.md", "external-reviewer.md"])
        self.assertEqual(claude_agents, agy_agents)
        self.assertEqual(
            claude_manifest.get("agents"),
            [f"./claude-agents/{name}" for name in claude_agents],
        )

        for name in agy_agents:
            with self.subTest(agent=name):
                agy_fields, agy_body = split_frontmatter(plugin_dir / "agents" / name)
                claude_fields, claude_body = split_frontmatter(plugin_dir / "claude-agents" / name)

                self.assertEqual(agy_body, claude_body)
                self.assertEqual(agy_fields["name"], claude_fields["name"])
                self.assertEqual(agy_fields["description"], claude_fields["description"])

                self.assertIsInstance(agy_fields["tools"], list)
                self.assertTrue(agy_fields["tools"])
                self.assertTrue(set(agy_fields["tools"]).issubset(AGY_ALLOWED_TOOLS))
                self.assertNotIn("edit_file", agy_fields["tools"])
                self.assertEqual(agy_fields["model"], "inherit")
                self.assertEqual(agy_fields["mainAgent"], "false")
                self.assertEqual(agy_fields["subagent"], "true")
                self.assertEqual(agy_fields["inheritCustomizations"], "false")
                self.assertEqual(agy_fields["inheritMcp"], "false")
                self.assertNotIn("effort", agy_fields)
                self.assertNotIn("omitClaudeMd", agy_fields)
                if "run_command" in agy_fields["tools"]:
                    self.assertEqual(agy_fields.get("commandExecutionPolicy"), "sandbox")

                self.assertEqual(claude_fields["tools"], "Read, Grep, Glob, Write")
                self.assertEqual(claude_fields["model"], "sonnet")
                self.assertEqual(claude_fields["effort"], "medium")
                self.assertEqual(claude_fields["omitClaudeMd"], "true")

    def test_expected_skills_have_valid_frontmatter(self):
        expected = {
            "anti-slop": ["academic-voice", "deslop", "spoken-voice"],
            "public-hygiene": ["cold-read", "doc-care", "leak-check", "package-check"],
        }
        for plugin, skills in expected.items():
            plugin_dir = PLUGINS_ROOT / plugin
            actual = sorted(p.parent.name for p in plugin_dir.glob("skills/*/SKILL.md"))
            self.assertEqual(actual, skills, plugin)
            for skill in skills:
                fields, body = split_frontmatter(plugin_dir / "skills" / skill / "SKILL.md")
                self.assertEqual(fields.get("name"), skill)
                self.assertTrue(fields.get("description"))
                self.assertTrue(body.strip())

    def test_behavior_case_manifests_match_rubrics(self):
        tests_dir = REPO_ROOT / "tests/writing-plugins"
        rubrics = json.loads((tests_dir / "rubrics.json").read_text(encoding="utf-8"))
        rubric_ids = [entry["id"] for entry in rubrics]
        self.assertEqual(len(rubric_ids), len(set(rubric_ids)), "duplicate id in rubrics.json")

        case_ids = []
        for filename in ("cold-read.json", "anti-slop.json", "doc-care.json"):
            cases = json.loads((tests_dir / filename).read_text(encoding="utf-8"))
            ids = [entry["id"] for entry in cases]
            self.assertEqual(len(ids), len(set(ids)), f"duplicate id in {filename}")
            case_ids.extend(ids)
        self.assertEqual(set(case_ids), set(rubric_ids))

        leak_cases = json.loads((tests_dir / "leak-evidence.json").read_text(encoding="utf-8"))
        leak_rubrics = json.loads(
            (tests_dir / "leak-evidence-rubrics.json").read_text(encoding="utf-8")
        )["cases"]
        self.assertEqual(
            [entry["id"] for entry in leak_cases],
            [entry["id"] for entry in leak_rubrics],
        )

    def test_relative_links_resolve_inside_supported_plugins(self):
        for plugin in AGY_PLUGINS:
            plugin_dir = PLUGINS_ROOT / plugin
            md_files = (
                list(plugin_dir.glob("skills/*/SKILL.md"))
                + list(plugin_dir.glob("agents/*.md"))
                + list(plugin_dir.glob("claude-agents/*.md"))
                + list(plugin_dir.glob("references/*.md"))
            )
            for md_file in md_files:
                text = md_file.read_text(encoding="utf-8")
                for target in LINK_RE.findall(text):
                    if target.startswith(("http://", "https://", "mailto:")):
                        continue
                    resolved = (md_file.parent / target).resolve()
                    with self.subTest(source=str(md_file.relative_to(REPO_ROOT)), target=target):
                        self.assertTrue(resolved.exists(), f"missing link target {resolved}")
                        self.assertTrue(
                            resolved.is_relative_to(plugin_dir.resolve()),
                            f"link escapes plugin root: {resolved}",
                        )


if __name__ == "__main__":
    unittest.main()
