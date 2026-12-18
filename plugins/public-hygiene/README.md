# public-hygiene

Documentation care and checks for public-facing text and deliverables:

- `doc-care` keeps project docs focused on their readers and aligned with
  tables, outputs, and paths. See [doc-care](#doc-care).
- `leak-check` audits internal-context leaks: local paths, run/experiment
  IDs, infra names, ticket IDs, private provenance, private working notes,
  private jargon, AI scaffolding, and raw markup in plain-text messages.
- `cold-read` finds context the audience lacks. See [cold-read](#cold-read).
- `package-check` scans folders, ZIP archives, notebooks, exported decks, and
  PDFs for non-prose leaks and packaging defects. See [package-check](#package-check).

`leak-check` has two layers:

- **`leak-check` skill** — inline audit for routine text (commit messages,
  README fragments). Quotes every offending span, names the category,
  proposes a fix. Applies fixes only on request; never invents facts to
  fill a redaction.
- **Fresh subagent reviewer** — a reviewer that keeps the draft read-only for
  high-stakes text (papers, release notes, public GitHub issues and PR
  descriptions, blog posts, whole READMEs and docs, slides and talk scripts).
  It uses the audience's field knowledge without private project context.
  Returns quoted findings and a BLOCK/PASS verdict;
  ambiguous terms come back as questions, never guesses.

Independent reviews are saved to temporary report files outside the source
tree. The response links the report and shows its verdict, preserving the
reviewer's quotes and findings. Reviewers may write only their designated
report; supplied drafts and companions are checked for changes. The harness
must permit that temporary write, which may require its normal permission
prompt or a writable scratch directory. A denied write leaves the check
incomplete. Reports can contain private spans: keep them out of source control.

Deliberate public history and design rationale are reviewed for concrete
disclosures. A genre label or prior publication does not exempt private
paths, infrastructure, glossary terms, or anonymity constraints.
Each finding needs evidence of private context, a publication restriction,
or unfinished working material. Unfamiliar names, informal tone, and missing
separate release approval alone do not establish a leak. An unmarked private
name can therefore escape detection; PASS does not establish release approval.

## Install

Claude Code:

```
/plugin marketplace add vcth4nh/agent-plugin-marketplace
/plugin install public-hygiene@vct-agent-plugins
```

Codex:

```bash
codex plugin marketplace add vcth4nh/agent-plugin-marketplace
codex plugin add public-hygiene@vct-agent-plugins
```

Antigravity (`agy`):

```bash
agy plugin install https://github.com/vcth4nh/agent-plugin-marketplace/tree/main/plugins/public-hygiene
```

Start a new session after installation. All three harnesses use the same
skills, rules, and reviewer instructions.

## Harness notes

- **Claude Code:** invoke `/public-hygiene:doc-care`,
  `/public-hygiene:leak-check`, `/public-hygiene:cold-read`, or
  `/public-hygiene:package-check`. The bundled `external-reviewer` and
  `cold-reader` agents provide the fresh reviews.
- **Codex:** invoke `$public-hygiene:doc-care`, `$public-hygiene:leak-check`,
  `$public-hygiene:cold-read`, or `$public-hygiene:package-check`. The review
  skills link the instructions for a fresh subagent to read, without
  inheriting the conversation.
- **Antigravity:** invoke `/doc-care`, `/leak-check`, `/cold-read`, or
  `/package-check`. The bundled `external-reviewer` and `cold-reader`
  subagents provide the fresh reviews.

On Claude Code 2.1.271 or later, the bundled reviewers use `omitClaudeMd`
to exclude initial user, project, and local instructions. Antigravity's
bundled reviewers set `inheritCustomizations: false` and
`inheritMcp: false` to exclude workspace rules, skills, hooks, and MCP
servers. Neither is a sandbox: managed policy and path-scoped
instructions can still load in Claude Code, and reviewers must not use
private definitions as evidence of what the audience knows. On any
harness, an unavailable fresh reviewer leaves the independent check
incomplete.

The bundled Claude reviewers default to Sonnet at medium effort. Codex
parents request GPT-6.1 Terra at medium effort when available.
Antigravity's bundled reviewers default to `model: inherit`; `pro`,
`flash`, and `flash_lite` are selectable per subagent call. Explicit
reviewer choices and enforced harness settings take precedence. Haiku and
Luna are options for bounded extraction or pattern checks; substantive
reviews go directly to the chosen reviewer. Difficult reviews can use more
effort or a stronger available model. These defaults are starting choices,
not a measured model ranking. See [reviewer selection](references/reviewer-models.md)
for fallback behavior and review constraints.

## doc-care

Use [doc-care](skills/doc-care/SKILL.md) for public or internal project docs,
including changes made during implementation. It checks what belongs in
each doc, where facts should be maintained, and whether prose and captions
match current tables, figures, outputs, CLI flags, and paths.

A review request returns findings and proposed edits. An edit request
applies the rules within that task's scope and reports each added line
with the reader who needs it.

For a standing instruction, reference the [rules](skills/doc-care/SKILL.md#rules)
from the agent instructions you normally load. Installing the plugin does
not modify those instructions.

## leak-check

```text
Leak check this commit message: <paste>
Leak check before commit
Leak check and fix this text: <paste>
Leak check paper/intro.tex          # high-stakes → fresh subagent reviewer
Is this update safe to email to our customers?
```

The reviewer receives any audience, venue, or sharing restrictions you
specify, including per-file rules when checking multiple deliverables at once
and work-in-progress placeholder allowances before finalization. Multi-file
reports include `SOURCE:` on each finding and list the checked files with the
verdict.

## Per-repo glossary (recommended)

Create `.agents/leak-glossary.md` (the `leak-check` skill offers to
scaffold it, and `cold-read` does not). These two skills fall back to an
existing `.claude/leak-glossary.md`:

```markdown
| Internal term | Public replacement |
|---|---|
| hydra         | the retrieval service |

## Never public (omit entirely, no replacement)
- gpu-node-07
```

Internal-column terms are leaks by definition. Without the file, the
`leak-check` audit still covers the generic categories. `cold-read` skips
the terms in this file, because `leak-check` handles them.

## cold-read

`leak-check` asks whether the audience may see a span. `cold-read` asks
whether the audience can understand it. It reads the text as its target
audience would, with only the text they can reach, and quotes each span
they could not resolve: a term nobody introduced, a number without its
base, a "we" or "the tool" with no clear referent, a quote with no source.
Each finding is a question for you, because only the author knows the
missing fact. When you answer and say "apply", it inserts your answers and
invents nothing.

Slides and documents get different standards:

- **Documents** must stand alone or resolve through the documents they
  link or name. The check reads those documents before it flags a term.
- **Slides** may leave facts to the speaker. A gap is fine when your script
  covers it by that slide: speaker notes in the deck, or a script file you
  name. Spoken callbacks in the script must also be introduced by that slide,
  and numbered slide cards must agree with the same-slide script. A slide that
  misleads on its own, such as a "we" that reads as your team when you mean
  the whole industry, must change on the slide.

The type comes from the file and your request. High-stakes text goes to a
fresh subagent reviewer with a limited handoff of audience-reachable text
and your stated constraints. Commit messages and short fragments get an
inline pass. The report names the audience the check assumed, so you can
correct it.

For a particular commit or PR, the handoff includes its exact diff and
relevant metadata visible to readers. If the target change is unclear,
the skill asks which change to review.

```text
Cold read talk/deck.md
Cold read talk/slides.tex talk/script.md   # deck plus script
Cold read README.md
Will readers follow this release note? <paste>
cold-read comprehension proposal.md
cold-read sequential guide.md             # experimental, text/Markdown
```

Two additional modes run only when requested:

- **Comprehension** adds a readback: the requested action when the document
  calls for one, and answers to your questions or a few questions about its
  main claims. Each answer cites the supporting passage. Ambiguous answers
  become context questions; informational text needs no call to action.
  The readback demonstrates an interpretation, not factual verification.
  It cannot supply the author answers required before applying a correction.
- **Sequential** is experimental. A fresh reviewer reads ordered text
  chunks, returning a first-read report before receiving the next chunk.
  A later definition
  cannot erase a first-use gap unless the text explicitly pointed to it.
  Slides retain their same-slide notes and script timing. Preparation uses
  a Python 3 helper to create temporary verbatim copies and leaves the
  source untouched. Each stage saves a checkpoint, and the parent must run
  the validator on its reserved output path before supplying the next chunk
  or requesting consolidation. The helper also assembles those records
  without rewriting them. A missing chunk, rejected checkpoint, or unavailable
  independent reader leaves the check incomplete.

Both modes require a fresh reviewer, including for short inputs. They may
be combined. Sequential reading adds tool calls; testing has not established
a reliability advantage over the ordinary audit. Its read trace must be checked to
verify that the reviewer followed the sequence. See the
[mode procedures](references/reader-modes.md) for supported inputs and
forward-reference handling.

## package-check

Use [package-check](skills/package-check/SKILL.md) on a folder, `.zip`,
`.ipynb`, `.pptx`, `.pdf`, or plain-text email draft before shipping or
submitting it. Its bundled Python 3 helper inspects container contents and
metadata read-only:

- Workspace, agent, and backup residue (`AGENTS.md`, `.claude/`, `.agents/`,
  `.local/`, `scratchpad/`, `backup*`, `__pycache__/`, `.pyc`, `.DS_Store`,
  `.env`).
- Local filesystem paths embedded in `.pyc` bytecode, `.pdf` files, or
  `.pptx` XML.
- Relative links in Markdown or notebooks that escape the deliverable root or
  target missing files.
- Jupyter notebook `metadata.execution` timestamps, non-standard virtualenv
  kernel names, non-consecutive `execution_count` values, empty trailing
  cells, and unfinished placeholder cells.
- Skipped slides (`show="0"`) left inside exported `.pptx` files, and raw
  Markdown syntax left inside plain-text deliverables (`--plain-text`).

```text
package-check dist/submission.zip
package-check report.ipynb
package-check --plain-text drafts/disclosure-email.txt
```

## Pipeline order

For project docs, apply `doc-care` during editing, then follow the
publication checks:

```text
cold-read -> answer its questions, apply -> deslop / academic-voice / spoken-voice -> leak-check -> package-check -> publish
```

Run `cold-read` while the author can still answer readers' questions.
Run `leak-check` on the final wording after any [style edits](../anti-slop/).
You can [reuse a completed review](references/report-delivery.md#reusing-a-review)
when its inputs still match. An email reviewed yesterday can go to the same
customers today under the same terms. Forwarding it to a new partner
changes the audience and calls for a fresh check.

## Scope

This plugin covers document placement, context leaks, missing context, and
non-prose deliverable metadata.
For actual secrets (keys, tokens), run [gitleaks](https://github.com/gitleaks/gitleaks)
or equivalent in CI. Never leave credentials to an LLM. The publication
checks have no rule-based commit hook yet; a commit-message denylist hook
is planned.

## Related reader workflows

- [Anthropic's doc-coauthoring](https://github.com/anthropics/skills/tree/main/skills/doc-coauthoring)
  supplies the reader-answer testing idea used in comprehension mode.
- [cold-read-gate](https://github.com/laurigates/claude-plugins/tree/main/agent-patterns-plugin/skills/cold-read-gate)
  motivates the requested-action check and publication-surface context.
- [cold-reader-skill](https://github.com/brendanlong/cold-reader-skill)
  motivates sequential exposure and recorded first-read observations.

These are related approaches, not dependencies. This plugin keeps separate
leak and context checks, slide/script timing rules, and corrections drawn
only from the author's answers.
