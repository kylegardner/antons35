#!/usr/bin/env python3
"""Antons35 SITL flight-test driver (pymavlink). Sim only.

Connects to MAVProxy's extra output (udpin:127.0.0.1:14571). Each test is a
subcommand; every run records telemetry to sim/logs/<name>_<time>.csv.

    python3 sim/ft.py status
    python3 sim/ft.py param NAME [VALUE]
    python3 sim/ft.py <test> ...       (see main())
"""
import csv
import math
import os
import sys
import time

from pymavlink import mavutil

HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, "logs")
CONN = os.environ.get("FT_CONN", "udpin:127.0.0.1:14571")

# Sandfly (YSFY) runway 10 threshold and true bearing to the 28 end
THR = (-42.9817557, 147.2054928)
RWY_BRG = 101.9
RWY_LEN = 646.0
FIELD_ALT = 193.0

MODES = {"MANUAL": 0, "CIRCLE": 1, "STABILIZE": 2, "FBWA": 5, "FBWB": 6, "CRUISE": 7,
         "AUTOTUNE": 8, "AUTO": 10, "RTL": 11, "LOITER": 12, "GUIDED": 15}


def rwy(x, y):
    """Runway frame (x along runway 10 from the threshold, y right) -> lat, lon."""
    b = math.radians(RWY_BRG)
    n = x * math.cos(b) - y * math.sin(b)
    e = x * math.sin(b) + y * math.cos(b)
    lat = THR[0] + n / 111320.0
    lon = THR[1] + e / (111320.0 * math.cos(math.radians(THR[0])))
    return lat, lon


