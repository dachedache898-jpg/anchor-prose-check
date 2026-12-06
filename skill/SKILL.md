---
name: anchor-prose-check
description: Natural writing editor & deterministic anchor-preservation verifier for English and Romanian texts. Removes AI clichés while guaranteeing exact preservation of dates, amounts, references, quotes, negations, and epistemic uncertainty.
---

# Anchor Prose Check (EN + RO)

Use this skill when editing, polishing, or humanizing English or Romanian emails, messages, letters, or technical documents without risking silent factual drift.

## Core Guarantees

1. **Zero invented facts:** Never add dates, amounts, excuses, URLs, or quotes absent from the source.
2. **Exact anchors preserved:** Dates, times, currencies, percentages, durations, reference numbers, URLs, verbatim quotes, and proper names/organizations stay verbatim.
3. **Epistemic accuracy:** Uncertainty (`suspect`, `may have`, `bănuiesc`, `ar fi putut`) stays uncertain; verified facts stay factual.
4. **No AI slop:** Remove robotic templates (`I hope this email finds you well`, `It is important to note that`, `Sper că acest mesaj te găsește bine`, etc.) while keeping the author's voice and firmness.
5. **Deterministic CLI gate:** Run `anchor-prose-check check original.txt edited.txt` (add `--mode minimal` for light proofreading or `--allow-translation` when translating).
