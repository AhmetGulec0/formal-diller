import unittest
from pathlib import Path
from model import TinyEncoder,decode,numbers
from drone import Controller,State,plan
from demo import SCENARIO

class TestDrone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=TinyEncoder.load(Path(__file__).parent/"tiny_model")
    def test_numeric_words(self):self.assertEqual(numbers("doksan derece, kırk beş metre"),[90,45])
    def test_low_confidence_and_forbidden(self):
        for text in ["motoru çalıştır","kalkma","iki metre ileri git ve in","-3 metre ileri git","2.5 metre sağa git"]:
            self.assertEqual(decode(self.model,text)[0]["eylem"],"reddet",text)
    def test_out_of_domain_regression(self):
        texts=["lütfen bana kahve yap","hızlı araba sür","dronu satın almak istiyorum","yarın havalanacağız",
               "sağa dönmek istiyorum","kalkış saatini söyle","bana eve dönüş yolunu göster","üç metre kumaş al",
               "sağa üç metre uzakta ağaç var","yere inen yağmur","uçuş iptal mi","onayla kelimesi ne anlama gelir",
               "iniş hakkında bilgi ver","ileri gitmek yasak","bir metre yükselme lütfen","bilgisayarı aç",
               "iki üç metre ileri git","3.5 metre ilerle","beş metre değil iki metre git"]
        for text in texts:self.assertEqual(decode(self.model,text)[0]["eylem"],"reddet",text)
    def test_boundaries(self):
        s=State(x=9,altitude=3,armed=True)
        for cmd in [{"eylem":"git","yon":"ileri","mesafe":2},{"eylem":"irtifa","degisim":-4},
                    {"eylem":"hız","deger":8},{"eylem":"git","yon":"sağ","mesafe":float("nan")}]:
            self.assertIsNone(plan(s,cmd)[0],cmd)
    def test_manual_arm_and_confirmation(self):
        c=Controller(self.model)
        self.assertEqual(c.handle("üç metreye kalk")["durum"],"reddedildi")
        c.arm_manual()
        self.assertEqual(c.handle("üç metreye kalk")["durum"],"onay bekliyor")
        self.assertEqual(c.state.altitude,0)
        c.handle("onayla");self.assertEqual(c.state.altitude,3)
    def test_pilot_and_audio_confirmation(self):
        c=Controller(self.model);c.arm_manual();c.handle("üç metreye kalk");c.handle("onayla")
        self.assertEqual(c.handle("iki metre ileri git",audio=True)["durum"],"onay bekliyor")
        self.assertEqual(c.handle("onayla",audio=True)["durum"],"reddedildi")
        c.override();self.assertEqual(c.handle("onayla")["durum"],"reddedildi");self.assertEqual(c.state.x,0)
    def test_scenario(self):
        c=Controller(self.model);c.arm_manual()
        rows=[c.handle(text) for text in SCENARIO]
        self.assertNotIn("reddedildi",[r["durum"] for r in rows],rows)
        self.assertEqual((c.state.x,c.state.y,c.state.altitude),(0,0,0))
        self.assertFalse(c.state.armed)
if __name__=="__main__":unittest.main(verbosity=2)
