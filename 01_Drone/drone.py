"""Safety controller and deterministic simulation. Never opens a MAVLink connection."""
from dataclasses import dataclass,asdict,replace
import math
from model import decode

@dataclass
class State:
    x:float=0
    y:float=0
    altitude:float=0
    heading:float=0
    speed:float=1
    armed:bool=False
    pilot_override:bool=False

MAVLINK_NAMES={"kalk":"MAV_CMD_NAV_TAKEOFF", "in":"MAV_CMD_NAV_LAND",
               "eve_dön":"MAV_CMD_NAV_RETURN_TO_LAUNCH", "bekle":"MAV_CMD_NAV_LOITER_UNLIM",
               "git":"SET_POSITION_TARGET_LOCAL_NED", "irtifa":"SET_POSITION_TARGET_LOCAL_NED",
               "dön":"MAV_CMD_CONDITION_YAW", "hız":"MAV_CMD_DO_CHANGE_SPEED"}
CRITICAL={"kalk","in","eve_dön"}
LIMITS={"altitude":20,"step":5,"radius":10,"speed":3}

def finite_number(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)

def plan(state,cmd):
    """Validate against current state, returning next simulation state and message name."""
    a=cmd.get("eylem")
    if state.pilot_override:return None,"pilot kontrolünde"
    if a not in MAVLINK_NAMES:return None,"izin dışı komut"
    if not state.armed:return None,"önce pilot simülasyonda manuel arm vermeli"
    s=replace(state)
    if a=="kalk":
        n=cmd.get("irtifa")
        if s.altitude!=0 or not finite_number(n) or not 1<=n<=LIMITS["altitude"]:return None,"kalkış sınırı"
        s.altitude=n
    elif a=="in":
        s.altitude=0;s.armed=False
    elif a=="eve_dön":
        if s.altitude<=0:return None,"uçuş gerekli"
        s.x=s.y=0;s.altitude=0;s.armed=False
    else:
        if s.altitude<=0:return None,"uçuş gerekli"
        if a=="git":
            n=cmd.get("mesafe"); direction=cmd.get("yon")
            if not finite_number(n) or not 0<n<=LIMITS["step"] or direction not in {"ileri","geri","sağ","sol"}:return None,"öteleme sınırı veya yön"
            angle=math.radians(s.heading+{"ileri":0,"geri":180,"sağ":90,"sol":-90}[direction])
            s.x=round(s.x+n*math.cos(angle),6);s.y=round(s.y+n*math.sin(angle),6)
            if math.hypot(s.x,s.y)>LIMITS["radius"]+1e-8:return None,"coğrafi sınır"
        elif a=="irtifa":
            n=cmd.get("degisim")
            if not finite_number(n) or not 0<abs(n)<=LIMITS["step"] or not 1<=s.altitude+n<=LIMITS["altitude"]:return None,"irtifa sınırı"
            s.altitude+=n
        elif a=="dön":
            n=cmd.get("aci");direction=cmd.get("yon")
            if not finite_number(n) or not 0<n<=180 or direction not in {"sağ","sol"}:return None,"dönüş sınırı"
            s.heading=(s.heading+n*(1 if direction=="sağ" else -1))%360
        elif a=="hız":
            n=cmd.get("deger")
            if not finite_number(n) or not 0<n<=LIMITS["speed"]:return None,"hız sınırı"
            s.speed=n
    return s,MAVLINK_NAMES[a]

class Controller:
    def __init__(self,model):
        self.model=model;self.state=State();self.pending=None;self.trace=[]
    def arm_manual(self):
        if not self.state.pilot_override and self.state.altitude==0:self.state.armed=True
    def override(self,on=True):
        self.state.pilot_override=on;self.pending=None
    def handle(self,text,audio=False):
        cmd,confidence,reason=decode(self.model,text)
        action=cmd["eylem"];status="reddedildi";message=None
        if self.state.pilot_override:
            reason="pilot kontrolünde";self.pending=None
        elif action=="iptal":
            self.pending=None;status="iptal";reason=""
        elif action=="onay":
            if audio:
                reason="ses tanıma güveni yok; yazılı pilot onayı gerekir"
            elif self.pending:
                cmd=self.pending;self.pending=None
                new,message=plan(self.state,cmd)
                if new is None:reason=message;message=None
                else:self.state=new;status="uygulandı";reason=""
            else:reason="bekleyen komut yok"
        elif action=="reddet":
            self.pending=None
        else:
            self.pending=None
            new,message=plan(self.state,cmd)
            if new is None:reason=message;message=None
            elif action in CRITICAL or audio:
                self.pending=cmd.copy();status="onay bekliyor";reason="";message=None
            else:self.state=new;status="uygulandı";reason=""
        row={"girdi":text,"komut":cmd,"guven":round(confidence,5),"durum":status,
             "neden":reason,"mavlink_taslak":message,"state":asdict(self.state)}
        self.trace.append(row)
        return row
