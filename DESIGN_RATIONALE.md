# VibeGate Design Rationale & Decision Audit Trail

[PHILOSOPHY.md](PHILOSOPHY.md) explains the values behind these decisions and where human judgment belongs.

> **Purpose of this document:** This is the complete, intentionally verbose audit trail of *why* VibeGate exists, *how* every rule was reached, and *which ideas were deliberately rejected*. Any human or AI agent proposing a change to `vibegate.py` or `skill/SKILL.md` **must read this entire document first** so we do not re-introduce rejected bloat, soften hard boundaries, or repeat mistakes we already solved.

---

## 1. The Core Problem (Origin Story)

As a solo builder running a "one-person software factory" (building custom tools primarily for myself, such as an Android TV launcher, personal dashboards, or LLM gateway plugins), AI coding agents make **initial creation** cheap—which creates a dangerous **optimism trap**:

1. I pitch a cool idea and believe it's easy because AI can write the code quickly.
2. The AI agent nods along optimistically and builds it.
3. **5–6 months later**, upstream APIs shift, scrapers break silently, dependencies rot, or security patching becomes a chore.
4. The project becomes **abandonware**, meaning I wasted weeks for near-zero long-term ROI and was unfair to my future self.

**The goal of VibeGate:** Establish a **deterministic maintenance floor** that stops me from building future-self traps, *without* creating questionnaire fatigue, over-engineered security boilerplate, or maintenance burden inside the gate itself.

---

## 2. Foundational Mental Model: Offload First, Code Second

A central breakthrough in designing VibeGate is that **you do not solve maintenance risk by coding harder around it—you solve it by offloading the fragile parts**:

### Lever A: Infra Offload (Delete Code Instead of Hardening It)
* Exposing a personal app directly to the public internet forces you to write and maintain custom auth, session handling, rate limiting, input hardening, TLS, and indefinite CVE patching. The coding and breakage effort far outweighs the benefit for a single user.
* **Decision:** Personal development assumes **narrow access** via local hardware, LAN, **Tailscale**, **Cloudflare Access**, or a locked-down **Nginx Proxy Manager (NPM) Reverse Proxy**.
* **Separation of Gates:** *Personal development* is one gate; *publishing to the public internet* is a completely separate gate outside VibeGate. Do NOT merge them, and do NOT force an agent to write enterprise auth frameworks for a single-user tool behind Cloudflare Access or Tailscale.

### Lever B: Wholesale OSS Offload ("Accept the Bloat to Kill Maintenance")
* Early drafts penalized "heavy dependencies" and external containers. **We reversed that.**
* **Rationale:** RAM and Docker image size are cheap; personal maintenance time is expensive. If a fragile capability (scraping, OAuth sync, media transcoding, RSS aggregation, LLM routing, document indexing) is already solved by an **actively maintained open-source repo** (e.g., `Jellyfin`, `Paperless-ngx`, `LiteLLM`, `RSSHub`, `changedetection.io`), **use it wholesale—bloat and all.**
* **Encapsulation Rule:** Never edit the wholesale backend's source code or touch its private database. Talk to it through a thin adapter over its stable external interface (REST/CLI/webhook). Pin major Docker tags (never `:latest`) and keep each personal tool coupled to **1–2 wholesale backends max** to prevent "glue sprawl."

### Lever C: Adoption Mode (Forking a *Dead* Repo ≠ Forking an *Active* Repo)
* **Active Upstream + In-Tree Fork = HARD STOP (`active_fork`).** Every upstream security/feature patch causes endless merge conflicts.
* **Abandoned / Archived Upstream + In-Tree Fork = `ADOPTION_MODE`.** Because there are no active maintainers left, merge-conflict risk drops to zero. Vibe-coding directly inside a dead repo is viable **if and only if**:
  1. You actually need it.
  2. You accept **Hard Detach** (zero future upstream security patches → keep it strictly local or behind Tailscale / Cloudflare Access / NPM RP).
  3. **The adopted repo builds and runs cleanly today** (`broken_foundation` veto if dead dependencies/broken toolchains block day-1 builds).
  4. Codebase size (`> 15,000 LOC`) is **not** a hard veto—AI can navigate large repos as long as they compile today and stay behind narrow access.

---

## 3. Why We Built VibeGate (GitHub Research Summary)

