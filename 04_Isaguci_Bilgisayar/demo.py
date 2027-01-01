import json
from pathlib import Path
from logic_cpu import CPU
BASE=Path(__file__).resolve().parent
PROGRAM=[
  ["LOADI",0,250],["LOADI",1,10],["ADD",2,0,1],["STORE",2,0],["LOAD",3,0],["PRINT",3],
  ["FACT","A","öğrenci","insan"],["FACT","A","insan","ölümlü"],["QUERY",0,"A","öğrenci","ölümlü"],["PRINT",0],
  ["FACT","E","metal","canlı"],["FACT","I","öğrenci","insan"],["FACT","A","insan","canlı"],
  ["QUERY",1,"E","öğrenci","metal"],["PRINT",1],
  ["DEFINE","cihaz","bilgisayar","programlanabilir","kod_yürütebilir","mavi"],
  ["QUERY",2,"A","bilgisayar","kod_yürütebilir"],["PRINT",2],
  ["QUERY",3,"A","bilgisayar","mavi"],["PRINT",3], # accident is not universal; should be unknown (2)
  ["LOADI",0,0],["CMP",0,0],["JZ",24],["LOADI",1,99],["HALT"]]
def main():
    cpu=CPU(PROGRAM);cpu.run()
    payload={"program":PROGRAM,"outputs":cpu.outputs,"registers":cpu.reg,"ram":cpu.ram,"trace":cpu.trace}
    (BASE/"demo_trace.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2))
    print("8-bit 250+10 =",cpu.ram[0],"(carry 1 was recorded)")
    print("Kıyas/çıkarım sonuç kodları:",cpu.outputs[1:],"(1=kanıtlandı, 0=çürütüldü, 2=belirsiz, 3=çelişkili)")
    for item in cpu.trace:
        if item["ir"][0]=="QUERY":print(item["ir"][2:],item["note"]["status"])
if __name__=="__main__":main()
