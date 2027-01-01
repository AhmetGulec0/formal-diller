import unittest
from logic_cpu import *
from demo import PROGRAM
P=Proposition
class TestLogicCPU(unittest.TestCase):
    def test_full_adder(self):
        for a,b,c in product([0,1],repeat=3):
            s,carry=full_adder(a,b,c);self.assertEqual(s+2*carry,a+b+c)
    def test_alu_exhaustive(self):
        for a,b in product(range(256),repeat=2):
            s,c=add8(a,b);self.assertEqual(s+256*c,a+b)
        self.assertEqual(bitop(170,85,"AND"),0);self.assertEqual(bitop(170,85,"OR"),255)
        self.assertEqual(bitop(170,85,"XOR"),255);self.assertEqual(bitop(170,0,"NOT"),85)
    def test_barbara_and_celarent(self):
        l=Logic();l.facts=[P("A","öğrenci","insan"),P("A","insan","ölümlü")]
        self.assertEqual(l.query(P("A","öğrenci","ölümlü"))["status"],"entailed")
        l.facts.append(P("E","ölümlü","taş"))
        self.assertEqual(l.query(P("E","öğrenci","taş"))["status"],"entailed")
    def test_existential_and_empty_classes(self):
        l=Logic();l.facts=[P("A","x","y")]
        r=l.query(P("I","x","y"));self.assertEqual(r["status"],"unknown");self.assertIsNotNone(r["countermodel"])
        l.facts.append(P("I","x","x"));self.assertEqual(l.query(P("I","x","y"))["status"],"entailed")
        self.assertEqual(l.query(P("O","x","y"))["status"],"refuted")
    def test_inconsistency(self):
        l=Logic();l.facts=[P("A","x","y"),P("O","x","y")]
        self.assertEqual(l.query(P("A","x","z"))["status"],"inconsistent")
    def test_five_predicables(self):
        l=Logic();l.definitions=[FivePredicables("cihaz","bilgisayar","programlanabilir","kod_yürütebilir","mavi")]
        self.assertEqual(l.query(P("A","bilgisayar","cihaz"))["status"],"entailed")
        self.assertEqual(l.query(P("A","bilgisayar","programlanabilir"))["status"],"entailed")
        self.assertEqual(l.query(P("A","bilgisayar","kod_yürütebilir"))["status"],"entailed")
        self.assertEqual(l.query(P("A","bilgisayar","mavi"))["status"],"unknown")
    def test_virtual_cpu(self):
        cpu=CPU(PROGRAM);cpu.run()
        self.assertTrue(cpu.halted);self.assertEqual(cpu.ram[0],4)
        self.assertEqual(cpu.outputs,[4,1,1,1,2]);self.assertNotIn(99,cpu.reg)
        self.assertEqual(cpu.trace[2]["C"],1)
    def test_memory_and_budget(self):
        with self.assertRaises(ValueError):CPU([["LOAD",0,16]]).run()
        with self.assertRaises(RuntimeError):CPU([["JMP",0]]).run(10)
if __name__=="__main__":unittest.main(verbosity=2)
