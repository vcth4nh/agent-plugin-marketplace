---
name: deslop
description: Use when the task calls for drafting or revising technical prose for readers, such as a design note, report or paper section, customer incident update, README, code comments, or commit message. Also use when the user says "deslop", "remove AI slop", "sounds like AI", "make this sound human", "humanize", or "fix the tone". For slide decks and spoken talk scripts, prefer spoken-voice.
---

# Deslop

Rewrite technical prose so a careful human could have written it. Audit
against the ban list and make the necessary edits.

Resolve bundled links relative to this file's directory.

## Workflow

1. Read the [ban list](../../references/ban-list.md).
2. Check local voice context:
   - If `.agents/writing-samples.md` exists in this repo (falling back to
     `.claude/writing-samples.md`), match the rhythm, sentence-length
     variation, and concreteness of its samples without copying distinctive
     phrases. Do not offer to create the file.
   - When editing a section of an existing or multi-author document, inspect
     adjacent untouched sections first to match local conventions (first-person
     `I`/`we`, contractions, notation and citation style, heading/label
     punctuation, quote style, and plain-English level). Edit only the section
     requested.
3. Audit prose only, outside the protected spans listed below: collect
   every violation as `span` + pattern class.
   Check every heading line, every `—`, and every mid-sentence colon.
   Also check for dramatic framing, personification of tools or systems,
   story-like headings, empty boilerplate caveats, mixed curly/ASCII quotes,
   decorative mid-sentence bolding, and repeated caption or bullet moulds,
   even when none of their words appear in the vocabulary ban.
4. Rewrite. Change only what a ban or the replacement principle requires.
   Connect related clauses with natural conjunctions (`and`, `so`, `because`,
   `while`, `which`) rather than splitting them into choppy micro-sentences
   with detached pronoun restarts. Compare the result with the source for
   lost or blurred facts, bounds, time windows, negations, conditions, and
   deliberately untested scope limits as well as unsupported additions. Check
   sentence rhythm and check for excessive editing as described in the
   replacement principle.
5. Return the result according to the mode below.

When revising a draft that has already had a style pass, check the changed
passages in context. Reread any other passage whose meaning the edit affects.
Reuse the completed pass wherever the wording and context stay the same,
including when a draft is committed or published. Run a fresh pass on request.

## Modes

| Request | Behavior |
|---|---|
| `deslop <text>` or `deslop <file path>` | Read and rewrite; return the text followed by `Changes:` with one line per edit: `` `span` `` → `` `replacement` `` (or "cut"). If clean, return `Clean, no slop found.` |
| `deslop check <text or file path>`, or a review-only request | Report violations (including repeated caption/comment/bullet moulds, smart-quote mismatches, and clipped rhythm) and suggested fixes only; do not rewrite or change files. If clean, return `Clean, no slop found.` |
| `deslop comments <code file path>` | Audit and edit only comments and docstrings (`#`, `//`, `/* */`, triple-quoted docstrings) while keeping executable code tokens byte-identical. Cut comments that merely restate the next line, break uniform `"A/The <noun> <generic rule>"` templates by anchoring to the actual code condition or threshold, and keep the file's trailing-period convention. Flag unnatural identifier phrasing read-only without renaming symbols unless asked. |
| `deslop` before commit (no path given) | Audit prose in staged changes (`git diff --cached`), falling back to unstaged working-tree changes when nothing is staged, plus any supplied commit message draft. Report findings unless asked to edit files in place. |
| Explicitly edit or update a file | Apply prose edits to that file (or only the named section), then briefly summarize them. Do not write the change report into the file. Leave a clean file untouched and report that result. |
| Used within another drafting task, such as a customer incident update or commit message | Return only the draft in its intended format. Leave plain-text messages unfenced. Omit prefaces, audit notes, `Changes:`, clean-status messages, and follow-up offers even when the draft needs no edits. |

Choose the mode from the user's request. Naming a path alone reads the file;
an explicit request to edit it authorizes the write. A review-only request
takes precedence over the default rewrite behavior.

Claude Code: `/anti-slop:deslop`. Codex: `$anti-slop:deslop`. Antigravity: `/deslop`.

## Hard constraints

- Preserve exact meaning, scope, and claim strength. Never invent facts,
  numbers, names, citations, or causal links, and never blur numerical bounds,
  time windows, entity/category counts, or deliberately untested limits (even
  when asked to shorten).
- Edit prose only (or comments and docstrings only in `deslop comments` mode).
  Leave all non-prose spans byte-identical, including code, math, markup and
  citation tags, frontmatter/metadata, tables, paths, URLs, and direct quotes.
- The rewrite must not be longer than the original, except for words
  needed to move factual heading content into a grammatical body sentence.
- Keep technical and domain terms, even when a word also appears on the ban
  list. Replace slop, not domain vocabulary or phrasing you would merely write
  differently.
- When removing rhetorical contrast, keep the concrete behavior and any
  factual limitations. A denied or minimized label in the reveal is not
  a new fact to assert or a function to infer. Use it as a positive claim
  only when the source states that claim independently of the reveal.

## Ordering

When using `public-hygiene`, run `cold-read` and apply the author's
answers before this style pass. Run `leak-check` after this pass, on the
final text. If later edits add or change prose, repeat the affected checks.
