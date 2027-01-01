# VibeGate (`vibegate.py`)

I use VibeGate to catch maintenance work I tend to overlook when I’m excited about a project. I’ll pay for a service if it saves me repeated troubleshooting. I also want room to experiment without committing to keeping every prototype alive.

### Who this is for

I design this for myself. I publish it so others can read the reasoning and clone the repo. I decide what belongs here based on how it works in my own projects. I make no commitment to support other workflows.

The five checks run in one Python file using the standard library. I skip throwaway experiments and reassess before relying on them. The verdict is advisory and provides no security or safety guarantee.

- [What deserves to keep running?](PHILOSOPHY.md) explores attention, experimentation and the responsibilities a working prototype can create.
- **Full Decision Audit Trail & Rejected Ideas:** Read [`DESIGN_RATIONALE.md`](DESIGN_RATIONALE.md) before proposing any changes.
- **Strict Maintainer Gate for AI Agents:** Read [`AGENTS.md`](AGENTS.md) — agents are forbidden from self-modifying rules without explicit human sign-off.

## The 5 Maintenance Killers
1. `active_fork` — Editing source inside an actively maintained upstream repo *(exempt in Adoption Mode for abandoned repos)*.
2. `raw_public_exposure` — Exposed to public internet without restricted or authenticated access (local, LAN, Tailscale, Cloudflare Access, auth-gated NPM RP).
3. `unoffloaded_adversarial_contract` — Custom scraping, unofficial APIs, anti-bot, or cookie/2FA auth instead of wholesale OSS offload.
4. `broken_foundation` — Touching upstream's private internal DB, or adopting an abandoned repo that fails to build today.
5. `custom_stateful_plumbing` — Building custom Postgres/MySQL/Redis/queue plumbing instead of flat files, SQLite, or an offloaded OSS backend.

## Usage
```bash
# Print the 5 killers
python3 vibegate.py --rubric

# 1. Evaluate: replace each "unknown" with yes or no once you have checked it
ANSWERS='{
  "name": "My Tool",
  "context": {"edits_upstream": "no", "upstream_abandoned": "no"},
  "killers": {
    "active_fork": "unknown",
    "raw_public_exposure": "unknown",
    "unoffloaded_adversarial_contract": "unknown",
    "broken_foundation": "unknown",
    "custom_stateful_plumbing": "unknown"
  }
}'
python3 vibegate.py --json "$ANSWERS"

# 2. Save the same answers to vibegate.json + SPEC.md (AGENTS.md tripwire is opt-in)
python3 vibegate.py --init-project . --json "$ANSWERS"
python3 vibegate.py --add-agents-tripwire .

# Deterministic drift scan (add --ci for silent-on-GREEN)
python3 vibegate.py --scan-dir .
python3 vibegate.py --scan-dir . --ci

# Inspect an upstream GitHub repo (archived status + OpenSSF Scorecard)
python3 vibegate.py --repo owner/name --repo-only
```

**Reading the output:** `unknown` counts as RED. GREEN means no killer was declared in your answers, not that the project is worth building. No output from `--ci` does not mean GREEN: without a `vibegate.json`, nothing was evaluated. A drift warning means the scan disagrees with your saved answers, so recheck them.

Reassess a prototype before you start depending on it. For example, before scheduling a manual export, check what happens if it misses a run and whether you still need the scheduler.

With `--scan-dir`, explicit `--json` answers apply to both evaluation and drift detection for that run. Saved answers stay intact. A temporary RED with an existing baseline prints a reminder (also in `evaluation.baseline_notice` for JSON output). The next plain scan still uses the saved file. Choose either `--spec` or `--json` when specifying answers.

To initialize from another assessment use `python3 vibegate.py --init-project DIR --spec PATH`. Initialization reports whether saving succeeded. Run `python3 vibegate.py --scan-dir DIR --strict` for the verdict. Only use `--force` to intentionally replace saved answers. Existing `SPEC.md` files are preserved. Record explicitly accepted exceptions there. Acceptance leaves the risk visible as RED.
