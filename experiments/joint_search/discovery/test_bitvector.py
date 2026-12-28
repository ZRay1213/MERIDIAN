"""Small fixed-width proof regression for FIR, Conv2D and MatMul."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

import bilinear
import bitvector
import linear

HERE = Path(__file__).resolve().parent

def task(split, name):
    return json.loads((HERE / "tasks" / split / f"{name}.json").read_text())

class BitVectorProof(unittest.TestCase):
    def test_linear_fir_and_conv2d_pass(self):
        q = task("train", "tf1")
        spec = dict(program=[[0, 1, 1, 2], [1, 2, 1, 2]], residual=[21, 9, 3], tree=0, late=False)
        proof = bitvector.prove_bitvector(q, spec)
        self.assertEqual(proof["status"], "proved")
        self.assertEqual(proof["kind"], "linear-bitvector")
        self.assertGreaterEqual(proof["intermediate_checks"], 3)

        conv = task("holdout", "c1")
        cspec = dict(program=[], residual=[5], tree=0, late=True)
        cproof = bitvector.prove_bitvector(conv, cspec)
        self.assertEqual(cproof["status"], "proved")

    def test_linear_narrow_node_is_rejected(self):
        q = task("train", "tf1")
        spec = dict(program=[[0, 1, 1, 2], [1, 2, 1, 2]], residual=[21, 9, 3], tree=0, late=False)
        _, cert = linear.generate(q, spec)
        bad = deepcopy(cert)
        bad["nodes"][0]["width"] -= 1
        with self.assertRaises(bitvector.BitVectorProofFailure) as exc:
            bitvector.prove_linear_bitvector(q, spec, bad)
        self.assertIn("node:", str(exc.exception))

    def test_bilinear_pass_and_narrow_product_is_rejected(self):
        q = task("train", "tm1")
        spec = dict(h=1, motion=0, cut=0, order=0, tree=0)
        proof = bitvector.prove_bitvector(q, spec)
        self.assertEqual(proof["status"], "proved")
        _, cert = bilinear.generate(q, spec)
        bad = deepcopy(cert)
        bad["products"][0]["bits"] -= 1
        with self.assertRaises(bitvector.BitVectorProofFailure) as exc:
            bitvector.prove_bilinear_bitvector(q, spec, bad)
        self.assertIn("product:p0", str(exc.exception))

    def test_bilinear_mutated_identity_is_rejected(self):
        q = task("train", "tm1")
        spec = dict(h=1, motion=0, cut=0, order=0, tree=0)
        _, cert = bilinear.generate(q, spec)
        bad = deepcopy(cert)
        bad["transforms"][0]["coeff"] = -1
        with self.assertRaises(bitvector.BitVectorProofFailure):
            bitvector.prove_bilinear_bitvector(q, spec, bad)

if __name__ == "__main__":
    unittest.main()
