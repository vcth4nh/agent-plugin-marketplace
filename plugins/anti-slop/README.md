# anti-slop

Remove AI-slop tone from prose. Two skills, one shared ban list:

- **`deslop`** applies when drafting or revising written technical prose,
  such as a design note, report or paper section, customer incident update,
  README, PR description, or opted-in code comments (`deslop comments <file>`).
  Matches your voice when an optional per-repo samples file is present.
- **`spoken-voice`** for presentation slide text, speaker notes, and spoken
  talk or video scripts: breath-sized spoken flow, consistent contractions,
  spoken timing transitions, plain sentence-case slide headings, and
  slide-to-script alignment.

Both audit against [`references/ban-list.md`](references/ban-list.md) and
check the rewrite for lost or blurred facts, bounds, time windows,
deliberately untested scope limits, unsupported additions, clipped sentence
splits, and excessive editing. Meaningful uncertainty, clear cadence, and
useful explanations survive the edit. Factual negations, conditions, and
literal technical terms take priority over style patterns. Written rewrites
(`deslop`) cannot grow except where a claim moves out of a heading into the
body.

The audit covers dramatic framing, personification of tools, story-like
headings, empty boilerplate caveats, mixed smart/ASCII quotes in raw Markdown,
decorative mid-sentence bolding, and repeated caption or comment moulds.
Rewrites state observations and hypotheses directly, preserving factual
chronology, causal links, and uncertainty. Literal technical terms such as
"test harness" and conventional wording such as "the compiler reports" stay.

## Install

Claude Code:

```
/plugin marketplace add vcth4nh/agent-plugin-marketplace
/plugin install anti-slop@vct-agent-plugins
```

Codex:

```bash
codex plugin marketplace add vcth4nh/agent-plugin-marketplace
codex plugin add anti-slop@vct-agent-plugins
```

Antigravity (`agy`):

```bash
agy plugin install https://github.com/vcth4nh/agent-plugin-marketplace/tree/main/plugins/anti-slop
```

## Usage

```text
Deslop this README section: <paste>
deslop check <paste>                        # report violations, no rewrite
deslop comments src/crawler.py              # edit comments/docstrings only
deslop before commit                        # audit staged or working-tree prose
deslop paper/intro.tex                      # preserve math, citations, and bounds
spoken-voice talk/slides.md                 # natural spoken notes and plain slide labels
```

Claude Code uses `/anti-slop:<skill>`; Codex uses `$anti-slop:<skill>`; Antigravity uses `/<skill>`.

Standalone rewrites include a change report. Naming a file alone reads it
and returns a rewrite; asking to edit it applies the changes to the file
and returns a brief summary. Review-only requests leave files untouched.
Within a drafting task, each skill returns only the requested text.
For a customer incident update, that's the message customers will read.

File edits change prose only (or comments and docstrings only in
`deslop comments` mode). Non-prose spans (code, math, markup and citation
tags, frontmatter/metadata, tables, paths, URLs, and direct quotes) stay
byte-identical.

## Per-repo voice (optional)

Copy [`references/writing-samples-template.md`](references/writing-samples-template.md)
to `.agents/writing-samples.md` in your repo (an existing
`.claude/writing-samples.md` is used when the shared file is absent) and paste
2-3 paragraphs of technical prose you admire. `deslop` matches their rhythm
and concreteness, never their phrases. Keep the file private; do not republish
borrowed excerpts.

## ASD-STE100 output style (opt-in)

The plugin ships an [ASD-STE100](https://www.asd-ste100.org/) (Simplified
Technical English) output style for Claude Code replies only. It stays inert
until you select it: `/config` → Output style, or per repo in
`.claude/settings.json`:

```json
{ "outputStyle": "anti-slop:ASD-STE100" }
```

Not recommended for paper repos, because STE's uniform short sentences fight
paper rhythm.

## Pipeline order

When using [`public-hygiene`](../public-hygiene/), run `cold-read` and
apply the author's answers first, then `deslop` or `spoken-voice`, and finally
`leak-check` (plus `package-check` when shipping a folder, archive, or
notebook). Context answers can add prose, so the style and leak checks must
see those additions. Repeat the affected checks after later edits.

## Credits

- [petergyang/no-ai-slop](https://github.com/petergyang/no-ai-slop), prior
  art for slop-removal skills and checks for excessive compression and
  loss of the author's voice.
- [matsuikentaro1/humanizer_academic](https://github.com/matsuikentaro1/humanizer_academic),
  prior art for paper-prose preservation and rhythm checks.
- [blader/humanizer](https://github.com/blader/humanizer), a related skill
  with an explicit audit for added or dropped claims, separate embedded
  and file output modes, and protection for non-prose file content.
- [ASD-STE100](https://www.asd-ste100.org/), the Simplified Technical
  English specification.

All pattern text in this plugin is original wording; no upstream text is
copied.
