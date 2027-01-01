---
name: vibegate-evaluator
description: Use when the user pitches a new personal tool, wants to fork, adopt, or self-host a repo, or asks whether something is worth building or maintaining. Checks five long-term maintenance killers, suggests Infra or Wholesale OSS offloads, and records the decision when building. Skip for throwaway experiments.
---

# VibeGate Evaluator v3.0.4 (Offload-First + Silent-Until-Red)

## Philosophy
1. **Offload First:** Push auth/exposure to access-restricted infra (local, LAN, Tailscale, Cloudflare Access, auth-gated NPM RP) and offload fragile backends wholesale to active OSS containers (pinned major tags). Only vibe-code the thin layer left over.
2. **Never gate throwaway exploration spikes:** If the user just wants to explore a technology without keeping it running long-term, skip the gate.
3. **Zero questionnaire fatigue:** Silently infer the 5 killers from the prompt (or `--scan-dir .` on an existing repo). Ask **at most 1** clarifying question if genuinely ambiguous. **Never compute verdicts in your head**—always run `scripts/vibegate.py`.
   - `GREEN`: Print the 1-line receipt. It means no killer was declared, not that the project is worth building. If the user only asked for an opinion, give the verdict and recommendation and write no files. If they already asked you to build, continue without asking again.
   - `RED`: Stop once with the script's 3-line 6-Month Obituary + offload pivot.

## Flow 1: Start a New Repo
1. Run the 5-killer floor (`yes` | `no` | `unknown`, fail-closed). Pass `--repo owner/repo` when an upstream repo is involved so live GitHub activity overrides false abandonment claims. If you can't confirm that an upstream is abandoned, or that it builds today, answer `unknown`. Evidence other than the GitHub API is fine. The example starts at `unknown` on purpose; replace each value with what you actually established:
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --repo owner/repo --json '{
     "name": "<Project Name>",
     "context": {"edits_upstream": "no", "upstream_abandoned": "no"},
     "killers": {
       "active_fork": "unknown",
       "raw_public_exposure": "unknown",
       "unoffloaded_adversarial_contract": "unknown",
       "broken_foundation": "unknown",
       "custom_stateful_plumbing": "unknown"
     }
   }'
   ```
2. Only if the user asked you to build or set up VibeGate: pass the **same `--json` payload** into `--init-project` so `vibegate.json` and `SPEC.md` persist the real answers (never omits or erases `RED` findings; pass `--force` only if intentionally replacing an existing `vibegate.json`):
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --init-project . --json '<same JSON payload>' [--repo owner/repo]
   ```
3. If you ran step 2, ask **once**: *"Add the 3-line VibeGate tripwire to this repo's `AGENTS.md`?"* If yes:
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --add-agents-tripwire .
   ```

## Flow 2: Retrofit an Existing Repo
1. Scan actual code first (surfaces scraping libs, untagged Docker images, and LOC even before `vibegate.json` exists):
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --scan-dir .
   ```
2. Combine scan ground truth + `README.md` / Compose files to run the 5-killer check via `--json` (with `--repo owner/repo` if forked/adopted). If you can't confirm that an upstream is abandoned, or that it builds today, answer `unknown`. Evidence other than the GitHub API is fine.
3. If `RED`, show the 3-line Obituary and ask whether to offload/refactor or record the triggered killers as accepted legacy risks in `SPEC.md`.
4. Only if the user asked you to build or set up VibeGate: run `--init-project . --json '<same JSON payload>'` (add `--repo owner/repo` if used in evaluation) and ask **once** to non-destructively append the 3-line tripwire to `AGENTS.md` (`--add-agents-tripwire .`).
