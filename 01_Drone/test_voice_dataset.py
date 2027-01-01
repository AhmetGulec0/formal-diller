import csv,json,tempfile,unittest,wave,struct
from pathlib import Path
from prepare_voice_dataset import prepare

class VoiceDatasetTests(unittest.TestCase):
    def _fixture(self,root,distinct=True,count=4):
        manifest=root/"labels.csv";rows=[]
        for i in range(count):
            p=root/f"clip{i}.wav"
            with wave.open(str(p),"wb") as f:
                f.setnchannels(1);f.setsampwidth(2);f.setframerate(16000)
                f.writeframes(struct.pack("<160h",*([i+1 if distinct else 1]*160)))
            rows.append({"speaker_id":f"S{i:02}","wav":p.name,"transcript":"üç metreye kalk"})
        with manifest.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        return manifest
    def test_speaker_disjoint(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=self._fixture(root);summary=prepare(m,root/"out")
            split=[json.loads((root/"out"/f"{part}.json").read_text()) for part in ("train","validation","test")]
            groups=[{x["speaker_id"] for x in part} for part in split]
            self.assertEqual(sum(map(len,groups)),4);self.assertEqual(len(set.union(*groups)),4)
            self.assertTrue(all(summary["splits"][p]["samples"]>0 for p in summary["splits"]))
    def test_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaisesRegex(ValueError,"Duplicate"):prepare(self._fixture(root,False),root/"out")
    def test_minimum_speakers(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaisesRegex(ValueError,"3 independent"):prepare(self._fixture(root,count=2),root/"out")
if __name__=="__main__":unittest.main(verbosity=2)
