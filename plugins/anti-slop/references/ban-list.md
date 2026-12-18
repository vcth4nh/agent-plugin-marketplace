# Ban list (all prose)

The patterns below are examples of each class, not the full boundary. Judge
borderline text by one test: would an experienced human editor cut it?
Factual meaning, explicit negations, and conditions take priority over a
style pattern. A banned word stays when it has a literal technical meaning,
such as "test harness", "robust regression", or "loss landscape"; general praise
such as "robust method" is still subject to the ban.

## Banned constructions
- Contrast reveals: "It's not X. It's Y." and softened variants ("This isn't
  about X — it's about Y", "not just a cache").
  Remove rhetorical staging while retaining substantive distinctions;
  a factual denial or limitation is not disposable emphasis.
  Preserve the author's stated intent and what they do or do not recommend;
  these can limit the claim even in conversational prose.
- Colon reveals: "The best part: ...", "The result: ..."
- Punchy lines, at any position: a short sentence or a verbless fragment that
  adds emphasis and no fact ("No guesswork.", "The future is already
  here."). Cut it. If it holds a fact, write the fact as a full sentence:
  "Two crashes. One root cause." → "Both crashes have one root cause."
- Faux-insight setups: "what nobody tells you", "the secret is", "here's what
  most people miss".
- Throat-clearing openers: "Here's the thing", "Let's be honest", "In today's
  fast-paced world".
- Summary-restatement endings: a closing that repeats what the text just said
  ("In summary, ...") on anything shorter than a page.
- Rhetorical questions as transitions: "So what does this mean?"
- Announced structure: "In this section we will..." — write the content
  instead.
- Clipped sentence splits: chopping one connected step or thought into
  staccato micro-sentences with a detached pronoun restart ("Each side checks
  the MAC. It verifies the signature." → "Each side checks the MAC and
  verifies the signature."), or stranding bare one-clause lines before and
  after an equation with no connective phrasing. Join related steps with
  everyday connectors (`and`, `so`, `because`, `while`, `which`) when the
  source supports that link.
- Repeated sentence or caption moulds: casting adjacent list items,
  figure/table captions, or code comments from one fixed template (such as
  "**Full sentence.** Explanation." on every bullet, or identical opening
  formulas across captions). Vary structure to fit what each item says.

## Banned vocabulary (unless quoting someone)
delve, seamless, robust, comprehensive, landscape, leverage (as a verb),
utilize, foster, harness, showcase, crucial, pivotal, testament to,
underscores, game-changer, game-changing, cutting-edge, elevate,
"in the realm of".

## Banned rhetoric
- Dramatic framing: turn discoveries, failures, and corrections into direct
  observations rather than a story of blame, betrayal, or revelation.
  "We blamed the dictionary" → "We attributed this to the dictionary". Preserve who
  held the hypothesis, any later correction, failed or discarded runs,
  negative results, and stated causal links. A suspicion is not a confirmed
  cause. Factual chronology and first-person accounts are allowed.
- Personification: replace human motives or deception attributed to tools
  with the behavior the source establishes. "A harness that was lying" →
  "a harness that gave misleading results". Do not invent the failure
  mechanism or drop a stated absence of warnings. Conventional technical
  verbs such as "AFL++ found", "the compiler reports", and "the server
  rejects" are allowed.
- Importance puffery: adjectives that assert significance instead of showing
  it ("a pivotal advance").
- Weasel attribution without a citation: "experts agree", "studies show",
  "it is widely known".
- Uniform triads and list padding: "fast, simple, and powerful" where one
  concrete claim would do.
- Hedging stacks: two or more qualifiers on one claim ("could potentially
  help enable").
- Empty boilerplate caveats: generic qualifications that state no concrete
  condition ("assuming a secure implementation and correct code", "the risk
  depends on the configuration" without explaining how). Cut them or state
  the specific condition that changes the claim. Deliberately untested paths
  and stated scope limits ("we did not test FTP, so the connected equipment
  remains unknown") are facts, not boilerplate: keep them.
- Stiff negations in everyday prose: bookish inversions such as "found
  neither bug" or repeated "neither ... nor" where plain phrasing ("found no
  bugs", "didn't find either bug") fits the document's register.

## Headings
A heading names its topic and stops: "Enumeration methodology", "How we
enumerated". A short status tag may follow, such as "(optional)". Claims,
reasons, and previews go in the body.
Apply these rules to bold lead-in labels in list items too.
- Story-like headings that stage an origin, setback, or reveal: name the
  topic or event instead. "Step 0: the failure that started it" → "Step 0:
  Initial failure". Keep numbering that identifies procedure steps or the
  document's chronology; preserve factual triggers and dependencies in
  the body.
- A tail after the topic (in parentheses, after a dash or a colon) that adds
  only a slogan, decorative contrast, or preview: cut it. "How we enumerated
  (method, not guesswork)" → "How we enumerated". "How we found the bugs — the reasoning,
  step by step" → "How we found the bugs".
- A tail that holds a claim, condition, or factual contrast: move it into
  the first body sentence and preserve its relationship. When a judgement
  is followed by its reasons, a dash or comma can carry the causal link:
  write it as "because" or "so". Do not add causality to a mere list or
  condition. "Binary file formats (highest value — custom parsers, integer
  math)" → heading "Binary file formats", first sentence "These formats have the highest value
  because of their custom parsers and integer math."

## Punctuation and formatting
- Em dash (—, or `---` in LaTeX source): use a comma. Where a comma would
  join two full sentences or make a list unclear, use a spaced hyphen ( - )
  or a natural conjunction rather than a period split that leaves a clipped
  sentence.
- Mid-sentence colons: when a colon appends an explanation, consequence,
  or clipped summary, rewrite as connected clauses or complete sentences.
  For example, flag "The headless user agent says HeadlessChrome, which
  Usercentrics treats as a bot: no dialog, every service on".
  Make the appended facts grammatical; do not just swap in a dash, put
  a period before a fragment, or chop the sentence into a detached "It ..."
  restart when a conjunction (`and`, `so`, `because`, `which`) connects the
  clauses cleanly. Preserve the original relationship, using "so" or
  "because" only when the source supports causality.
  Keep colons introducing explicit lists ("Supported formats: JSON, CSV")
  or quotations, and colons in technical notation or protected spans.
- Mixed smart quotes in raw Markdown or plain text: curly quotes or
  apostrophes (`’`, `“”`) in prose alongside straight ASCII quotes (`'`, `"`)
  in math or inline code. Use straight ASCII quotes in Markdown and
  plain-text prose unless the file already uses typographic quotes
  consistently throughout.
- Decorative mid-sentence bolding: bolding ordinary answer words or phrases
  inside a sentence ("in her **third message**", "checks **two signatures**").
  Reserve bold for headings, structured lead-in labels, UI elements, or
  explicit term definitions established by the document's format.

## Replacement principle
Cut, or replace with a concrete, checkable statement. The rewrite must not
grow, except for words needed to move factual heading content into a
grammatical body sentence. Never pad or remove a fact to meet the limit.

Before finishing, compare the source and rewrite for excessive editing and
clipped cadence. Keep meaningful uncertainty, deliberately untested scope and
unknown outcomes, the author's clear cadence, and explanations that help the
reader follow the claim. Rejoin consecutive short declarative sentences when
an edit made the rhythm choppy or repetitive. Leave sound passages alone; do
not compress them merely to shorten the draft or make every paragraph sound
alike. These checks preserve voice within the factual and style constraints
above; they do not excuse a listed pattern or add a new opinion.
