#!/usr/bin/env python3
"""vibegate.py — Offload-first, 5-killer deterministic maintenance floor (stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = "3.0.6"

AGENTS_TRIPWIRE_MARKER = "## Personal Vibe-Code Guardrail"
AGENTS_TRIPWIRE_BLOCK = (
    "\n## Personal Vibe-Code Guardrail\n"
    "Before adding dependencies, external DBs, custom auth, or public network exposure, "
    "read `SPEC.md` and follow its offload/maintenance boundaries (or run `vibegate-evaluator`).\n"
)


@dataclass(frozen=True)
class Killer:
    id: str
    title: str
    receipt_ok: str
    question: str
    obituary: str
    pivot: str
    skip_when_adoption: bool = False


KILLERS: tuple[Killer, ...] = (
    Killer(
        id="active_fork",
        title="Active Upstream Fork",
        receipt_ok="no active fork",
        skip_when_adoption=True,
        question="Are you editing source files inside an actively maintained upstream repo?",
        obituary="Upstream changes can require repeated rebases and conflict resolution.",
        pivot="Run upstream untouched (Docker/package) behind a thin adapter/plugin, or adopt an abandoned repo.",
    ),
    Killer(
        id="raw_public_exposure",
        title="Raw Public Internet Exposure",
        receipt_ok="local/access-restricted",
        question="Exposed to public internet WITHOUT restricted/authenticated access (local, LAN, Tailscale, Cloudflare Access, or auth-gated NPM RP)?",
        obituary="Public access can leave you responsible for authentication and ongoing security updates.",
        pivot="Infra Offload: put it behind Tailscale, Cloudflare Access, or an auth-gated reverse proxy and delete custom auth.",
    ),
    Killer(
        id="unoffloaded_adversarial_contract",
        title="Unoffloaded Adversarial Contract",
        receipt_ok="no custom scraping/2FA",
        question="Does YOUR code implement web scraping, unofficial APIs, anti-bot/CAPTCHA, or cookie/2FA auth?",
        obituary="Page changes, bot checks and expiring sessions can silently break scrapers.",
        pivot="Wholesale OSS Offload: delegate to an active OSS container/repo behind a thin adapter, or use an official API/CSV.",
    ),
    Killer(
        id="broken_foundation",
        title="Broken Foundation / Upstream DB Coupling",
        receipt_ok="clean foundation",
        question="Touches upstream's private internal DB tables, OR (in Adoption Mode) fails to build/run cleanly today?",
        obituary="Schema changes can break private database hooks. Obsolete tools can block a clean build.",
        pivot="Use upstream's public API/CLI with isolated sidecar state, or pick a base that builds cleanly today.",
    ),
    Killer(
        id="custom_stateful_plumbing",
        title="Custom Stateful Backend Plumbing",
        receipt_ok="thin/offloaded state",
        question="Are YOU building custom Postgres/MySQL/Redis/queue plumbing instead of flat files, SQLite, or an offloaded OSS backend?",
        obituary="You may have to maintain migrations, upgrades and integration code.",
        pivot="Use flat files / local SQLite, or offload wholesale to 1-2 active OSS containers with pinned major tags.",
    ),
)

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "dist", "build", "__pycache__", ".next", "target", "vendor"}
SOURCE_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".swift", ".c", ".cpp", ".h", ".cs", ".rb", ".php", ".sh"}
SCRAPING_LIBS = ("playwright", "puppeteer", "selenium", "cloudscraper", "undetected-chromedriver", "scrapy", "curl_cffi")
IMAGE_LINE_RE = re.compile(r"^\s*image\s*:\s*[\"']?([^\s\"'#]+)", re.IGNORECASE | re.MULTILINE)


def _norm(val: Any) -> str:
    if isinstance(val, bool):
        return "yes" if val else "no"
    if val is None:
        return "unknown"
    s = str(val).strip().lower()
    if s in ("yes", "y", "true", "1"):
        return "yes"
    if s in ("no", "n", "false", "0"):
        return "no"
    if s in ("unknown", "u", "?", ""):
        return "unknown"
    raise ValueError(f"Invalid value {val!r}: expected yes, no, or unknown")


def evaluate(
    name: str,
    killers: dict[str, Any],
    context: dict[str, Any] | None = None,
    upstream_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    context = context or {}
    edits_raw = _norm(context.get("edits_upstream", "no"))
    abandoned_raw = _norm(context.get("upstream_abandoned", "no"))
    # Live GitHub data proving upstream is ACTIVE overrides an optimistic abandoned claim.
    if upstream_info and upstream_info.get("status") == "ok":
        if (upstream_info.get("context") or {}).get("upstream_abandoned") == "no":
            abandoned_raw = "no"
    edits_upstream = edits_raw in ("yes", "unknown")
    adoption_mode = edits_upstream and (abandoned_raw == "yes")

    triggered: list[dict[str, Any]] = []
    receipt_parts: list[str] = ["ADOPTION_MODE (hard-detach)"] if adoption_mode else []

    for k in KILLERS:
        if k.skip_when_adoption and adoption_mode:
            continue
        raw = "yes" if (k.id == "active_fork" and edits_upstream and not adoption_mode) else _norm(killers.get(k.id, "unknown"))
        if raw in ("yes", "unknown"):
            triggered.append(
                {
                    "id": k.id,
                    "title": k.title,
                    "fail_closed_unknown": raw == "unknown",
                    "obituary": k.obituary,
                    "pivot": k.pivot,
                }
            )
        else:
            receipt_parts.append(k.receipt_ok)

    tier = "RED" if triggered else "GREEN"
    receipt = (
        f"VibeGate v{VERSION}: GREEN [{' | '.join(receipt_parts)}]"
        if tier == "GREEN"
        else f"VibeGate v{VERSION}: RED ({len(triggered)} killer(s) triggered)"
    )
    return {"name": name, "adoption_mode": adoption_mode, "tier": tier, "receipt": receipt, "triggered": triggered, "upstream_info": upstream_info}


def _fetch_json(url: str, timeout: float = 6.0) -> dict[str, Any] | None:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": f"vibegate/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
        return None


def inspect_github_repo(repo_slug: str, timeout: float = 6.0) -> dict[str, Any]:
    slug = repo_slug.strip().removeprefix("https://github.com/").strip("/")
    if slug.count("/") != 1:
        return {"repo": repo_slug, "status": "invalid", "error": "Expected 'owner/repo' format."}

    gh = _fetch_json(f"https://api.github.com/repos/{slug}", timeout=timeout)
    if gh is None:
        return {"repo": slug, "status": "offline_or_rate_limited", "signals": ["GitHub API unreachable; unverified."]}

    days_since_push: int | None = None
    if gh.get("pushed_at"):
        try:
            dt = datetime.fromisoformat(gh["pushed_at"].replace("Z", "+00:00"))
            days_since_push = (datetime.now(timezone.utc) - dt).days
        except ValueError:
            pass

    archived = bool(gh.get("archived", False))
    abandoned = archived or (days_since_push is not None and days_since_push >= 365)
    sc = _fetch_json(f"https://api.scorecard.dev/projects/github.com/{slug}", timeout=timeout)
    scorecard = sc.get("score") if isinstance(sc, dict) else None

    signals = [f"Archived={archived}, last push={days_since_push}d ago -> {'ADOPTION candidate' if abandoned else 'ACTIVE upstream (do not fork in-tree)'}"]
    if scorecard is not None:
        signals.append(f"OpenSSF Scorecard: {scorecard}/10")

    return {"repo": slug, "status": "ok", "context": {"upstream_abandoned": "yes" if abandoned else "no"}, "scorecard_score": scorecard, "signals": signals}


def scan_repo_dir(root: Path, declared_killers: dict[str, Any] | None = None) -> dict[str, Any]:
    root = root.resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Scan directory does not exist: {root}")
    loc = 0
    files = 0
    checked_manifests = 0
    scraping_hits: list[str] = []
    unpinned_hits: list[str] = []

    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]) or not path.is_file():
            continue
        name = path.name.lower()
        if path.suffix.lower() in SOURCE_EXTS:
            try:
                loc += sum(1 for _ in path.open("r", encoding="utf-8", errors="ignore"))
                files += 1
            except OSError:
                pass
        if name in ("package.json", "requirements.txt", "pyproject.toml", "pipfile"):
            if {p.lower() for p in rel.parts[:-1]} & {"test", "tests", "__tests__", "e2e"}:
                continue
            checked_manifests += 1
            try:
                raw_text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                raw_text = ""
            if name == "package.json":
                try:
                    deps = json.loads(raw_text).get("dependencies") or {}
                    low = " ".join(deps.keys()).lower()
                except (json.JSONDecodeError, AttributeError):
                    low = ""
            else:
                low = raw_text.lower()
            for lib in SCRAPING_LIBS:
                if lib in low:
                    scraping_hits.append(f"{rel} ({lib})")
        if "compose" in name and path.suffix.lower() in (".yml", ".yaml"):
            checked_manifests += 1
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                text = ""
            for m in IMAGE_LINE_RE.finditer(text):
                img = m.group(1)
                if img.endswith(":latest") or (":" not in img and "@" not in img and "$" not in img):
                    unpinned_hits.append(f"{rel} ({img})")

    drifts: list[dict[str, Any]] = []
    advisories: list[str] = []
    if scraping_hits:
        hits = sorted(set(scraping_hits))
        if declared_killers is None:
            advisories.append("Observed scraping/browser libs (no vibegate.json baseline): " + ", ".join(hits))
        elif _norm(declared_killers.get("unoffloaded_adversarial_contract", "no")) == "no":
            drifts.append({"killer_id": "unoffloaded_adversarial_contract", "evidence": hits})
    if loc > 15_000:
        advisories.append(f"Source size is {loc:,} lines across {files} files (>15,000 LOC).")
    if unpinned_hits:
        advisories.append("Unpinned Docker images (pin major tags): " + ", ".join(sorted(set(unpinned_hits))))

    return {"source_files": files, "source_loc": loc, "checked_manifests": checked_manifests, "drifts": drifts, "advisories": advisories}


def add_agents_tripwire(target_dir: Path) -> str:
    p = target_dir / "AGENTS.md"
    if p.exists():
        content = p.read_text(encoding="utf-8")
        if AGENTS_TRIPWIRE_MARKER in content:
            return f"unchanged ({p} already has tripwire)"
        p.write_text(content.rstrip() + "\n" + AGENTS_TRIPWIRE_BLOCK, encoding="utf-8")
        return f"appended 3-line tripwire to {p}"
    p.write_text("# AGENTS.md\n" + AGENTS_TRIPWIRE_BLOCK, encoding="utf-8")
    return f"created {p} with 3-line tripwire"


def init_project(
    target_dir: Path,
    name: str,
    killers: dict[str, Any] | None = None,
    context: dict[str, Any] | None = None,
    add_tripwire: bool = False,
    force: bool = False,
    upstream_info: dict[str, Any] | None = None,
) -> dict[str, str]:
    target_dir.mkdir(parents=True, exist_ok=True)
    spec_json = target_dir / "vibegate.json"
    if spec_json.exists() and not force:
        raise FileExistsError(f"{spec_json} already exists (pass --force to overwrite)")

    saved_ctx = {"edits_upstream": _norm((context or {}).get("edits_upstream", "no")), "upstream_abandoned": _norm((context or {}).get("upstream_abandoned", "no"))}
    # Persist the live correction; otherwise later scans trust the agent's stale claim.
    if upstream_info and (upstream_info.get("context") or {}).get("upstream_abandoned") == "no":
        saved_ctx["upstream_abandoned"] = "no"
    saved_killers = {k.id: _norm((killers or {}).get(k.id, "unknown")) for k in KILLERS}
    spec_json.write_text(json.dumps({"name": name, "context": saved_ctx, "killers": saved_killers}, indent=2) + "\n", encoding="utf-8")

    spec_md = target_dir / "SPEC.md"
    ev = evaluate(name, saved_killers, saved_ctx)
    risks = ", ".join(k["id"] for k in ev["triggered"]) or "None"
    if not spec_md.exists():
        spec_md.write_text(
            f"# SPEC.md — {name}\n\n"
            "## Defaults unless an owner-approved exception applies\n"
            "- **Scope:** Personal single-user tool (development gate only; public publishing is a separate gate).\n"
            "- **Infra Offload:** Local / Tailscale / Cloudflare Access / auth-gated NPM RP. Prefer existing access controls over custom auth.\n"
            "- **Wholesale OSS Offload:** Delegate fragile backends to active OSS containers with pinned major tags.\n"
            "- **State:** Prefer stateless operation, flat files or local SQLite.\n"
            f"\n## Findings at initialization\n{risks}\n"
            "\n## Owner-approved exceptions\nRecord explicit decisions here. Findings alone do not imply consent.\n",
            encoding="utf-8",
        )
        md_status = f"created {spec_md}"
    else:
        md_status = f"kept existing {spec_md}"
        # Never edit a user-written SPEC.md; surface the gap so the agent cannot miss it.
        if ev["triggered"]:
            md_status += f"; NOT recorded there, add manually: {risks}"

    out = {"vibegate_json": f"wrote {spec_json}", "spec_md": md_status}
    if add_tripwire:
        out["agents_md"] = add_agents_tripwire(target_dir)
    return out


def render(result: dict[str, Any] | None, scan: dict[str, Any] | None, ci: bool) -> str:
    lines: list[str] = []
    if result:
        if result["tier"] == "GREEN":
            if not ci:
                lines.append(f"`{result['receipt']}`")
                if result["adoption_mode"]:
                    lines.append("> *Adoption Mode:* You own future fixes — keep local or behind Tailscale / CF Access / auth-gated NPM RP.")
        else:
            lines.append(f"### `{result['receipt']}` — {result['name']}")
            for k in result["triggered"]:
                unk = " *(fail-closed from `unknown`)*" if k["fail_closed_unknown"] else ""
                lines.append(f"- **{k['title']}**{unk}")
                lines.append(f"  - **Maintenance risk:** {k['obituary']}")
                lines.append(f"  - **Offload pivot:** {k['pivot']}")
            lines.append("\n**Your call:** Investigate unknowns, offload, try a throwaway spike, or accept the known upkeep?")

        if result.get("baseline_notice"):
            lines.append(result["baseline_notice"])
        if result.get("upstream_info") and not ci:
            u = result["upstream_info"]
            lines.append(f"- **Upstream (`{u.get('repo')}`):** " + "; ".join(u.get("signals", [])))

    if scan and (scan["drifts"] or scan["advisories"] or not ci):
        if scan["drifts"] or scan["advisories"]:
            lines.append("\n### VibeGate Repo Drift Warning")
            for d in scan["drifts"]:
                lines.append(f"- **DRIFT (`{d['killer_id']}`):** declared `no`, found {', '.join(d['evidence'])}")
            for adv in scan["advisories"]:
                lines.append(f"- **Advisory:** {adv}")
        elif not ci:
            status = "nothing scanned" if (scan["source_files"] == 0 and scan["checked_manifests"] == 0) else "no known drift signals found"
            lines.append(f"Repo scan: {scan['source_loc']:,} LOC across {scan['source_files']} files ({status})")

    return "\n".join(lines).strip()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="vibegate.py", description="5-killer deterministic maintenance floor.")
    p.add_argument("--rubric", action="store_true", help="Print the 5 killers.")
    p.add_argument("--init-project", type=Path, metavar="DIR", help="Create vibegate.json + SPEC.md in DIR (pass --json or --spec to persist answers).")
    p.add_argument("--force", action="store_true", help="Allow --init-project to overwrite an existing vibegate.json.")
    p.add_argument("--name", help="Project name for --init-project.")
    p.add_argument("--add-agents-tripwire", type=Path, nargs="?", const=Path("."), metavar="DIR", help="Append 3-line tripwire to DIR/AGENTS.md.")
    p.add_argument("--scan-dir", type=Path, metavar="DIR", help="Scan DIR for drift (+ evaluate DIR/vibegate.json if present).")
    p.add_argument("--ci", action="store_true", help="Silent when GREEN and no drift/advisories.")
    p.add_argument("--strict", action="store_true", help="Evaluations and scans exit 1 on RED or drift. Init reports write success.")
    p.add_argument("--repo", help="Inspect GitHub repo ('owner/repo') via public API + OpenSSF Scorecard.")
    p.add_argument("--repo-only", action="store_true", help="Print GitHub repo inspection JSON and exit.")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--spec", type=Path, help="Path to vibegate.json.")
    source.add_argument("--json", dest="json_payload", help="Inline JSON payload with name, context, killers.")
    p.add_argument("--output-json", action="store_true", help="Print raw JSON output.")
    args = p.parse_args(argv)

    if args.rubric:
        for i, k in enumerate(KILLERS, 1):
            print(f"{i}. {k.id}: {k.question}\n   Pivot: {k.pivot}")
        return 0

    if args.init_project:
        raw = args.spec.read_text(encoding="utf-8") if args.spec else args.json_payload
        payload = json.loads(raw) if raw is not None else {}
        if args.spec and (not isinstance(payload, dict) or not isinstance(payload.get("killers"), dict)):
            p.error("--spec requires a vibegate.json object with a killers mapping")
        proj_name = args.name or payload.get("name") or args.init_project.resolve().name
        live = inspect_github_repo(args.repo) if args.repo else None
        try:
            res = init_project(args.init_project, proj_name, payload.get("killers"), payload.get("context"), args.add_agents_tripwire is not None, args.force, live)
        except FileExistsError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(res, indent=2))
        return 0

    if args.add_agents_tripwire is not None:
        print(add_agents_tripwire(args.add_agents_tripwire))
        return 0

    upstream = inspect_github_repo(args.repo) if args.repo else None
    if args.repo_only:
        if not upstream:
            print("Error: --repo-only requires --repo owner/name", file=sys.stderr)
            return 2
        print(json.dumps(upstream, indent=2))
        return 0

    spec_path = args.spec
    baseline = args.scan_dir / "vibegate.json" if args.scan_dir else None
    if baseline and baseline.is_file() and args.json_payload is None and not spec_path:
        spec_path = baseline

    result: dict[str, Any] | None = None
    declared: dict[str, Any] | None = None
    if spec_path:
        data = json.loads(spec_path.read_text(encoding="utf-8"))
        declared = data["killers"]
        result = evaluate(data.get("name", spec_path.stem), declared, data.get("context"), upstream)
    elif args.json_payload is not None:
        data = json.loads(args.json_payload)
        declared = data["killers"]
        result = evaluate(data.get("name", "Untitled"), declared, data.get("context"), upstream)

    try:
        scan = scan_repo_dir(args.scan_dir, declared) if args.scan_dir else None
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if result is None and scan is None:
        p.print_help()
        return 0

    if baseline and baseline.is_file() and result and result["tier"] == "RED":
        if spec_path is None or not spec_path.samefile(baseline):
            result["baseline_notice"] = (
                "Saved vibegate.json unchanged. The next scan without --json or --spec "
                "will use the saved answers and may give a different verdict."
            )

    if args.output_json:
        print(json.dumps({"evaluation": result, "scan": scan}, indent=2))
    else:
        text = render(result, scan, args.ci)
        if text:
            print(text)

    if args.strict and ((result and result["tier"] == "RED") or (scan and scan["drifts"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