Before writing code, we researched existing open-source tools on GitHub:
* **`ossf/scorecard`** & **`ossf/criticality_score`** & **`ecosyste-ms/oss-metrics`**: Evaluate *upstream supply-chain hygiene and ecosystem activity*—useful as an **input** (we query `api.scorecard.dev` in `--repo`), but they do not evaluate *your* custom layer's maintenance burden.
* **`debtmap` / `skylos` / `Sentinel`**: Post-hoc static code analyzers that run *after* you've already written the codebase and incurred the debt.
* **Prompt-only AI skills (e.g., `technical-debt-auditor`)**: Pure Markdown checklists with no deterministic engine—vulnerable to **AI drift** and optimism bias.

**Conclusion:** No existing repo provided a deterministic, zero-dependency, pre-build maintenance floor tailored to a solo builder.

---

## 4. Evolution History & Rejected Ideas (DO NOT RE-INTRODUCE!)

### v1.0 → v2.0: Killed Subjective Scales (Anti-Classification Drift)
* **What v1.0 had:** 8 dimensions scored on a `1–4` scale with weighted percentages.
* **Why we killed it:** Even when the math is deterministic, letting an excited human or optimistic AI choose between "Level 2" and "Level 3" re-introduces classification drift.
* **What replaced it:** Concrete binary **`yes` / `no` / `unknown`** factual checks, **fail-closed** (`unknown` is treated as `yes` until verified).

### v2.0 → v3.0: Killed the 19-Probe Questionnaire (Anti-Fatigue)
* **What v2.0 had:** 19 binary probes (ROI pre-gate, OS expiry, machine recovery, soft-risk AI discounts, weighted percentages, JSONL decision logs, ADRs).
* **Why we killed it:**
  1. **Questionnaire fatigue:** If an agent stops and asks 19 questions (or acts as a human approval gate), I will say *"shut up and just build it"* and disable the tool.
  2. **Non-deterministic estimates:** Probes like *"will this take >1 weekend?"* are pure guesswork—every 3-week abandonware project starts as a "weekend idea."
  3. **AI-solvable soft risks don't deserve gating:** LLM model ID swaps are a 5-second config change; small UI rewrites are disposable with AI; local hardware sideloading (Android TV / Linux) has no App Store gatekeeper.
* **What replaced it:** **The 5 Objective 6-Month Killers** (`active_fork`, `raw_public_exposure`, `unoffloaded_adversarial_contract`, `broken_foundation`, `custom_stateful_plumbing`), inferred silently by the AI (asking **at most 1** clarifying question if genuinely ambiguous):
  * **`GREEN`:** Prints a **1-line assumption receipt** (`VibeGate v3.0.0: GREEN [no active fork | local/narrow-gate | ...]`) so silent AI optimism is immediately visible in 1 second without slowing me down.
  * **`RED`:** Interrupts **once** with a **3-line 6-Month Obituary** (why it dies → Infra or Wholesale OSS offload pivot → pivot or build as a throwaway spike?).

