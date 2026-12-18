---
name: package-check
description: Inspect a folder, ZIP archive, Jupyter notebook, slide export, PDF, or plain-text message before sharing or submitting it. Catches compiled bytecode paths, untracked agent/scratch folders swept into archives, escaping or broken relative links, notebook execution metadata, hidden slides, and raw Markdown left in plain-text emails.
---

# Package Check

Audit deliverable containers and file metadata for leaks and packaging defects
that prose-only checks cannot see. Report first; clean or repackage only on
request.

Resolve bundled links relative to this file's directory.

## Workflow

1. Run the [package hygiene scanner](../../scripts/scan_package_hygiene.py)
   against the target file, folder, or `.zip` archive without modifying any
   input:

   ```text
   python3 SCRIPT TARGET [--plain-text] [--output NEW_REPORT_JSON]
   ```

   Pass `--plain-text` when the deliverable is meant to be sent as plain text
   (such as an email draft saved in `.txt` or `.md`). When saving a report
   file, place `NEW_REPORT_JSON` in a scratch directory outside the scanned
   target; the helper refuses to overwrite existing files.
2. Review the scanner's JSON findings across its categories:
   - `workspace-residue`: agent configs (`AGENTS.md`, `CLAUDE.md`,
     `GEMINI.md`, `.agents/`, `.claude/`, `.codex/`, `.gemini/`), local
     scratch or backup folders (`.local/`, `scratchpad/`, `backup*`), editor
     configs (`.vscode/`, `.idea/`), OS metadata (`.DS_Store`), virtualenvs,
     `.env` files, or `__pycache__/` and `.pyc` files included in a folder or
     ZIP.
   - `bytecode-path` and `document-metadata`: local filesystem paths
     (`/Users/...`, `/home/...`, `/var/folders/...`) embedded inside `.pyc`,
     `.pdf`, or `.pptx` metadata.
   - `escaping-link` and `broken-link`: relative links in Markdown or
     notebooks that traverse above the deliverable root (`../../../slides/...`)
     or point to files missing from the folder or archive.
   - `notebook-metadata` and `notebook-placeholder`: `.ipynb` cell
     `metadata.execution` timestamps, non-standard local virtualenv
     `kernelspec` names, mixed executed/unexecuted code cells,
     non-consecutive `execution_count` values after edits, empty trailing
     cells, or leftover placeholder cells.
   - `hidden-slide`: skipped slides (`show="0"`) retained inside an exported
     `.pptx` deck.
   - `markup-in-plaintext`: raw Markdown headings, bolding, code fences, or
     link syntax left inside a plain-text message or `.eml` file.
3. If the user also supplied a packaging brief or required archive layout,
   compare the directory or `.zip` top-level structure, required filenames,
   and relative data paths against that brief without executing untrusted
   deliverable code.
4. Report every finding in the format below. Do not delete files, strip
   notebook metadata, or rebuild archives unless the user explicitly asks to
   fix or clean them.
5. On an explicit `"fix"` or `"clean"` request:
   - Never delete untracked working folders (`.local/`, `scratchpad/`,
     `backup*`) directly from the author's working tree without confirmation;
     prefer building a clean staging folder or excluding them from the
     archive.
   - When stripping `.ipynb` cell `metadata.execution` timestamps or
     normalizing `kernelspec.display_name`, keep cell source, saved outputs,
     and valid `execution_count` labels intact unless asked to clear outputs,
     and remind the user to reload the notebook from disk if it is open in
     an editor.

## Report format

```
TARGET: <checked path> (<target_type>, <files_scanned> files scanned)
N. LOCATION: <relative path, archive!member, cell, or slide>
   CATEGORY: <scanner category or layout-mismatch>
   ISSUE:    <what is exposed or broken>
   FIX:      <concrete non-destructive remediation>
```

End with `VERDICT: BLOCK (N package findings)` (`(1 package finding)` for one)
or `VERDICT: PASS`.

## Modes

| Invocation | Behavior |
|---|---|
| `package-check <path>` | Scan file, folder, or `.zip` read-only and report findings |
| `package-check --plain-text <path>` | Scan plain-text email/message draft and flag raw Markdown syntax |
| `package-check clean <path>` | Report findings, then clean metadata or stage a clean archive as requested |

Claude Code: `/public-hygiene:package-check`. Codex: `$public-hygiene:package-check`. Antigravity: `/package-check`.

## Ordering

Run `package-check` as the final pre-release or pre-submission gate on the
assembled folder, `.ipynb`, `.pptx`, `.pdf`, or `.zip`, after `cold-read`,
style passes (`deslop`, `academic-voice`, `spoken-voice`), and `leak-check`.
