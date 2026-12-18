# agent-plugin-marketplace

Public agent skills and plugins by [@vcth4nh](https://github.com/vcth4nh).

## Install

Claude Code:

```
/plugin marketplace add vcth4nh/agent-plugin-marketplace
/plugin install <plugin-name>@vct-agent-plugins
```

Codex:

```bash
codex plugin marketplace add vcth4nh/agent-plugin-marketplace
codex plugin add anti-slop@vct-agent-plugins
codex plugin add public-hygiene@vct-agent-plugins
```

Antigravity (`agy`):

```bash
agy plugin install https://github.com/vcth4nh/agent-plugin-marketplace/tree/main/plugins/anti-slop
agy plugin install https://github.com/vcth4nh/agent-plugin-marketplace/tree/main/plugins/public-hygiene
```

Start a new session after installation. Both plugins share
harness-agnostic instructions with brief Claude Code, Codex, and
Antigravity notes in each skill.

Claude Code invokes skills with `/plugin-name:skill-name`; Codex uses
`$plugin-name:skill-name`; Antigravity uses `/skill-name`.
Natural-language requests work in all three.

## Plugins

| Plugin | Version | Description |
|---|---|---|
| [`anti-slop`](plugins/anti-slop/) | 0.3.4 | Remove AI-slop tone from prose with `deslop` (engineering) and `academic-voice` (papers). Supports standalone rewrites, file edits, and use within drafting tasks; includes a Claude Code-only ASD-STE100 output style. |
| [`public-hygiene`](plugins/public-hygiene/) | 0.5.0 | `doc-care` keeps project docs focused; `leak-check` finds internal-context leaks, and `cold-read` finds missing context, with optional comprehension testing and experimental sequential reading. |
