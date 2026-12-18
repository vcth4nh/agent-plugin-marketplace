---
name: spoken-voice
description: Use when drafting, revising, or reviewing presentation slide text, speaker notes, or spoken talk and video scripts, or when the user asks to make a script sound natural aloud, add personality to slides, or tighten slide headings and labels.
---

# Spoken Voice

Write and revise slide copy and spoken talk scripts so they read cleanly on
screen and sound natural when spoken aloud.

Resolve bundled links relative to this file's directory.

## Workflow

1. Read the [ban list](../../references/ban-list.md). Keep all bans on AI
   vocabulary, em dashes (`—`), contrast reveals ("It's not X, it's Y"),
   faux-insight setups, tool personification, importance puffery, and
   rhetorical Q&A gimmicks ("Do detectors work? Spoiler: No.", "Short answer:
   no."). Apply the spoken and slide rules below where talk delivery differs
   from written documents.
2. Separate **on-slide text** from **spoken script / speaker notes** and
   audit each surface under its own rules:
   - **Spoken script / speaker notes:**
     - Allow explicit section and timing transitions that orient listeners
       ("That wraps up the paper's findings, so for the last two minutes I'll
       share two shortcomings and one follow-up study"). Unlike written docs,
       listeners cannot see upcoming headings.
     - Allow candid first-person analytical reactions grounded in the source
       facts ("which is ironic, since the paper cites Etsy without crawling
       it") instead of flattening everything into impersonal abstract prose.
     - Use natural spoken contractions (`don't`, `isn't`, `we're`, `I'd`)
       consistently from the opening slide to the end; avoid dropping into
       stiff `do not` / `does not` phrasing after Slide 1.
     - Size sentences to a comfortable speaking breath (typically 12-25
       words). Split 35+ word table-recitation sentences and let the slide
       carry dense numeric matrices, while connecting choppy 5-8 word
       staccato pairs with natural spoken bridges (`and`, `so`, `because`,
       `while`).
     - Vary visual pointers across slides instead of repeating `"Look at
       Figure..."` on consecutive slides, gloss cryptic chart labels aloud
       (`"two apps, labeled AS1 and PS1 on the chart"`), and unpack awkward
       noun stacks into speakable phrases.
   - **On-slide headings and labels:**
     - Use plain sentence-case topic headings (`"The problem of physical
       spying"`, `"Shortcomings in the lab tests"`), never `Topic: punchline`
       slogans or dramatic reveals, unless the user specifies Title Case.
     - Avoid explanatory parentheses `()`, semicolons `;`, and `·` separators
       in slide bullets, cards, and chart labels. Fold needed qualifiers into
       plain wording (`"58 devices ~ 36%"`, `"Filtering to relevant
       products"`), keeping parentheses only for citations, identifiers, or
       slide part counters (`(1/2)`).
   - **Slide-to-script alignment (when both are present):**
     - Ensure spoken numbers match the visual groupings on the slide (if the
       slide shows `50%` and `21%`, speak those numbers or bridge the sum
       explicitly rather than saying `"over 70 percent"` cold).
     - Ensure every numbered card or main claim on a slide is addressed in
       that slide's script, and introduce unfamiliar mechanisms on the slide
       where they first appear before calling back to them on a later slide.
3. Rewrite only what the rules and requested scope require. Compare against
   the source to ensure no technical facts, conditions, negations, or
   untested scope limits were lost or invented. When a target speaking
   duration is stated, report word counts per section at ~130-140 words per
   minute (including `[PAUSE]` cues at major transitions).
4. Return the result according to the mode below.

## Modes

| Request | Behavior |
|---|---|
| `spoken-voice <text>` or `spoken-voice <file path>` | Read and rewrite; return the text followed by `Changes:` with one line per edit: `` `span` `` → `` `replacement` `` (plus section word/time summary if a duration target applies). If clean, return `Clean, no slop found.` |
| `spoken-voice check <text or file path>`, or a review-only request | Report violations, choppy/breathless lines, and slide-to-script mismatches with suggested fixes; do not rewrite or change files. If clean, return `Clean, no slop found.` |
| Explicitly edit or update a file or deck | Apply edits only to the requested surface (script only, slides only, or both), then summarize the changes and word-count pacing. Do not write the change report into the file. |
| Used within another drafting task | Return only the requested slide text or script in its intended format, with no prefaces, audit notes, or `Changes:` block. |

Choose the mode from the user's request. Naming a path alone reads the file;
an explicit request to edit it authorizes the write. A review-only request
takes precedence over the default rewrite behavior.

Claude Code: `/anti-slop:spoken-voice`. Codex: `$anti-slop:spoken-voice`. Antigravity: `/spoken-voice`.

## Hard constraints

- Preserve meaning and facts. Never invent results, numbers, baselines, or
  critiques to fill speaking time.
- Leave all non-prose spans byte-identical, including code, math, markup and
  citation tags, slide layout directives/frontmatter, tables, paths, URLs, and
  direct quotes.
- Unlike written `deslop`, a spoken script may expand slightly when unpacking
  dense table shorthand or noun stacks for listeners or meeting a stated
  speaking-time target, using only facts already present in the source or
  companion material. On-slide labels must not grow beyond their layout
  budget.

## Ordering

When using `public-hygiene`, run `cold-read` on the slides and script first
and apply the author's answers, then `spoken-voice`, and finally `leak-check`
on the final wording.
