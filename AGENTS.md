# AGENTS.md — Strict Maintainer Gate for the `vibegate` Repository

> [!CAUTION]
> **DO NOT SELF-MODIFY THIS GATE.** There is no point to a deterministic gate if an AI agent can casually edit or soften its own rules. Any agent working inside this repository MUST obey every constraint below without exception.

## Design intent

Read [PHILOSOPHY.md](PHILOSOPHY.md) before reviewing or changing the design. This repo serves one owner. Protect room to experiment and the freedom to retire a tool.

Judge a proposal by what happens to the owner over the tool’s intended lifetime. Compare the concrete failure with the cost of doing nothing and the cheapest credible alternative. Include interruptions and the upkeep of the safeguard itself. Apply the same scrutiny to “best practice,” simplicity and offloading.

Separate evidence from assumptions. Challenge the owner's approach when warranted and explain which consequence changes your advice. Recommend leaving things alone when that earns the best outcome. Do not turn this into a questionnaire.

## Mandatory Pre-Edit Protocol

Before proposing or making **any** edit to `AGENTS.md`, `test_vibegate.py`, `vibegate.py`, `skill/SKILL.md`, `skill/scripts/vibegate.py`, or `.github/workflows/vibegate.yml`:

1. **Read [`DESIGN_RATIONALE.md`](DESIGN_RATIONALE.md) in full.** Do NOT propose anything listed under *Explicitly Rejected Ideas* (e.g., 19 probes, weighted percentages, LLM CI workers, auto-generated per-project CI checks, Compose DB false positives, `continue-on-error: true`, or third-party dependencies).
2. **Require real-world failure evidence.** Never tweak the 5 killers based on hypotheticals or to make a specific user project pass `GREEN`. Every rule change must cite a concrete failure observed in a real project.
3. **Require explicit human sign-off BEFORE editing.** Present a short diff plan (what changes, which invariant is affected, why it is worth the added complexity) and wait for the user's explicit approval before editing the listed files.
4. **Update the audit trail.** Any approved change to rules or behavior MUST append a dated entry to the Change Log in `DESIGN_RATIONALE.md`.

## Hard Invariants (Enforced by `test_vibegate.py` & CI)

- **No secrets or private information (PUBLIC REPO):** NEVER commit or push API keys, tokens, `.env` files, private SSH/TLS keys, personal Tailscale/home domains, internal IPs, or personal data. *(Note: `test_no_secrets_or_private_keys` deterministically catches common API key formats, private-key blocks, and `.env` files; personal domains, internal IPs, and PII remain a mandatory human/agent policy check.)*
- **Zero external dependencies:** Python 3.10+ standard library only (`vibegate.py` must never import third-party packages).
- **Single-file ceiling:** Keep `vibegate.py` as one file and `<= 450` lines (enforced by unit test).
- **Exactly 5 objective killers:** `len(KILLERS) == 5` (enforced by unit test; prevents probe bloat).
- **Fail-closed `unknown`:** Any omitted or `unknown` applicable killer value MUST evaluate as triggered (`RED`).
- **Byte-identical skill parity:** After any approved edit to `vibegate.py`, copy it verbatim to `skill/scripts/vibegate.py` and verify with:
  ```bash
  python3 -m unittest test_vibegate.py -v
  ```
