import unittest,random,copy
from zdd_sat import *

class TestZDD(unittest.TestCase):
    def test_terminals_and_canonical(self):
        z=ZDD([1,-1,2,-2]);self.assertEqual(z.build([]),0);self.assertEqual(z.build([[]]),1)
        f={frozenset({1,2}),frozenset({-1}),frozenset()};a=z.build(f)
        self.assertEqual(z.family(a),f);self.assertEqual(z.build(reversed(list(f))),a)
        self.assertEqual(z.mk(1,0,a),a)
    def test_union(self):
        z=ZDD([1,-1,2,-2]);a={frozenset({1}),frozenset({2})};b={frozenset(),frozenset({1,-2})}
        self.assertEqual(z.family(z.union(z.build(a),z.build(b))),a|b)
    def test_binate(self):
        p=binate_profile([[1,2],[-1,-2]],2);self.assertEqual(p[1]["kind"],"binate")
        self.assertIsNotNone(p[1]["rise_witness"]);self.assertIsNotNone(p[1]["fall_witness"])
        p=binate_profile([[1,2],[-1,2]],2);self.assertTrue(p[1]["syntactic_both_signs"]);self.assertEqual(p[1]["kind"],"independent")
        p=binate_profile([[1,-2]],2);self.assertEqual(p[1]["kind"],"positive_unate");self.assertEqual(p[2]["kind"],"negative_unate")
    def test_unsat_and_tamper(self):
        f=[[1],[-1]];r=solve(f,1);self.assertTrue(verify_unsat(f,1,r["proof"]))
        corrupted=copy.deepcopy(r["proof"]);corrupted["steps"][-1]["pivot"]=2
        self.assertFalse(verify_unsat(f,1,corrupted))
    def test_empty_formula_and_empty_clause(self):
        self.assertEqual(solve([],0)["status"],"SAT")
        r=solve([[]],0);self.assertTrue(verify_unsat([[]],0,r["proof"]))
    def test_random_against_bruteforce(self):
        rng=random.Random(2026)
        for _ in range(100):
            n=4;cnf=[]
            for _ in range(rng.randint(0,9)):
                cnf.append([rng.choice([-1,1])*rng.randint(1,n) for _ in range(rng.randint(0,4))])
            expected=brute_sat(cnf,n) is not None
            for strategy in ["natural","min_product","binate_aware"]:
                for order in ["interleaved","sign_grouped"]:
                    r=solve(cnf,n,strategy,order)
                    self.assertEqual(r["status"]=="SAT",expected,(cnf,strategy,order))
                    if expected:self.assertTrue(eval_cnf(cnf,r["assignment"]))
                    else:self.assertTrue(verify_unsat(cnf,n,r["proof"]))
if __name__=="__main__":unittest.main(verbosity=2)
