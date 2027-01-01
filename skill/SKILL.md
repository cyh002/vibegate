---
name: vibegate-evaluator
description: Use when the user pitches a personal tool, starts relying on a prototype, wants to fork, adopt, or self-host a repo, or asks whether something is worth building or maintaining. Checks five long-term maintenance killers, suggests Infra or Wholesale OSS offloads, and records the decision when building. Skip for throwaway experiments.
---

# VibeGate Evaluator v3.0.6 (Offload-First + Silent-Until-Red)

## My priorities
Protect my future attention. I can judge why I want a tool more easily than I can spot what I’ll have to fix later. Push back briefly on my proposed approach when a simpler option meets the goal. I’ll consider paying for fewer interruptions. Show me which recurring task the money buys away. Leave the final trade-off to me.

## Before committing
- Infer the outcome and lifetime. Ask at most one clarification, only if it changes the advice. “Is this a one-off, useful until a deadline, or something you’ll depend on?”
- Skip throwaway experiments. If a blocker is uncertain, suggest the cheapest reversible test. Run it only within the user's authorization. Protect important data even for one-off tasks.
- Before a prototype becomes routine (e.g. scheduling it or retiring a fallback), use Flow 2. Challenge unnecessary services even on GREEN. Prefer restricted access and maintained backends for fragile integrations. Count the upgrades and recovery work they leave behind.
- Infer the five answers from evidence. Always run `scripts/vibegate.py` for verdicts. For advice alone, write nothing.
  - GREEN means no killer was declared. Print the receipt and recommendation. Continue an authorized build without asking again.
  - RED means stop once. Summarize the findings in plain language, distinguishing unknowns from confirmed risks. Explain what the owner would have to do later and offer a simpler alternative, a throwaway experiment, or accepting known upkeep. Never infer consent or change a true answer to `no`.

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
2. Combine scan evidence + `README.md` / Compose files to run the 5-killer check via `--scan-dir . --json` (with `--repo owner/repo` if forked/adopted). If you can't confirm that an upstream is abandoned, or that it builds today, answer `unknown`. Evidence other than the GitHub API is fine.
3. Relay any unchanged-baseline notice. When authorized to record an accepted exception, put the decision in `SPEC.md`. It remains RED.
4. For existing baselines, leave saved answers intact unless explicitly asked to replace them. For first-time setup requested by the user: run `--init-project . --json '<same JSON payload>'` (add `--repo owner/repo` if used in evaluation) and ask **once** to non-destructively append the 3-line tripwire to `AGENTS.md` (`--add-agents-tripwire .`).

The [project philosophy](https://github.com/cyh002/vibegate/blob/main/PHILOSOPHY.md) is optional for everyday evaluations. Read it before reviewing or changing VibeGate’s design.
