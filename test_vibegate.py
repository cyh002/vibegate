"""Tests for single-file vibegate.py, including invariants, secret scan, and B1-B4 regressions."""

import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import vibegate

ROOT = Path(__file__).resolve().parent

SECRET_PATTERNS = (
    ("GitHub PAT", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("GitHub Fine-Grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("OpenAI/Anthropic Key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)


def all_no() -> dict[str, str]:
    return {k.id: "no" for k in vibegate.KILLERS}


class TestVibeGate(unittest.TestCase):
    def test_no_secrets_or_private_keys(self) -> None:
        hits: list[str] = []
        for path in ROOT.rglob("*"):
            if ".git" in path.parts or "__pycache__" in path.parts or not path.is_file():
                continue
            rel = str(path.relative_to(ROOT))
            if path.name == ".env" or path.name.startswith(".env."):
                hits.append(f"{rel}: forbidden .env file")
                continue
            if path.resolve() == Path(__file__).resolve():
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for label, pat in SECRET_PATTERNS:
                if pat.search(text):
                    hits.append(f"{rel}: matched {label}")
        self.assertEqual(hits, [], f"Potential secret/private info detected: {hits}")

    def test_anti_bloat_invariants(self) -> None:
        self.assertEqual(len(vibegate.KILLERS), 5)
        line_count = len((ROOT / "vibegate.py").read_text(encoding="utf-8").splitlines())
        self.assertLessEqual(line_count, 450, f"vibegate.py grew to {line_count} lines (cap: 450)")

    def test_skill_script_is_byte_identical(self) -> None:
        self.assertEqual(
            (ROOT / "vibegate.py").read_bytes(),
            (ROOT / "skill" / "scripts" / "vibegate.py").read_bytes(),
        )

    def test_temporary_red_warns_before_next_saved_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vibegate.init_project(root, "Saved", all_no())
            payload = json.dumps({"killers": dict(all_no(), raw_public_exposure="yes")})
            other = root / "other.json"
            other.write_text(payload, encoding="utf-8")
            scan = ["--scan-dir", tmp, "--strict", "--ci"]
            for source in (["--json", payload], ["--spec", str(other)]):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(vibegate.main(scan + source), 1)
                self.assertIn("unchanged", out.getvalue())
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(vibegate.main(scan + source + ["--output-json"]), 1)
                self.assertIn("unchanged", json.loads(out.getvalue())["evaluation"]["baseline_notice"])
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(vibegate.main(scan), 0)
            self.assertEqual(out.getvalue(), "")

    def test_init_from_spec_and_owner_exceptions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "copy"
            risks = dict(all_no(), custom_stateful_plumbing="yes", raw_public_exposure="yes")
            vibegate.init_project(root, "Example", risks)
            source = root / "vibegate.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(vibegate.main(["--init-project", str(target), "--spec", str(source)]), 0)
            self.assertEqual(source.read_bytes(), (target / "vibegate.json").read_bytes())
            spec = (target / "SPEC.md").read_text(encoding="utf-8")
            for term in ["Defaults", "Owner-approved exceptions", "custom_stateful_plumbing", "raw_public_exposure"]:
                self.assertIn(term, spec)
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(vibegate.main(["--scan-dir", str(target), "--strict"]), 1)
            self.assertNotIn("unchanged", out.getvalue())
            self.assertNotIn("dies in 6 months", out.getvalue())
            self.assertIn("accept", out.getvalue())

    def test_every_pr_runs_required_check(self) -> None:
        workflow = (ROOT / ".github/workflows/vibegate.yml").read_text(encoding="utf-8")
        self.assertRegex(workflow, r"(?m)^  pull_request:\s*\n")
        self.assertNotRegex(workflow, r"(?m)^    paths(?:-ignore)?:")

    def test_scan_uses_explicit_answers_without_changing_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vibegate.init_project(root, "Saved", all_no())
            spec = root / "vibegate.json"
            original = spec.read_bytes()
            fresh = dict(all_no(), raw_public_exposure="yes", unoffloaded_adversarial_contract="yes")
            (root / "requirements.txt").write_text("scrapy\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = vibegate.main(["--scan-dir", tmp, "--json", json.dumps({"killers": fresh}),
                                    "--strict", "--output-json"])
            result = json.loads(buf.getvalue())
            self.assertEqual(rc, 1)
            self.assertEqual(result["evaluation"]["tier"], "RED")
            self.assertEqual(result["scan"]["drifts"], [])
            self.assertEqual(spec.read_bytes(), original)

    def test_explicit_spec_and_json_conflict(self) -> None:
        with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as exc:
            vibegate.main(["--spec", "unused.json", "--json", "{}"])
        self.assertEqual(exc.exception.code, 2)
        self.assertIn("--json", err.getvalue())
        self.assertIn("--spec", err.getvalue())

    def test_green_receipt_and_fail_closed_unknown(self) -> None:
        g = vibegate.evaluate("TV Launcher", all_no())
        self.assertEqual(g["tier"], "GREEN")
        self.assertIn("local/access-restricted", g["receipt"])

        k = all_no()
        k["raw_public_exposure"] = "unknown"
        r = vibegate.evaluate("Unchecked", k)
        self.assertEqual(r["tier"], "RED")
        self.assertTrue(r["triggered"][0]["fail_closed_unknown"])

    def test_b4_live_active_upstream_overrides_false_abandoned_claim(self) -> None:
        live_active = {"repo": "org/active", "status": "ok", "context": {"upstream_abandoned": "no"}, "signals": ["ACTIVE"]}
        r = vibegate.evaluate("Fork", all_no(), {"edits_upstream": "yes", "upstream_abandoned": "yes"}, live_active)
        self.assertFalse(r["adoption_mode"])
        self.assertEqual(r["tier"], "RED")
        self.assertEqual(r["triggered"][0]["id"], "active_fork")

        r_adopt = vibegate.evaluate("Adopted", all_no(), {"edits_upstream": "yes", "upstream_abandoned": "yes"})
        self.assertTrue(r_adopt["adoption_mode"])
        self.assertEqual(r_adopt["tier"], "GREEN")

    def test_b1_init_preserves_risks_defaults_unknown_and_blocks_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            # Without killers passed, defaults fail-closed to 'unknown'
            vibegate.init_project(d, "Draft")
            saved = json.loads((d / "vibegate.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["killers"]["raw_public_exposure"], "unknown")
            # Second init without --force refuses overwrite
            with self.assertRaises(FileExistsError):
                vibegate.init_project(d, "Draft", killers=all_no())
            # With --force and explicit RED killer, persists RED into JSON and SPEC.md
            k = all_no()
            k["raw_public_exposure"] = "yes"
            (d / "SPEC.md").unlink()
            vibegate.init_project(d, "Risky", killers=k, force=True)
            saved2 = json.loads((d / "vibegate.json").read_text(encoding="utf-8"))
            self.assertEqual(saved2["killers"]["raw_public_exposure"], "yes")
            self.assertIn("raw_public_exposure", (d / "SPEC.md").read_text(encoding="utf-8"))

    def test_b2_and_b3_retrofit_scan_relative_skip_and_missing_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Missing directory exits 2
            rc = vibegate.main(["--scan-dir", str(Path(tmp) / "does-not-exist")])
            self.assertEqual(rc, 2)

            # Repo inside a parent directory named 'build' is still scanned (relative SKIP_DIRS)
            nested = Path(tmp) / "build" / "my-app"
            nested.mkdir(parents=True)
            (nested / "requirements.txt").write_text("scrapy==2.11.0\n", encoding="utf-8")
            (nested / "docker-compose.yml").write_text("services:\n  cache:\n    image: redis\n", encoding="utf-8")
            scan = vibegate.scan_repo_dir(nested, declared_killers=None)
            self.assertTrue(any("scrapy" in a for a in scan["advisories"]))
            self.assertTrue(any("redis" in a for a in scan["advisories"]))

            # Empty directory reports 'nothing scanned'
            empty = Path(tmp) / "empty"
            empty.mkdir()
            rendered = vibegate.render(None, vibegate.scan_repo_dir(empty), ci=False)
            self.assertIn("nothing scanned", rendered)

    def test_playwright_in_tests_and_devdeps_not_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "package.json").write_text('{"devDependencies": {"playwright": "^1.48.0"}}\n', encoding="utf-8")
            (d / "tests").mkdir()
            (d / "tests" / "package.json").write_text('{"dependencies": {"playwright": "^1.48.0"}}\n', encoding="utf-8")
            scan = vibegate.scan_repo_dir(d, all_no())
            self.assertEqual(scan["drifts"], [])
            self.assertEqual(scan["advisories"], [])

    def test_idempotent_tripwire_and_silent_ci(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            vibegate.init_project(d, "Clean Tool", killers=all_no(), add_tripwire=False)
            self.assertFalse((d / "AGENTS.md").exists())
            (d / "AGENTS.md").write_text("# Existing\n", encoding="utf-8")
            self.assertIn("appended", vibegate.add_agents_tripwire(d))
            self.assertIn("unchanged", vibegate.add_agents_tripwire(d))

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = vibegate.main(["--scan-dir", str(d), "--ci"])
            self.assertEqual(rc, 0)
            self.assertEqual(buf.getvalue().strip(), "")

    def test_b4_init_persists_live_active_upstream(self) -> None:
        live = {"repo": "org/active", "status": "ok", "context": {"upstream_abandoned": "no"}, "signals": ["ACTIVE"]}
        payload = json.dumps({"context": {"edits_upstream": "yes", "upstream_abandoned": "yes"}, "killers": all_no()})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(vibegate, "inspect_github_repo", return_value=live):
            with redirect_stdout(io.StringIO()):
                vibegate.main(["--repo", "org/active", "--init-project", tmp, "--json", payload])
                # Later scan has no --repo, so it depends entirely on what init saved.
                rc = vibegate.main(["--scan-dir", tmp, "--strict"])
            self.assertEqual(rc, 1)
            self.assertIn("active_fork", (Path(tmp) / "SPEC.md").read_text(encoding="utf-8"))

    def test_init_reports_risks_when_spec_md_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / "SPEC.md"
            spec.write_text("# Mine\n", encoding="utf-8")
            k = all_no()
            k["raw_public_exposure"] = "yes"
            out = vibegate.init_project(Path(tmp), "Existing", killers=k)
            self.assertIn("raw_public_exposure", out["spec_md"])
            self.assertEqual(spec.read_text(encoding="utf-8"), "# Mine\n")


if __name__ == "__main__":
    unittest.main()
