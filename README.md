# anchor-prose-check

Deterministic, zero-dependency Python verifier and open Agent Skill (`SKILL.md`) for **English and Romanian** LLM-assisted prose editing.

When using LLMs to rewrite emails, letters, complaints, or technical prose into natural human language, models frequently drift on critical details: changing a date or currency figure, paraphrasing a verbatim quote, upgrading a hedged suspicion (`"may have"`) into an unproven assertion (`"definitely forged"`), dropping a negation, or softening a firm message with unsolicited apologies.

`anchor-prose-check` compares an original draft against an edited version and deterministically verifies:

- **Factual anchors:** currency amounts (`£`, `€`, `$`, `RON`, `EUR`, `GBP`, `USD`), percentages, durations, dates, times, reference codes (`INV-88412`, `nr. 104`), URLs, verbatim quotes (`"..."` and `„...”`), and mid-sentence proper names/organizations.
- **Language preservation:** catches unrequested Romanian ↔ English switches unless `--allow-translation` is explicitly passed.
- **Epistemic fidelity:** ensures hedges/suspicions (`suspect`, `may have`, `bănuiesc`, `ar fi putut`) are never silently escalated into certainty.
- **Negation & tone guards:** flags dropped negations, unrequested emoji injection, unsolicited apologetic softening, and residual EN/RO AI clichés.
- **Minimal-edit discipline:** `--mode minimal` verifies token similarity stays ≥ 65% for light proofreading.

## Installation

Requires Python 3.9+ (standard library only, zero third-party dependencies).

```bash
pip install -e .
```

## CLI Usage

```bash
anchor-prose-check check original.txt edited.txt
anchor-prose-check check original.txt edited.txt --mode minimal
anchor-prose-check check original.txt edited.txt --allow-translation
```

Exit code is `0` when no errors are found and `1` when any anchor, negation, language, or epistemic guard fails.

## Python API

```python
from anchor_prose_check import check_pair

errors, warnings = check_pair(original_text, edited_text, mode="balanced")
```

## Agent Skill

The repository also ships an open Agent Skill definition at [`skill/SKILL.md`](skill/SKILL.md) usable with Claude Code and other `SKILL.md`-compatible coding agents.

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
