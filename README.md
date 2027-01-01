# VibeGate (`vibegate.py`)

One single zero-dependency Python file (under 450 lines) implementing an offload-first, 5-killer deterministic maintenance floor for solo builders.

**Scope:** Individuals and small teams with limited capacity to own long-term maintenance, for any kind of application. Skip it for throwaway spikes. Where organizational or enterprise requirements apply, those take precedence. VibeGate is an advisory maintenance gate, not a security or safety proof.

- **Full Decision Audit Trail & Rejected Ideas:** Read [`DESIGN_RATIONALE.md`](DESIGN_RATIONALE.md) before proposing any changes.
- **Strict Maintainer Gate for AI Agents:** Read [`AGENTS.md`](AGENTS.md) — agents are forbidden from self-modifying rules without explicit human sign-off.

## The 5 Objective 6-Month Killers
1. `active_fork` — Editing source inside an actively maintained upstream repo *(exempt in Adoption Mode for abandoned repos)*.
2. `raw_public_exposure` — Exposed to public internet without a narrow infra gate (local, LAN, Tailscale, Cloudflare Access, NPM RP).
3. `unoffloaded_adversarial_contract` — Custom scraping, unofficial APIs, anti-bot, or cookie/2FA auth instead of wholesale OSS offload.
4. `broken_foundation` — Touching upstream's private internal DB, or adopting an abandoned repo that fails to build today.
5. `custom_stateful_plumbing` — Building custom Postgres/MySQL/Redis/queue plumbing instead of flat files, SQLite, or an offloaded OSS backend.

## Usage
```bash
# Print the 5 killers
python3 vibegate.py --rubric

# Scaffold vibegate.json + SPEC.md in a project (AGENTS.md tripwire is opt-in)
python3 vibegate.py --init-project . --name "My Tool"
python3 vibegate.py --add-agents-tripwire .

# Deterministic drift scan (add --ci for silent-on-GREEN)
python3 vibegate.py --scan-dir .
python3 vibegate.py --scan-dir . --ci

# Inspect an upstream GitHub repo (archived status + OpenSSF Scorecard)
python3 vibegate.py --repo owner/name --repo-only
```
