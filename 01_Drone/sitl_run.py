"""Run a bounded local-only ArduPilot Copter SITL integration test.
Launches the supplied SITL executable itself in a fresh temporary directory.
No external host, COM/serial device or physical-vehicle connection is accepted.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import socket
import subprocess
import tempfile
import time

from model import TinyEncoder
from drone import Controller

BASE=Path(__file__).resolve().parent
# Official ArduPilot stable SITL binary verified in the integration run.
TESTED_SITL_SHA256="37e8502e9dd7ed19f4e825c37e2992f4128d41f1cc92837c1dc07a172b62cb1e"
def unused_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]

def bounded_log(path):
    return "\n".join(Path(path).read_text(errors="replace").splitlines()[-250:])+"\n"

class LocalSITL:
    def __init__(self, binary, work_dir):
        from pymavlink import mavutil
        self.mavutil=mavutil
        self.m=mavutil.mavlink
        binary=Path(binary).resolve()
        if not binary.is_file():
            raise FileNotFoundError(binary)
        self.sha=hashlib.sha256(binary.read_bytes()).hexdigest()
        # Refuse an arbitrary executable that could actually be a vehicle-control
        # proxy; this integration is pinned to the documented official SITL build.
        if self.sha != TESTED_SITL_SHA256:
            raise ValueError("SITL binary does not match the tested official SHA-256.")
        self.work_dir=Path(work_dir)
        self.log_path=self.work_dir/"simulator.log"
        self.port=unused_port()
        self.frame_defaults=BASE/"sitl_stock_copter.parm"
        # Stock ArduPilot autotest defaults include virtual IMU calibration.
        # In particular, ARMING_CHECK is not changed or bypassed.
        if hashlib.sha256(self.frame_defaults.read_bytes()).hexdigest()!="5e01345b45d1c6190b28bece5638bbdd4cf1cce35e05bbbf480ab24d2b51aa0e":
            raise ValueError("Unexpected stock SITL defaults file")
        self.argv=[str(binary),"-w","--model","quad","--speedup","4",
                   "--home","41.000000,32.000000,10,0","--defaults",str(self.frame_defaults),"--serial0",f"tcp:{self.port}:wait"]
        self.proc=None
        self.link=None
        self.latest={}
        self.log=None
        self.origin=None
        self.last_heartbeat=0.0
        self.statustext=[]
    def __enter__(self):
        try:
            self.log=self.log_path.open("w",encoding="utf-8")
            self.proc=subprocess.Popen(self.argv,cwd=self.work_dir,stdin=subprocess.DEVNULL,
                                       stdout=self.log,stderr=subprocess.STDOUT)
            # Connect only after our own child reports its port; process liveness
            # is checked on every receive/send. Never accepts an input endpoint.
            wait=time.monotonic()+10
            marker=f"SERIAL0 on TCP port {self.port}"
            while time.monotonic()<wait:
                self._assert_alive()
                if marker in self.log_path.read_text(errors="replace"):
                    break
                time.sleep(.15)
            else:
                raise TimeoutError("SITL did not report its isolated TCP port")
            self.link=self.mavutil.mavlink_connection(f"tcp:127.0.0.1:{self.port}",
                    source_system=255,source_component=190,autoreconnect=False,retries=1)
            msg=self.wait("HEARTBEAT",lambda m:m.autopilot==self.m.MAV_AUTOPILOT_ARDUPILOTMEGA,
                          timeout=25)
            if msg.type!=self.m.MAV_TYPE_QUADROTOR:
                raise RuntimeError("Unexpected simulated vehicle type")
            self.link.target_system=msg.get_srcSystem()
            self.link.target_component=msg.get_srcComponent()
            self.link.mav.request_data_stream_send(self.link.target_system,
                self.link.target_component,self.m.MAV_DATA_STREAM_ALL,10,1)
            self.wait("GPS_RAW_INT",lambda m:m.fix_type>=3,timeout=35)
            self.wait("EKF_STATUS_REPORT",lambda m:(m.flags & 16)==16,timeout=30)
            self.wait("LOCAL_POSITION_NED",timeout=20)
            return self
        except BaseException:
            self.close()
            raise
    def close(self):
        if self.link is not None:
            self.link.close()
            self.link=None
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=4)
            self.proc=None
        if self.log is not None:
            self.log.close()
            self.log=None
    def __exit__(self,*exc):
        self.close()
    def _assert_alive(self):
        if self.proc is None or self.proc.poll() is not None:
            raise RuntimeError("Local SITL process stopped; commands forbidden")
    def _pulse(self):
        self._assert_alive()
        if self.link is not None and time.monotonic()-self.last_heartbeat>=1:
            self.link.mav.heartbeat_send(self.m.MAV_TYPE_GCS,self.m.MAV_AUTOPILOT_INVALID,0,0,0)
            self.last_heartbeat=time.monotonic()
    def wait(self,name,predicate=lambda m:True,timeout=20):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            self._assert_alive()
            self._pulse()
            msg=self.link.recv_match(blocking=True,timeout=min(.25,max(0,end-time.monotonic())))
            if msg is None:
                continue
            self.latest[msg.get_type()]=msg
            if msg.get_type()=="STATUSTEXT":
                self.statustext.append(str(msg.text)); print("SITL:",msg.text,flush=True)
            if msg.get_type()==name and predicate(msg):
                return msg
        raise TimeoutError("Telemetry timeout: "+name)
    def command(self,command,*params):
        self._pulse()
        values=list(params)+[0.0]*(7-len(params))
        self.link.mav.command_long_send(self.link.target_system,self.link.target_component,
                                       command,0,*values)
        ack=self.wait("COMMAND_ACK",lambda m:m.command==command,timeout=8)
        if ack.result!=self.m.MAV_RESULT_ACCEPTED:
            raise RuntimeError(f"MAVLink command {command} rejected: {ack.result}")
        return int(ack.result)
    def mode(self,name):
        mode=self.link.mode_mapping()[name]
        self._pulse()
        self.link.set_mode(mode)
        h=self.wait("HEARTBEAT",lambda m:m.custom_mode==mode,timeout=12)
        return self.mavutil.mode_string_v10(h)
    def arm_by_pilot(self):
        self.mode("GUIDED")
        # Require the simulator itself to report its pre-arm checks healthy.
        bit=self.m.MAV_SYS_STATUS_PREARM_CHECK
        self.wait("SYS_STATUS",lambda m: (m.onboard_control_sensors_present & bit)!=0 and (m.onboard_control_sensors_health & bit)!=0,timeout=30)
        # Never bypass arming checks. This is the initial scripted pilot action,
        # not a speech-accessible command.
        self.command(self.m.MAV_CMD_COMPONENT_ARM_DISARM,1)
        self.wait("HEARTBEAT",lambda m:bool(m.base_mode & self.m.MAV_MODE_FLAG_SAFETY_ARMED),timeout=12)
        loc=self.wait("LOCAL_POSITION_NED",timeout=6)
        self.origin=(loc.x,loc.y,loc.z)
    def apply(self,row):
        self._assert_alive()
        cmd=row["komut"]
        st=row["state"]
        action=cmd["eylem"]
        ack=None
        if self.origin is None:
            raise RuntimeError("Pilot initialization required")
        ox,oy,oz=self.origin
        if action=="kalk":
            ack=self.command(self.m.MAV_CMD_NAV_TAKEOFF,0,0,0,0,0,0,cmd["irtifa"])
            g=self.wait("GLOBAL_POSITION_INT",lambda m:abs(m.relative_alt/1000-cmd["irtifa"])<=.6,timeout=25)
            return {"ack":ack,"relative_alt_m":g.relative_alt/1000,"target_alt_m":cmd["irtifa"]}
        if action in ("git","irtifa"):
            tx,ty,tz=ox+st["x"],oy+st["y"],oz-st["altitude"]
            self._pulse()
            self.link.mav.set_position_target_local_ned_send(
                0,self.link.target_system,self.link.target_component,
                self.m.MAV_FRAME_LOCAL_NED,0x0DF8,tx,ty,tz,0,0,0,0,0,0,0,0)
            # No COMMAND_ACK exists for this message: success is measured by
            # the aircraft simulator's NED telemetry, not by send completion.
            accepted=self.wait("LOCAL_POSITION_NED",lambda m:math.dist((m.x,m.y,m.z),(tx,ty,tz))<=.8,timeout=25)
            return {"target_ned_m":[round(v,3) for v in [tx,ty,tz]],
                    "measured_ned_m":[round(v,3) for v in [accepted.x,accepted.y,accepted.z]],
                    "position_error_m":round(math.dist((accepted.x,accepted.y,accepted.z),(tx,ty,tz)),3)}
        if action=="dön":
            ack=self.command(self.m.MAV_CMD_CONDITION_YAW,st["heading"],30,1 if cmd["yon"]=="sağ" else -1,0)
            attainable=self.wait("ATTITUDE",lambda m:abs((math.degrees(m.yaw)-st["heading"]+180)%360-180)<=8,timeout=20)
            return {"ack":ack,"measured_yaw_deg":round(math.degrees(attainable.yaw)%360,2),
                    "target_yaw_deg":st["heading"]}
        if action=="hız":
            ack=self.command(self.m.MAV_CMD_DO_CHANGE_SPEED,1,cmd["deger"],-1)
            return {"ack":ack,"target_speed_m_s":cmd["deger"],"measurement":"command ACK only (hovering)"}
        if action=="bekle":
            ack=self.command(self.m.MAV_CMD_NAV_LOITER_UNLIM)
            loiter=self.link.mode_mapping()["LOITER"]
            h=self.wait("HEARTBEAT",lambda m:m.custom_mode==loiter,timeout=12)
            return {"ack":ack,"actual_mode":self.mavutil.mode_string_v10(h)}
        if action in ("eve_dön","in"):
            mode="RTL" if action=="eve_dön" else "LAND"
            ack=self.command(self.m.MAV_CMD_NAV_RETURN_TO_LAUNCH if action=="eve_dön" else self.m.MAV_CMD_NAV_LAND)
            desired=self.link.mode_mapping()[mode]
            self.wait("HEARTBEAT",lambda m:m.custom_mode==desired,timeout=12)
            h=self.wait("HEARTBEAT",lambda m:not(m.base_mode & self.m.MAV_MODE_FLAG_SAFETY_ARMED),timeout=65)
            g=self.wait("GLOBAL_POSITION_INT",timeout=8)
            loc=self.wait("LOCAL_POSITION_NED",timeout=8)
            home_error=math.hypot(loc.x-ox,loc.y-oy)
            if abs(g.relative_alt)>800 or (action=="eve_dön" and home_error>2):
                raise AssertionError("SITL did not return safely to the requested target")
            return {"ack":ack,"actual_mode":self.mavutil.mode_string_v10(h),
                    "armed":False,"relative_alt_m":g.relative_alt/1000,
                    "home_horizontal_error_m":round(home_error,3)}
        raise ValueError("MAVLink action not supported: "+action)

def run(binary,output,whisper_model=None):
    report={"scope":"pinned official ArduPilot Copter binary, local SITL subprocess only",
            "simulated":True,"physical_hardware":False,"commands":[]}
    controller=Controller(TinyEncoder.load(BASE/"tiny_model"))
    scenario=[("üç metreye kalk",False),("onayla",False),
              ("iki metre ileri git",False),("üç metre sola kay",False),
              ("bir metre yüksel",False),("doksan derece sağa dön",False),
              ("hızı saniyede bir metre yap",False)]
    if whisper_model:
        # A known successful benchmark WAV is used for the live demonstration;
        # evaluation of the full ASR corpus remains separate.
        from evaluate_asr import OfflineWhisper
        asr=OfflineWhisper(whisper_model)
        transcript=asr.transcribe(BASE/"asr_samples"/"sample_08.wav")
        report["speech_demo"]={"file":"asr_samples/sample_08.wav","asr":"Whisper tiny",
                               "transcript":transcript,"manual_written_confirmation":True}
        scenario.extend([(transcript,True),("onayla",False)])
    else:
        scenario.append(("bekle",False))
    scenario.extend([("eve dön",False),("onayla",False)])
    out=Path(output)
    with tempfile.TemporaryDirectory(prefix="odev-arducopter-") as work:
        bridge=LocalSITL(binary,work)
        report["simulator_sha256"]=bridge.sha
        report["command_line"]=bridge.argv
        try:
            with bridge:
                bridge.arm_by_pilot()
                controller.arm_manual()
                report["pilot_arm_verified"]=True
                for text,audio in scenario:
                    row=controller.handle(text,audio=audio)
                    print(text,"=>",row["durum"],flush=True)
                    entry={"input":text,"audio_source":audio,"controller":row}
                    report["commands"].append(entry)
                    if row["durum"]=="reddedildi":
                        raise AssertionError("Required scenario command rejected: "+text)
                    if row["durum"]=="uygulandı":
                        entry["sitl_telemetry"]=bridge.apply(row)
                        print("   verified:",entry["sitl_telemetry"],flush=True)
                report["status"]="PASS"
                report["statustext"]=bridge.statustext
        except Exception as exc:
            report["status"]="FAIL"
            report["statustext"]=bridge.statustext
            report["error"]=f"{type(exc).__name__}: {exc}"
        finally:
            if bridge.log_path.exists():
                (out.parent/"sitl_simulator.log").write_text(bounded_log(bridge.log_path),encoding="utf-8")
            out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("SITL",report["status"],report.get("error",""),flush=True)
    return report["status"]=="PASS"
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--arducopter",required=True)
    p.add_argument("--output",default=str(BASE/"sitl_results.json"))
    p.add_argument("--whisper-model")
    args=p.parse_args()
    raise SystemExit(0 if run(args.arducopter,args.output,args.whisper_model) else 1)
