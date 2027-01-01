---
name: vibegate-evaluator
description: Offload-first, 5-killer deterministic maintenance floor for solo builders. Evaluates new ideas or retrofits existing repos with zero questionnaire fatigue (1-line GREEN receipt, 3-line RED Obituary, SPEC.md decision memory, and opt-in 3-line AGENTS.md tripwire).
---

# VibeGate Evaluator v3.0 (Offload-First + Silent-Until-Red)

Use this skill when the user pitches a new personal tool, wants to adopt an open-source repo, or asks to set up VibeGate on an existing repo.

## Philosophy
1. **Offload First:** Push auth/exposure to infra (local, LAN, Tailscale, Cloudflare Access, NPM RP) and offload fragile backends wholesale to active OSS containers (accepting the bloat, pinned major tags). Only vibe-code the thin layer left over.
2. **Never gate throwaway exploration spikes:** If the user just wants to explore a technology without keeping it running long-term, skip the gate.
3. **Zero questionnaire fatigue:** Silently infer the 5 killers from the prompt (or `--scan-dir .` on an existing repo). Ask **at most 1** clarifying question if genuinely ambiguous. **Never compute verdicts in your head**—always run `scripts/vibegate.py`.
   - `GREEN`: Print the script's 1-line assumption receipt and start building immediately.
   - `RED`: Stop once with the script's 3-line 6-Month Obituary + offload pivot.

## Flow 1: Start a New Repo
1. *(Optional)* Inspect upstream GitHub repo:
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --repo owner/repo --repo-only
   ```
2. Run the 5-killer floor (`yes` | `no` | `unknown`, fail-closed):
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --json '{
     "name": "<Project Name>",
     "context": {"edits_upstream": "no", "upstream_abandoned": "no"},
     "killers": {
       "active_fork": "no",
       "raw_public_exposure": "no",
       "unoffloaded_adversarial_contract": "no",
       "broken_foundation": "no",
       "custom_stateful_plumbing": "no"
     }
   }'
   ```
3. Scaffold `vibegate.json` + `SPEC.md`:
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --init-project . --name "<Project Name>"
   ```
4. Ask **once**: *"Add the 3-line VibeGate tripwire to this repo's `AGENTS.md`?"* If yes:
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --add-agents-tripwire .
   ```

## Flow 2: Retrofit an Existing Repo
1. Scan actual code first:
   ```bash
   python3 <skill_dir>/scripts/vibegate.py --scan-dir .
   ```
2. Combine scan ground truth + `README.md` / Compose files to run the 5-killer check via `--json`.
3. If `RED`, show the 3-line Obituary and ask whether to offload/refactor or record as accepted legacy risks in `SPEC.md`.
4. Run `--init-project . --name "<Repo Name>"` and ask **once** to non-destructively append the 3-line tripwire to `AGENTS.md` (`--add-agents-tripwire .`).