class FT:
    def __init__(self, name="run"):
        self.m = mavutil.mavlink_connection(CONN, source_system=255)
        self.m.wait_heartbeat(timeout=30)
        self.st = {}
        self.rows = []
        self.name = name
        self.t0 = time.time()
        self.rc = [0] * 8
        self.last_rc = 0
        self.texts = []
        for sid, hz in ((30, 20), (74, 20), (36, 20), (33, 10), (26, 20), (62, 10), (168, 2), (1, 2),
                        (65, 10), (29, 10)):
            self.m.mav.command_long_send(1, 1, 511, 0, sid, 1e6 / hz, 0, 0, 0, 0, 0)

    # ---------------------------------------------------------------- telemetry
    def pump(self, dt=0.0):
        end = time.time() + dt
        while True:
            msg = self.m.recv_match(blocking=True, timeout=0.02)
            if msg is not None:
                t = msg.get_type()
                if t == "STATUSTEXT":
                    s = msg.text
                    self.texts.append(s)
                    print(f"  [{time.time() - self.t0:6.1f}] AP: {s}", flush=True)
                elif t != "BAD_DATA":
                    self.st[t] = msg
            if self.rc_active() and time.time() - self.last_rc > 0.1:
                self.send_rc()
            if self.st.get("ATTITUDE") is not None and (not self.rows or time.time() - self.rows[-1]["t_wall"] >= 0.05):
                self.record()
            if time.time() >= end:
                break

    def rc_active(self):
        return any(self.rc)

    def send_rc(self):
        self.m.mav.rc_channels_override_send(1, 1, *self.rc)
        self.last_rc = time.time()

    def g(self, t, f, d=float("nan")):
        m = self.st.get(t)
        return getattr(m, f, d) if m is not None else d

    def record(self):
        r = {"t_wall": time.time(), "t": round(time.time() - self.t0, 3),
             "mode": self.mode(),
             "roll": math.degrees(self.g("ATTITUDE", "roll")), "pitch": math.degrees(self.g("ATTITUDE", "pitch")),
             "yaw": math.degrees(self.g("ATTITUDE", "yaw")),
             "p": math.degrees(self.g("ATTITUDE", "rollspeed")), "q": math.degrees(self.g("ATTITUDE", "pitchspeed")),
             "r": math.degrees(self.g("ATTITUDE", "yawspeed")),
             "ias": self.g("VFR_HUD", "airspeed"), "gs": self.g("VFR_HUD", "groundspeed"),
             "thr": self.g("VFR_HUD", "throttle"), "climb": self.g("VFR_HUD", "climb"),
             "alt": self.g("GLOBAL_POSITION_INT", "relative_alt") / 1000.0,
             "lat": self.g("GLOBAL_POSITION_INT", "lat") / 1e7, "lon": self.g("GLOBAL_POSITION_INT", "lon") / 1e7,
             "az": self.g("SCALED_IMU", "zacc") / 1000.0 * -1,  # g, +1 in level flight
             "ail": self.g("SERVO_OUTPUT_RAW", "servo1_raw"), "elev": self.g("SERVO_OUTPUT_RAW", "servo2_raw"),
             "thr_pwm": self.g("SERVO_OUTPUT_RAW", "servo3_raw"), "rud": self.g("SERVO_OUTPUT_RAW", "servo4_raw"),
             "flap": self.g("SERVO_OUTPUT_RAW", "servo5_raw"),
             "nav_pitch": self.g("NAV_CONTROLLER_OUTPUT", "nav_pitch"), "aspd_err": self.g("NAV_CONTROLLER_OUTPUT", "aspd_error"),
             "alt_err": self.g("NAV_CONTROLLER_OUTPUT", "alt_error"),
             "wind_dir": self.g("WIND", "direction"), "wind_spd": self.g("WIND", "speed"),
             "wp": self.g("MISSION_CURRENT", "seq")}
        self.rows.append(r)

    def save(self):
        os.makedirs(LOGS, exist_ok=True)
        p = os.path.join(LOGS, f"{self.name}_{time.strftime('%H%M%S')}.csv")
        if self.rows:
            with open(p, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=[k for k in self.rows[0] if k != "t_wall"], extrasaction="ignore")
                w.writeheader()
                for r in self.rows:
                    w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "t_wall"})
            print("log:", p)
        return p

    def mode(self):
        hb = self.st.get("HEARTBEAT")
        if hb is None:
            return "?"
        for k, v in MODES.items():
            if v == hb.custom_mode:
                return k
        return str(hb.custom_mode)

    def armed(self):
        hb = self.st.get("HEARTBEAT")
        return bool(hb and hb.base_mode & 128)

    # ---------------------------------------------------------------- commands
    def set_mode(self, name):
        for _ in range(10):
            self.m.mav.command_long_send(1, 1, 176, 0, 1, MODES[name], 0, 0, 0, 0, 0)
            self.pump(0.5)
            if self.mode() == name:
                return True
        print("mode change failed:", name)
        return False

    def param(self, name, value=None):
        if value is not None:
            self.m.mav.param_set_send(1, 1, name.encode(), float(value), 9)
        else:
            self.m.mav.param_request_read_send(1, 1, name.encode(), -1)
        end = time.time() + 3
        while time.time() < end:
            msg = self.m.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.5)
            if msg and msg.param_id == name:
                return msg.param_value
        return None

    def cmd(self, c, *p):
        p = list(p) + [0] * (7 - len(p))
        self.m.mav.command_long_send(1, 1, c, 0, *p)
        end = time.time() + 3
        while time.time() < end:
            msg = self.m.recv_match(type="COMMAND_ACK", blocking=True, timeout=0.5)
            if msg and msg.command == c:
                return msg.result
        return None

    def arm(self):
        for _ in range(15):
            r = self.cmd(400, 1)
            self.pump(1)
            if self.armed():
                return True
            print("arm result", r)
            self.pump(3)
        return False

    def sticks(self, ail=0.0, elev=0.0, thr=None, rud=0.0):
        """Stick positions -1..1 (elev + = nose up), throttle 0..1, None = release."""
        self.rc[0] = int(1500 + 500 * ail)
        self.rc[1] = int(1500 + 500 * elev)
        self.rc[2] = 0 if thr is None else int(1000 + 1000 * thr)
        self.rc[3] = int(1500 + 500 * rud)
        self.send_rc()

    def release(self):
        self.rc = [1500, 1500, 1000, 1500, 0, 0, 0, 0]
        self.send_rc()

    def upload_mission(self, items):
        """items: list of (cmd, p1..p4, lat, lon, alt)."""
        m = self.m
        m.mav.mission_count_send(1, 1, len(items) + 1, 0)
        home = (0, 0, 0, 0, 0, 0, 0)
        allitems = [(16,) + home] + items
        sent = set()
        end = time.time() + 20
        while time.time() < end:
            msg = m.recv_match(type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"], blocking=True, timeout=1)
            if msg is None:
                continue
            if msg.get_type() == "MISSION_ACK":
                print("mission ack", msg.type, f"({len(items)} items)")
                return msg.type == 0
            s = msg.seq
            it = allitems[s]
            c, p1, p2, p3, p4, lat, lon, alt = it
            frame = 3 if c not in (177, 189) else 2
            m.mav.mission_item_int_send(1, 1, s, frame, c, 0, 1, p1, p2, p3, p4,
                                        int(lat * 1e7), int(lon * 1e7), alt, 0)
            sent.add(s)
        return False

    def wait(self, cond, timeout, step=0.2):
        end = time.time() + timeout
        while time.time() < end:
            self.pump(step)
            if cond():
                return True
        return False

    def status(self):
        self.pump(2)
        print(f"mode {self.mode()} armed {self.armed()} alt {self.g('GLOBAL_POSITION_INT','relative_alt')/1000:.1f} m "
              f"ias {self.g('VFR_HUD','airspeed'):.1f} gs {self.g('VFR_HUD','groundspeed'):.1f} "
              f"hdg {self.g('VFR_HUD','heading')} thr {self.g('VFR_HUD','throttle')} "
              f"pitch {math.degrees(self.g('ATTITUDE','pitch')):.1f} roll {math.degrees(self.g('ATTITUDE','roll')):.1f} "
              f"wind {self.g('WIND','direction'):.0f}/{self.g('WIND','speed'):.1f} "
              f"wp {self.g('MISSION_CURRENT','seq')} gps {self.g('GPS_RAW_INT','fix_type')}")
        pos = self.st.get("GLOBAL_POSITION_INT")
        if pos:
            print(f"  lat {pos.lat/1e7:.6f} lon {pos.lon/1e7:.6f} amsl {pos.alt/1000:.1f}")


class XP:
    """Read X-Plane datarefs over UDP (RREF), independent of SITL."""

    def __init__(self, drefs, hz=10, port=49000):
        import socket
        import struct
        self.struct = struct
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind(("127.0.0.1", 0))
        self.s.settimeout(0.5)
        self.addr = ("127.0.0.1", port)
        self.drefs = drefs
        self.vals = {}
        for i, d in enumerate(drefs):
            self.s.sendto(b"RREF\0" + struct.pack("<ii400s", hz, i, d.encode()), self.addr)

    def read(self, n=3):
        """Drain everything queued, so the values are the latest ones."""
        self.s.settimeout(0.3)
        got = 0
        while True:
            try:
                data, _ = self.s.recvfrom(4096)
                got += 1
                self.s.settimeout(0.0)
            except OSError:
                if got:
                    break
                n -= 1
                if n <= 0:
                    break
                continue
            if data[:4] == b"RREF":
                for k in range(5, len(data), 8):
                    i, v = self.struct.unpack("<if", data[k:k + 8])
                    if 0 <= i < len(self.drefs):
                        self.vals[self.drefs[i]] = v
        return self.vals

    def close(self):
        for i, d in enumerate(self.drefs):
            self.s.sendto(b"RREF\0" + self.struct.pack("<ii400s", 0, i, d.encode()), self.addr)
        self.s.close()


def rwy_xy(lat, lon):
    """lat, lon -> runway frame (x along runway 10 from the threshold, y right)."""
    b = math.radians(RWY_BRG)
    n = (lat - THR[0]) * 111320.0
    e = (lon - THR[1]) * 111320.0 * math.cos(math.radians(THR[0]))
    return n * math.cos(b) + e * math.sin(b), -n * math.sin(b) + e * math.cos(b)


def where(f):
    f.status()
    p = f.st.get("GLOBAL_POSITION_INT")
    if p:
        x, y = rwy_xy(p.lat / 1e7, p.lon / 1e7)
        print(f"  runway frame x {x:.0f} m y {y:.0f} m")


if __name__ == "__main__":
    f = FT(sys.argv[1] if len(sys.argv) > 1 else "status")
    if len(sys.argv) > 1 and sys.argv[1] == "param":
        print(sys.argv[2], f.param(sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else None))
    else:
        where(f)