### v3.0 → `/no-slop` Collapse: Killed Ceremony & Fixed 5 Real Bugs
A skeptical audit of v3.0 exposed 5 defects we immediately fixed:
1. **Collapsed 1,886 lines across 11 files into one single ~397-line `vibegate.py`:** Removed 6-module boilerplate, SHA-256 `fingerprint`, `evaluated_at`, `EXAMPLES` dict, and an 817-line copy-pasted bundle that could drift out of sync. `test_vibegate.py` now enforces byte-identical parity between `vibegate.py` and `skill/scripts/vibegate.py`.
2. **Removed Compose DB false positive in `drift.py`:** Flagging `postgres`/`redis` in `docker-compose.yml` contradicted Wholesale OSS Offload (where Paperless-ngx or Immich legitimately owns its own Postgres container). Drift scanning now checks only **scraping libs in your manifests**, **unpinned `:latest` Docker tags**, and **`> 15,000` LOC**.
3. **Removed `continue-on-error: true` from CI:** Swallowing all errors meant a missing `vibegate.py` crashed silently and looked `GREEN`. Now `vibegate.py --ci` exits `0` naturally on valid runs (silent on `GREEN`), so real script/environment crashes fail loudly.
4. **Fixed stale v2.0 key in `inspect_github_repo()`:** Aligned to `context.upstream_abandoned` and wired upstream signals into rendered output.
5. **Enforced Throwaway Spike Exemption:** Exploration spikes (testing a technology's limits without intending to keep it running long-term) are explicitly exempt from gating so guardrails never suffocate curiosity.

### Explicitly Rejected Ideas (Do Not Re-Add Without Real-World Failure Proof)
* **Rejected: LLM Worker in CI.** Adds cost, latency, and drift. CI must stay 100% deterministic Python stdlib.
* **Rejected: Auto-generating custom per-project CI/lint rules on every decision (Lauren Tan's 11k-PR/mo Grok Bot method).** Right for a massive high-velocity team monorepo; overbuilding for a solo builder's 500-line personal tools. Only write a custom project check if an agent makes the *exact same mistake twice* in that repo.
* **Rejected: Hardcoding VibeGate globally into every repo's `AGENTS.md`.** Work repos and spikes must stay untouched. Instead, use the 3-layer split:
  1. **`SKILL.md` (`vibegate-evaluator`, global, on-demand):** Holds the workflow (Flow 1: Start New Repo; Flow 2: Retrofit Existing Repo).
  2. **`SPEC.md` (per personal repo):** Holds living decision memory, offload choices, and accepted legacy risks.
  3. **3-line `AGENTS.md` tripwire (strictly opt-in per personal repo):** Uses the universal `AGENTS.md` convention so any future agent session remembers to read `SPEC.md` before adding bloat.
* **Rejected: Regex-scanning source code for hardcoded LLM model IDs.** Too noisy (false positives in comments/tests) for a 5-second config fix.
* **Rejected (Independent Review Pushbacks):**
  * *Mandatory per-answer free-text reasons in the GREEN receipt:* Turns a 1-line glanceable receipt into a 5-line paragraph and invites LLM rationalization prose. Fixing B1–B4 and fail-closed `unknown` is the real guard.
  * *Adding a 4th `accepted` state with reason + expiry date & switching CI to `--strict`:* Adds state-machine/schema complexity to `vibegate.json` prematurely. Accepted legacy risks belong in human-readable `SPEC.md`, and CI stays advisory until real-world usage justifies `--strict`.
  * *Scanning Compose files for `0.0.0.0` published ports:* Docker Compose binds `0.0.0.0` by default on `ports: ["8080:8080"]` even on LAN/Tailscale/firewall-gated homelab stacks (high false-positive rate).
  * *Flagging `beautifulsoup4` as scraping:* Widely used for harmless local HTML parsing/templating, not just adversarial scraping.
* **Rejected / Deferred (Change Proposal + Follow-up Review, v3.0.3 round):**
  * *Deferred (P4): Requiring a ≤12-word evidence line per `no` answer in `SPEC.md`:* No observed case of a wrong `no` producing a bad GREEN (AGENTS.md requires real-world evidence). An LLM told to justify `no` will produce a plausible justification, so it adds rationalization rather than accuracy, plus up to 5 lines per project. Revisit only if a backtest shows false `no` answers.
  * *Enterprise positioning, applicability table, examples, and a long skill-activation paragraph:* The skill description is always loaded, so extra text dilutes the trigger and costs tokens every session. Enterprise framing drifts from the stated solo-builder scope, and an examples table is its own maintenance burden. Accepted instead: one short README scope paragraph.
  * *Fixing `pytest-playwright` in pyproject dev groups and untagged `build:` images:* Known false positives: untagged `build:` images are advisory only, but `pytest-playwright` in a pyproject dev group reports DRIFT (and fails `--strict`) once scraping is declared `no`. Clean fixes need `tomllib` (Python 3.11+) or YAML parsing (not stdlib). Not worth it.
* **Gatekeeper Rulings (Third Independent Review, v3.0.4 round):** All reported behaviour was reproduced on `162f9eb` before ruling.
  * *Accepted: GREEN is not permission to build.* The skill triggers on "is this worth building?" but told the agent to build and write files. Opinion-only requests now write nothing; explicit build requests need no extra approval.
  * *Accepted as wording only: unverified abandonment.* `upstream_abandoned=unknown` already returns RED when GitHub is unreachable, so the agent is told to use it. **Rejected: new code for this case.** The reported GREEN came from a confident `yes` claim and was already labelled unverified. It is the same problem as P4, which stays deferred.
  * *Partly accepted: renaming the killers.* Dropped "Objective" and "6-Month" from the README heading because no data supports them. **Rejected: renaming "killers" to "risks",** since the term is baked into saved files, code and tests. The "why it dies in 6 months" output is rhetoric, not a measured prediction.
  * *Accepted as docs only: quickstart and silence.* **Rejected: changing GREEN plus drift output.** GREEN describes saved answers and drift describes the scan; showing both is intended.
  * *Added by gatekeeper:* `SKILL.md` example answers changed from `no` to `unknown`, because copying the example returned GREEN by default. README exposure wording aligned with the code (auth-gated NPM RP).
  * *Bar for future reviews:* a reproducible bug or evidence from a real project. Wording preferences alone do not reopen the freeze.

---

## 5. Change Log

* **`v3.0.0` (Initial Freeze):** 5 objective killers, Offload-First philosophy, Adoption Mode, single-file `vibegate.py` (`397` LOC), byte-identical skill copy, silent-on-GREEN CI, and strict `AGENTS.md` maintainer gate.
* **`v3.0.0` (Public Repo Hardening):** Added deterministic secret/private-key/`.env` scanner (`test_no_secrets_or_private_keys`) to `test_vibegate.py` (enforced by CI) and explicit no-secrets invariant to `AGENTS.md` without modifying `vibegate.py`.
* **`v3.0.1` (Backtest Calibration):** Fixed `scan_repo_dir` false positives observed during 10-repo backtest (`tests/package.json` and `devDependencies.playwright` in E2E test suites) by skipping `test/`/`tests/`/`__tests__`/`e2e/` manifests and checking runtime `dependencies` only in `package.json`.
* **`v3.0.2` (Independent Review Hardening):** Fixed reproduced workflow bugs B1–B4: `--init-project` now preserves evaluated `--json` answers, defaults omitted killers to `unknown`, lists triggered killers in `SPEC.md`, and refuses overwrite without `--force`; uninitialized `--scan-dir` reports scraping hits as advisories; `SKIP_DIRS` matches relative paths only and missing dirs exit `2`; live `--repo` ACTIVE status overrides false `upstream_abandoned=yes` claims; added `scrapy`, `curl_cffi`, and untagged Docker image detection; tightened `SKILL.md` triggers and `AGENTS.md` secret-scan wording.
* **`v3.0.3` (Init Persistence):** `--init-project` now accepts `--repo` and persists a live ACTIVE upstream as `upstream_abandoned=no` (completes B4; previously a false abandoned claim was saved and later scans went silently GREEN). When `SPEC.md` already exists, init output lists triggered killers as `NOT recorded there, add manually` and never edits the user's file. README version/LOC text de-staled and a short scope paragraph added. `vibegate.py` 432 LOC, 11 tests.
* **`v3.0.4` (Verdict Meaning):** Clarified in `SKILL.md` and `README.md` what GREEN, silence and drift mean; opinion-only requests write no files; example answers default to `unknown`; quickstart evaluates before saving. No changes to killers, verdict logic or tests. `vibegate.py` changed only in its version number.
* **2027-01-01 · v3.0.5** — A scan with fresh public exposure declared returned GREEN from an older saved baseline. Explicit JSON now governs that run. Two explicit sources conflict. Adoption output states ownership without claiming consent. The skill revisits prototypes at the point of reliance. The README and skill now state whose preferences drive decisions. All five rules and the saved format are unchanged.

## 6. When exploration becomes an obligation

A fixed-term tool resembles a contract with an end date. A daily service resembles permanent employment. Retiring a useful tool on schedule can be a success. The moment to reconsider maintenance is when someone starts depending on a result, particularly before retiring a fallback. Lifetime guides advice. A one-off operation can still destroy irreplaceable data.

Explore until the next experiment is unlikely to change the choice. Test the assumption that could invalidate the plan first. Before committing, remove unnecessary services and compare the work left behind by a dependency with the cost of verifying a narrow implementation. A working prototype can teach us enough to choose a simpler approach.

Like a tax calculation, a deterministic verdict can faithfully process an inaccurate declaration. The agent should investigate and challenge assumptions. The owner decides which obligations are worth accepting. Default CI advises. Independent evidence and actual permission boundaries serve different purposes. Repeated warnings also cost attention, so keep the explanation specific and short.

Use an issue for a consequential miss or false alarm. Record what happened, what evidence was available and what would have changed the decision. Avoid a new ledger, lifecycle fields or extra checks until observed failures warrant them.

## 7. Why I publish a tool designed for one person

I want someone reading this repository to see the trade I actually made. For example, I may prefer a paid service because a model upgrade would otherwise interrupt my day. Someone who enjoys maintaining inference servers could reasonably make the opposite choice. The comparison is useful because we can see what each person values.

I welcome evidence that I missed a cost or misunderstood a constraint. Before adding a feature, ask whether I would keep it if nobody else ever cloned this repo. Public visibility alone adds no requirement for settings, compatibility or support.
