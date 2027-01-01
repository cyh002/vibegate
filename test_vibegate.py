"""Tests for single-file vibegate.py, including byte-identical skill sync check."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import vibegate

ROOT = Path(__file__).resolve().parent


def all_no() -> dict[str, str]:
    return {k.id: "no" for k in vibegate.KILLERS}


class TestVibeGate(unittest.TestCase):
    def test_anti_bloat_invariants(self) -> None:
        self.assertEqual(len(vibegate.KILLERS), 5, "Do not bloat past 5 objective killers without updating DESIGN_RATIONALE.md")
        line_count = len((ROOT / "vibegate.py").read_text(encoding="utf-8").splitlines())
        self.assertLessEqual(line_count, 450, f"vibegate.py grew to {line_count} lines (cap: 450)")

    def test_skill_script_is_byte_identical(self) -> None:
        src = (ROOT / "vibegate.py").read_bytes()
        bundled = (ROOT / "skill" / "scripts" / "vibegate.py").read_bytes()
        self.assertEqual(src, bundled, "skill/scripts/vibegate.py is out of sync with vibegate.py")

    def test_green_receipt_and_fail_closed_unknown(self) -> None:
        g = vibegate.evaluate("TV Launcher", all_no())
        self.assertEqual(g["tier"], "GREEN")
        self.assertIn("local/narrow-gate", g["receipt"])

        k = all_no()
        k["raw_public_exposure"] = "unknown"
        r = vibegate.evaluate("Unchecked", k)
        self.assertEqual(r["tier"], "RED")
        self.assertTrue(r["triggered"][0]["fail_closed_unknown"])

    def test_active_fork_vs_adoption_mode(self) -> None:
        r_active = vibegate.evaluate("Fork", all_no(), {"edits_upstream": "yes", "upstream_abandoned": "no"})
        self.assertEqual(r_active["tier"], "RED")
        self.assertEqual(r_active["triggered"][0]["id"], "active_fork")

        r_adopt = vibegate.evaluate("Adopted", all_no(), {"edits_upstream": "yes", "upstream_abandoned": "yes"})
        self.assertEqual(r_adopt["tier"], "GREEN")
        self.assertIn("ADOPTION_MODE", r_adopt["receipt"])

    def test_drift_flags_scraping_and_latest_without_false_positive_on_oss_compose_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "requirements.txt").write_text("playwright==1.48.0\n", encoding="utf-8")
            (d / "docker-compose.yml").write_text(
                "services:\n  paperless:\n    image: ghcr.io/paperless-ngx/paperless-ngx:latest\n  db:\n    image: postgres:16\n",
                encoding="utf-8",
            )
            scan = vibegate.scan_repo_dir(d, all_no())
            self.assertEqual([x["killer_id"] for x in scan["drifts"]], ["unoffloaded_adversarial_contract"])
            self.assertTrue(any(":latest" in a for a in scan["advisories"]))

    def test_init_project_idempotent_tripwire_and_silent_ci(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            vibegate.init_project(d, "Clean Tool", add_tripwire=False)
            self.assertFalse((d / "AGENTS.md").exists())
            (d / "AGENTS.md").write_text("# Existing\n", encoding="utf-8")
            self.assertIn("appended", vibegate.add_agents_tripwire(d))
            self.assertIn("unchanged", vibegate.add_agents_tripwire(d))

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = vibegate.main(["--scan-dir", str(d), "--ci"])
            self.assertEqual(rc, 0)
            self.assertEqual(buf.getvalue().strip(), "")


if __name__ == "__main__":
    unittest.main()
