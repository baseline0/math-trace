<!-- agentic-id: MT_DOCUMENTATION -->
<!-- doc-class: informational -->
<!-- lifecycle: all -->
<!-- authority: canonical -->
# Documentation

This directory contains math-trace documentation, organized by purpose.

## Directories

- **adr/** - Architecture Decision Records: long-term design decisions and the reasoning behind them. Read these for *why* the project is built the way it is.
- **guides/** - How-to guides: getting started, Typst linting and troubleshooting, Docker deployment, and the arXiv extraction workflow. Read these to *do* something.
- **research/** - Research notes and formal-verification requirements. Reference material that can go stale.
- **reviews/** - Recorded external reviews.
- **adr-notes/** - Implementation detail split out of the ADRs.
- **archived/** - Historical status documents, kept read-only for context.

## Root documents

- `EXTERNAL-REVIEW-GUIDE.md` - the procedure for the v1.0.0 external reproducibility review.
- `REFERENCE-CHECK-EVIDENCE.md` - the recorded output and scope of the last reference-check run.
- `community-registry.md` - the registered references and their domains.
- `PRECOMMIT.md` - how to install and run the pre-commit hooks.
- `hermes_prompt_contract.txt` - the Hermes prompt contract for the `tool-lit-review` literature workflow.

## Organization Principles

- **ADRs** are permanent - they document decisions that won't change.
- **Guides** are living - they should update as the project evolves.
- **Research** is reference material - it informs decisions but can become stale.
- **Archived** docs are read-only - they explain historical context.

If you're adding documentation:
1. Is it a decision that affects architecture? → `adr/`
2. Is it instructions on how to do something? → `guides/`
3. Is it analysis, market data, or planning? → `research/`
4. Is it a historical status document? → `archived/`
