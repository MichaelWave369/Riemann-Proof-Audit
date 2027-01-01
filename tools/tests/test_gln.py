import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit_gln as gln


class GlnTests(unittest.TestCase):
    def setUp(self):
        self.challenge = b"theorem t : True := by sorry\n"
        self.cfg = {
            "challenge_module": "Challenge", "solution_module": "Results.All",
            "theorem_names": ["aux.A", "Results.t", "aux.B", "aux.C"],
            "permitted_axioms": ["propext", "Quot.sound", "Classical.choice"],
            "enable_nanoda": False
        }
        self.comparator = gln.encode(self.cfg)
        self.profile = json.loads(gln.PROFILE.read_text(encoding="utf-8"))
        self.profile.update(target_count=4, main_targets=1, auxiliary_targets=3,
                            initial_aux_batch_size=2, initial_batches=3,
                            challenge_lines=1, challenge_sorry_token_matches=1)
        self.profile["pin"] = {"commit": "synthetic",
                               "comparator_sha256": gln.sha(self.comparator),
                               "challenge_sha256": gln.sha(self.challenge)}
        self.expected = gln.encode({
            "schema": "phi-langlands-relay/1", "pin": self.profile["pin"],
            "shared_export_roots": self.profile["shared_export_roots"],
            "target_count": 4, "initial_aux_batch_size": 2,
            "batches": [{"id": "B0001", "targets": ["Results.t"]},
                        {"id": "B0002", "targets": ["aux.A", "aux.B"]},
                        {"id": "B0003", "targets": ["aux.C"]}]
        })
        self.profile["r01_plan_sha256"] = hashlib.sha256(self.expected).hexdigest()

    def intake(self, **changes):
        inputs = dict(comparator=self.comparator, challenge=self.challenge,
                      profile=self.profile, supplied_plan=None)
        inputs.update(changes)
        return gln.intake(**inputs)

    def rehash(self, raw):
        p = copy.deepcopy(self.profile)
        p["pin"]["comparator_sha256"] = gln.sha(raw)
        return p

    def test_exact_partition_and_no_proof(self):
        r, plan = self.intake(supplied_plan=self.expected)
        self.assertEqual(plan, self.expected)
        self.assertEqual(r["plan"]["coverage"], "EXACT_ROOT_PARTITION")
        self.assertEqual(r["plan"]["supplied_r01"], "EXACT_BYTES")
        self.assertEqual(r["challenge"]["classification"], "EXPECTED_TEMPLATE_PLACEHOLDERS")
        self.assertEqual(r["challenge"]["sorry_token_matches"], 1)
        self.assertEqual(r["solution"]["inspection"], "NOT_RUN")
        for field in ["axiom_audit", "export_closure_or_equivalence", "kernel_replay",
                      "mathematical_review", "proof_verdict"]:
            self.assertEqual(r[field], "NOT_RUN")

    def test_no_supplied_plan(self):
        self.assertEqual(self.intake()[0]["plan"]["supplied_r01"], "NOT_SUPPLIED")

    def test_changed_inputs(self):
        for changes in [{"challenge": self.challenge+b" "},
                        {"comparator": self.comparator+b" "}]:
            with self.subTest(changes=changes), self.assertRaisesRegex(gln.Invalid, "SHA-256"):
                self.intake(**changes)

    def test_wrong_plan(self):
        with self.assertRaisesRegex(gln.Invalid, "supplied R01 plan"):
            self.intake(supplied_plan=self.expected+b" ")

    def test_wrong_plan_pin(self):
        p = copy.deepcopy(self.profile)
        p["r01_plan_sha256"] = "0"*64
        with self.assertRaisesRegex(gln.Invalid, "plan digest"):
            self.intake(profile=p)

    def test_duplicate_json(self):
        raw = b'{"theorem_names":[],"theorem_names":[]}'
        with self.assertRaisesRegex(gln.Invalid, "duplicate JSON key"):
            self.intake(comparator=raw, profile=self.rehash(raw))

    def test_invalid_configuration(self):
        for field, value in [("challenge_module", "Results.All"), ("solution_module", "Challenge"),
                             ("enable_nanoda", 0), ("permitted_axioms", ["sorryAx"])]:
            cfg = dict(self.cfg, **{field: value})
            raw = gln.encode(cfg)
            with self.subTest(field=field), self.assertRaisesRegex(gln.Invalid, "configuration"):
                self.intake(comparator=raw, profile=self.rehash(raw))

    def test_wrong_count(self):
        raw = gln.encode(dict(self.cfg, theorem_names=["Results.t"]))
        with self.assertRaisesRegex(gln.Invalid, "target count"):
            self.intake(comparator=raw, profile=self.rehash(raw))

    def test_bad_names(self):
        for name, reason in [("aux.A", "duplicate target"), ("-opt", "invalid target"),
                             ("aux C", "invalid target"), ("Quot.sound", "overlaps"),
                             ("Results.u", "target partition")]:
            raw = gln.encode(dict(self.cfg, theorem_names=["aux.A", "Results.t", "aux.B", name]))
            with self.subTest(name=name), self.assertRaisesRegex(gln.Invalid, reason):
                self.intake(comparator=raw, profile=self.rehash(raw))

    def test_bounded_regular_reads(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"large"
            with path.open("wb") as f:
                f.truncate(gln.MAX_INPUT+1)
            with self.assertRaisesRegex(gln.Invalid, "exceeds"):
                gln.bounded_read(path)
            with self.assertRaises((gln.Invalid, OSError)):
                gln.bounded_read(d)

    def test_cli_rejects_unpinned_inputs_without_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/"comparator").write_bytes(self.comparator)
            (p/"challenge").write_bytes(self.challenge)
            result = subprocess.run(
                [sys.executable, str(Path(gln.__file__)), "--comparator", str(p/"comparator"),
                 "--challenge", str(p/"challenge"), "--out-plan", str(p/"plan")],
                capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 2)
            self.assertIn("SHA-256 mismatch", result.stderr)
            self.assertFalse((p/"plan").exists())

    def test_public_pins_and_external_status(self):
        p = json.loads(gln.PROFILE.read_text(encoding="utf-8"))
        self.assertEqual(p["pin"]["commit"], "2e2c0bfdd88e")
        self.assertEqual(p["pin"]["comparator_sha256"], "ed38cb3f4b485b1110c11b77529d609d00f75b31283bc1e75ced2452e8e7b18e")
        self.assertEqual(p["pin"]["challenge_sha256"], "7192667d9446d5714487fb3907e57df3184e74b949f0810ab0477fc7f0b54e1d")
        self.assertEqual(p["r01_plan_sha256"], "d185afd9a561d981a3ba33fc7a22d0b7b2063217c4855dd6fba4b255bd5d4cab")
        self.assertEqual((p["target_count"], p["main_targets"], p["auxiliary_targets"], p["initial_batches"]),
                         (3858, 29, 3829, 89))
        self.assertEqual(p["local_proof_verdict"], "NOT_RUN")
        ext = p["external_snapshot"]
        self.assertEqual(ext["passed"] + ext["capacity_no_verdict"] + ext["rejected"], ext["total"])


if __name__ == "__main__":
    unittest.main()
