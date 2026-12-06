import ctypes
import math
import os
import random
import sys
import tkinter as tk
from src.audio_synth import RetroSynth

GRID_W = 24
GRID_H = 18
MAX_ENEMIES = 32
MAX_SERVERS = 8
MAX_FIREWALLS = 48

# Isometric 3D Projection Constants
ISO_W = 19.0
ISO_H = 9.5
Z_SCALE = 26.0

NODE_NAMES = [
    "dns-01", "lb-nginx", "api-01", "api-02",
    "auth-sso", "redis-01", "db-master", "backup-s3"
]

AUD_PATCH    = 1 << 0
AUD_SQUASH   = 1 << 1
AUD_ALARM    = 1 << 2
AUD_EMP      = 1 << 3
AUD_REWIND   = 1 << 4
AUD_SCAN     = 1 << 5
AUD_TRACE    = 1 << 6
AUD_BOSS     = 1 << 7
AUD_GAMEOVER = 1 << 8

class CEnemy(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("pid", ctypes.c_int),
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("z", ctypes.c_float),
        ("vx", ctypes.c_float),
        ("vy", ctypes.c_float),
        ("type", ctypes.c_int),
        ("hp", ctypes.c_int),
        ("maxHp", ctypes.c_int),
        ("active", ctypes.c_int),
        ("revealed", ctypes.c_int),
        ("targetNode", ctypes.c_int),
    ]

class CServer(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("height", ctypes.c_float),
        ("health", ctypes.c_int),
        ("encrypted", ctypes.c_int),
        ("isolated", ctypes.c_int),
        ("cpuLoad", ctypes.c_int),
        ("memLoad", ctypes.c_int),
    ]

class CFirewall(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("ttl", ctypes.c_int),
    ]

class RenderState(ctypes.Structure):
    _pack_ = 1
    _fields_ = [
        ("playerX", ctypes.c_float),
        ("playerY", ctypes.c_float),
        ("playerZ", ctypes.c_float),
        ("score", ctypes.c_int),
        ("highScore", ctypes.c_int),
        ("slaNines", ctypes.c_int),
        ("uptime", ctypes.c_int),
        ("energy", ctypes.c_int),
        ("wave", ctypes.c_int),
        ("gameOver", ctypes.c_int),
        ("empRadius", ctypes.c_float),
        ("empX", ctypes.c_float),
        ("empY", ctypes.c_float),
        ("screenShake", ctypes.c_int),
        ("scanTimer", ctypes.c_int),
        ("traceActive", ctypes.c_int),
        ("traceX1", ctypes.c_float),
        ("traceY1", ctypes.c_float),
        ("traceX2", ctypes.c_float),
        ("traceY2", ctypes.c_float),
        ("traceTimer", ctypes.c_int),
        ("serverCount", ctypes.c_int),
        ("servers", CServer * MAX_SERVERS),
        ("enemyCount", ctypes.c_int),
        ("enemies", CEnemy * MAX_ENEMIES),
        ("firewallCount", ctypes.c_int),
        ("firewalls", CFirewall * MAX_FIREWALLS),
    ]

def load_cpp_engine():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = ["engine.dll", "libengine.so", "libengine.dylib", "build/engine.dll", "build/libengine.so"]
    for name in candidates:
        path = os.path.join(base_dir, name)
        if os.path.exists(path):
            lib = ctypes.CDLL(path)
            lib.move_player.argtypes = [ctypes.c_float, ctypes.c_float]
            lib.trace_and_block.argtypes = [ctypes.c_float, ctypes.c_float]
            lib.trace_and_block.restype = ctypes.c_int
            lib.update_tick.argtypes = [ctypes.c_float]
            lib.get_render_state.argtypes = [ctypes.POINTER(RenderState)]
            lib.pop_audio_events.restype = ctypes.c_int
            lib.cmd_kill_pid.argtypes = [ctypes.c_int]
            lib.cmd_kill_pid.restype = ctypes.c_int
            lib.cmd_kill9_subnet.restype = ctypes.c_int
            lib.cmd_iptables.restype = ctypes.c_int
            lib.cmd_zfs_rollback.argtypes = [ctypes.c_int]
            lib.cmd_zfs_rollback.restype = ctypes.c_int
            lib.cmd_systemctl_restart.argtypes = [ctypes.c_int]
            lib.cmd_systemctl_restart.restype = ctypes.c_int
            lib.cmd_isolate_node.argtypes = [ctypes.c_int]
            lib.cmd_isolate_node.restype = ctypes.c_int
            lib.cmd_nmap.restype = ctypes.c_int
            return lib

    print("[CRITICAL] C++ Engine binary not found. Run .\\build.bat first.")
    sys.exit(1)

class Isometric3DSecOpsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CYBERNET 3D // ISOMETRIC DATACENTER & NETRUNNER DECK v6.0")
        self.root.configure(bg="#06080f")
        self.root.resizable(False, False)

        self.engine = load_cpp_engine()
        self.synth = RetroSynth()
        self.state = RenderState()
        self.keys_down = set()
        self.prev_encrypted = [0] * MAX_SERVERS
        self.cam_rot = 0  # 0, 1, 2, 3 (90-degree isometric camera orbit angles)
        self.frame_tick = 0

        self.canvas_w = 740
        self.canvas_h = 540
        self.origin_x = self.canvas_w // 2
        self.origin_y = 105

        self._build_ui()
        self.engine.init_game()
        self._log("[3D-ENGINE] Initialized Isometric Datacenter Renderer (60° Tilt).", "#00f5d4")
        self._log("[CAMERA] Press [Z] / [X] or type 'rotate' to orbit 3D datacenter!", "#fee440")
        self._log("[SECOPS] Type 'help' in shell for real incident response commands.", "#a9b7c6")
        self._game_loop()

    def _build_ui(self):
        top_bar = tk.Frame(self.root, bg="#0d111a", height=44, highlightbackground="#00f5d4", highlightthickness=1)
        top_bar.pack(fill=tk.X, padx=8, pady=(8, 4))

        self.lbl_title = tk.Label(top_bar, text="◈ CYBERNET 3D // ISOMETRIC DC-1", font=("Consolas", 13, "bold"), fg="#00f5d4", bg="#0d111a")
        self.lbl_title.pack(side=tk.LEFT, padx=12, pady=6)

        self.lbl_stats = tk.Label(top_bar, text="SLA: 99.99% | OPS-CPU: 100% | SEV-1 | PTS: 0", font=("Consolas", 10, "bold"), fg="#f8f9fa", bg="#0d111a")
        self.lbl_stats.pack(side=tk.RIGHT, padx=12, pady=6)

        main_frame = tk.Frame(self.root, bg="#06080f")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

        # LEFT PANE: 3D Isometric Datacenter Viewport
        left_frame = tk.Frame(main_frame, bg="#0b0e17", highlightbackground="#00bbf9", highlightthickness=2)
        left_frame.pack(side=tk.LEFT, padx=(0, 6))

        self.canvas = tk.Canvas(left_frame, width=self.canvas_w, height=self.canvas_h, bg="#070a12", highlightthickness=0, cursor="crosshair")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self._on_canvas_click)

        hotbar = tk.Frame(left_frame, bg="#0d111a", height=36)
        hotbar.pack(fill=tk.X)
        buttons = [
            ("[1] kill -9 (35E)", self.run_kill_subnet, "#ff0055"),
            ("[2] iptables (25E)", self.run_iptables, "#00bbf9"),
            ("[3] zfs rollback (35E)", lambda: self.run_zfs(-1), "#f15bb5"),
            ("[4] nmap -sV (15E)", self.run_nmap, "#00f5d4"),
            ("[Z/X] Orbit 3D Cam", self.rotate_camera, "#fee440"),
        ]
        for label, cmd, color in buttons:
            btn = tk.Button(
                hotbar, text=label, command=cmd, font=("Consolas", 8, "bold"),
                fg="#07090f", bg=color, activebackground="#ffffff", relief=tk.FLAT, padx=6, pady=3
            )
            btn.pack(side=tk.LEFT, padx=4, pady=4)

        # RIGHT PANE: Interactive Root Shell & Node Telemetry
        right_frame = tk.Frame(main_frame, bg="#0b0e17", width=390, highlightbackground="#f15bb5", highlightthickness=2)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        right_frame.pack_propagate(False)

        shell_hdr = tk.Label(right_frame, text="root@prod-dc1:~# 3D TELEMETRY & SHELL", font=("Consolas", 10, "bold"), fg="#f15bb5", bg="#131726", anchor="w", padx=8, pady=5)
        shell_hdr.pack(fill=tk.X)

        self.telemetry_canvas = tk.Canvas(right_frame, height=68, bg="#0a0d14", highlightthickness=0)
        self.telemetry_canvas.pack(fill=tk.X, padx=6, pady=4)

        self.term_output = tk.Text(
            right_frame, bg="#070a10", fg="#a9b7c6", font=("Consolas", 9),
            wrap=tk.WORD, state=tk.DISABLED, relief=tk.FLAT, padx=8, pady=6
        )
        self.term_output.pack(fill=tk.BOTH, expand=True, padx=6, pady=2)

        prompt_frame = tk.Frame(right_frame, bg="#131726")
        prompt_frame.pack(fill=tk.X, padx=6, pady=6)

        tk.Label(prompt_frame, text="root# ", font=("Consolas", 10, "bold"), fg="#00f5d4", bg="#131726").pack(side=tk.LEFT, padx=(6, 0))
        self.cmd_entry = tk.Entry(
            prompt_frame, bg="#131726", fg="#ffffff", insertbackground="#00f5d4",
            font=("Consolas", 10, "bold"), relief=tk.FLAT
        )
        self.cmd_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4, pady=6)
        self.cmd_entry.bind("<Return>", self._on_command_submit)

        self.root.bind("<KeyPress>", self._on_key_down)
        self.root.bind("<KeyRelease>", self._on_key_up)
        self.canvas.focus_set()

    # --- 3D Isometric Projection & Inverse Picking ---
    def _rotate_world(self, wx, wy):
        cx, cy = GRID_W / 2.0, GRID_H / 2.0
        rx, ry = wx - cx, wy - cy
        if self.cam_rot == 1:
            rx, ry = -ry, rx
        elif self.cam_rot == 2:
            rx, ry = -rx, -ry
        elif self.cam_rot == 3:
            rx, ry = ry, -rx
        return rx + cx, ry + cy

    def _inv_rotate_world(self, rx, ry):
        cx, cy = GRID_W / 2.0, GRID_H / 2.0
        dx, dy = rx - cx, ry - cy
        if self.cam_rot == 1:
            dx, dy = dy, -dx
        elif self.cam_rot == 2:
            dx, dy = -dx, -dy
        elif self.cam_rot == 3:
            dx, dy = -dy, dx
        return dx + cx, dy + cy

    def _iso_project(self, wx, wy, wz=0.0, ox=0, oy=0):
        rx, ry = self._rotate_world(wx, wy)
        sx = self.origin_x + (rx - ry) * ISO_W + ox
        sy = self.origin_y + (rx + ry) * ISO_H - (wz * Z_SCALE) + oy
        return sx, sy

    def _screen_to_world(self, sx, sy):
        dx = (sx - self.origin_x) / ISO_W
        dy = (sy - self.origin_y) / ISO_H
        rx = (dx + dy) * 0.5
        ry = (dy - dx) * 0.5
        return self._inv_rotate_world(rx, ry)

    def _depth_key(self, wx, wy):
        rx, ry = self._rotate_world(wx, wy)
        return rx + ry

    def rotate_camera(self, step=1):
        self.cam_rot = (self.cam_rot + step) % 4
        angles = ["0° (NE)", "90° (NW)", "180° (SW)", "270° (SE)"]
        self._log(f"[CAM-3D] Orbited datacenter viewport -> {angles[self.cam_rot]}", "#fee440")

    # --- 3D Primitive Builders ---
    def _draw_iso_prism(self, wx, wy, wz_base, w, d, h, top_col, left_col, right_col, outline_col="", ox=0, oy=0):
        hw, hd = w * 0.5, d * 0.5
        # Bottom 4 corners & Top 4 corners
        b_nw = self._iso_project(wx - hw, wy - hd, wz_base, ox, oy)
        b_ne = self._iso_project(wx + hw, wy - hd, wz_base, ox, oy)
        b_se = self._iso_project(wx + hw, wy + hd, wz_base, ox, oy)
        b_sw = self._iso_project(wx - hw, wy + hd, wz_base, ox, oy)

        t_nw = self._iso_project(wx - hw, wy - hd, wz_base + h, ox, oy)
        t_ne = self._iso_project(wx + hw, wy - hd, wz_base + h, ox, oy)
        t_se = self._iso_project(wx + hw, wy + hd, wz_base + h, ox, oy)
        t_sw = self._iso_project(wx - hw, wy + hd, wz_base + h, ox, oy)

        # Left-facing wall (SW -> SE)
        self.canvas.create_polygon(t_sw, t_se, b_se, b_sw, fill=left_col, outline=outline_col)
        # Right-facing wall (SE -> NE)
        self.canvas.create_polygon(t_se, t_ne, b_ne, b_se, fill=right_col, outline=outline_col)
        # Top roof face
        self.canvas.create_polygon(t_nw, t_ne, t_se, t_sw, fill=top_col, outline=outline_col)

    def _draw_iso_octahedron(self, wx, wy, wz, radius, height, top_col, bot_col, outline_col, ox=0, oy=0):
        top = self._iso_project(wx, wy, wz + height, ox, oy)
        bot = self._iso_project(wx, wy, wz - height, ox, oy)
        p1 = self._iso_project(wx - radius, wy, wz, ox, oy)
        p2 = self._iso_project(wx, wy + radius, wz, ox, oy)
        p3 = self._iso_project(wx + radius, wy, wz, ox, oy)
        self.canvas.create_polygon(p1, p2, bot, fill=bot_col, outline=outline_col)
        self.canvas.create_polygon(p2, p3, bot, fill=bot_col, outline=outline_col)
        self.canvas.create_polygon(p1, p2, top, fill=top_col, outline=outline_col)
        self.canvas.create_polygon(p2, p3, top, fill=top_col, outline=outline_col)

    def _log(self, msg, color="#a9b7c6"):
        self.term_output.configure(state=tk.NORMAL)
        tag = f"tag_{color}"
        self.term_output.tag_configure(tag, foreground=color)
        self.term_output.insert(tk.END, msg + "\n", tag)
        self.term_output.see(tk.END)
        self.term_output.configure(state=tk.DISABLED)

    def _resolve_node(self, token):
        token = token.lower().strip()
        for i, name in enumerate(NODE_NAMES):
            if token in (name, f"n{i}", str(i)):
                return i
        return -1

    def _on_canvas_click(self, event):
        self.canvas.focus_set()
        wx, wy = self._screen_to_world(event.x, event.y)
        self.engine.trace_and_block(wx, wy)

    def _on_key_down(self, event):
        if self.root.focus_get() == self.cmd_entry:
            if event.keysym == "Escape":
                self.canvas.focus_set()
            return
        k = event.keysym.lower()
        self.keys_down.add(k)
        if k in ("1", "space"):
            self.run_kill_subnet()
        elif k in ("2", "f"):
            self.run_iptables()
        elif k in ("3", "e"):
            self.run_zfs(-1)
        elif k in ("4", "q"):
            self.run_nmap()
        elif k == "z":
            self.rotate_camera(1)
        elif k == "x":
            self.rotate_camera(-1)
        elif k == "r" and self.state.gameOver:
            self.engine.init_game()
            self._log("[BOOT] prod-dc1 hard rebooted.", "#00f5d4")
        elif k in ("slash", "return"):
            self.cmd_entry.focus_set()

    def _on_key_up(self, event):
        self.keys_down.discard(event.keysym.lower())

    def _on_command_submit(self, event):
        raw = self.cmd_entry.get().strip()
        self.cmd_entry.delete(0, tk.END)
        self.canvas.focus_set()
        if not raw:
            return
        self._log(f"root# {raw}", "#ffffff")
        parts = raw.lower().split()
        cmd = parts[0]

        if cmd in ("help", "man", "?"):
            self._log("3D SECOPS INCIDENT RUNBOOK:", "#00f5d4")
            self._log("  ps / top                -> Inspect rogue PIDs & targets", "#00bbf9")
            self._log("  kill -9 <PID>           -> Terminate specific PID (15E)", "#ff0055")
            self._log("  kill -9                 -> Broadcast SIGKILL pulse (35E)", "#ff0055")
            self._log("  systemctl restart <node>-> Restart service e.g. api-01 (20E)", "#fee440")
            self._log("  zfs rollback [node]     -> Decrypt ransomware rack (35E)", "#f15bb5")
            self._log("  isolate <node>          -> Quarantine rack network (10E)", "#9b5de5")
            self._log("  iptables                -> Deploy 3D firewall barriers (25E)", "#00bbf9")
            self._log("  nmap                    -> Reveal stealth rootkits (15E)", "#00f5d4")
            self._log("  rotate                  -> Orbit 3D datacenter camera", "#fee440")
            self._log("  nodes                   -> Show 8 rack statuses", "#a9b7c6")
        elif cmd in ("rotate", "cam", "orbit"):
            self.rotate_camera(1)
        elif cmd in ("ps", "top"):
            names = ["kworker_leak", "cryptolocker", "syn_flooder", "sshd_rootkit", "apt_c2_daemon"]
            self._log("PID    PROCESS         TARGET      HP", "#00f5d4")
            for idx in range(self.state.enemyCount):
                en = self.state.enemies[idx]
                if en.active:
                    pname = names[en.type % 5]
                    tgt = NODE_NAMES[en.targetNode % 8] if en.revealed else "HIDDEN"
                    self._log(f"{en.pid:<6} {pname:<15} {tgt:<11} {en.hp}", "#fee440" if en.type == 4 else "#a9b7c6")
        elif cmd == "nodes":
            for i in range(self.state.serverCount):
                srv = self.state.servers[i]
                st = "ENCRYPTED($)" if srv.encrypted else ("ISOLATED" if srv.isolated else f"HP:{srv.health}%")
                self._log(f"  [{i}] {NODE_NAMES[i]:<10} CPU:{srv.cpuLoad:>2}%  STATE:{st}", "#ff0055" if srv.encrypted else "#00f5d4")
        elif cmd == "clear":
            self.term_output.configure(state=tk.NORMAL)
            self.term_output.delete("1.0", tk.END)
            self.term_output.configure(state=tk.DISABLED)
        elif cmd == "kill":
            pid = -1
            for p in parts[1:]:
                if p.isdigit():
                    pid = int(p)
            if pid > 0:
                if self.engine.cmd_kill_pid(pid):
                    self._log(f"[SIGKILL] Terminated rogue process PID {pid}.", "#00f5d4")
                else:
                    self._log(f"[ERR] PID {pid} not found or need 15E.", "#ff595e")
            else:
                self.run_kill_subnet()
        elif cmd == "systemctl":
            if len(parts) >= 3 and parts[1] == "restart":
                nidx = self._resolve_node(parts[2])
                if nidx == -1:
                    self._log(f"[ERR] Unknown unit '{parts[2]}'. Try 'nodes'.", "#ff595e")
                else:
                    res = self.engine.cmd_systemctl_restart(nidx)
                    if res == 1:
                        self._log(f"[OK] Restarted {NODE_NAMES[nidx]}.service cleanly.", "#00f5d4")
                    elif res == -1:
                        self._log(f"[FAIL] {NODE_NAMES[nidx]} ENCRYPTED! Use 'zfs rollback {NODE_NAMES[nidx]}'.", "#ff0055")
                    else:
                        self._log("[ERR] Insufficient Ops-CPU (Need 20E).", "#ff595e")
            else:
                self._log("Usage: systemctl restart <node-name>", "#fee440")
        elif cmd == "zfs":
            nidx = self._resolve_node(parts[2]) if len(parts) >= 3 else -1
            self.run_zfs(nidx)
        elif cmd == "isolate":
            if len(parts) >= 2:
                nidx = self._resolve_node(parts[1])
                if nidx != -1 and self.engine.cmd_isolate_node(nidx):
                    state_str = "QUARANTINED" if not self.state.servers[nidx].isolated else "ONLINE"
                    self._log(f"[NET] Interface eth0 on {NODE_NAMES[nidx]} -> {state_str}.", "#9b5de5")
                else:
                    self._log("[ERR] Invalid node or need 10E.", "#ff595e")
            else:
                self._log("Usage: isolate <node-name>", "#fee440")
        elif "iptables" in cmd:
            self.run_iptables()
        elif "nmap" in cmd:
            self.run_nmap()
        elif cmd in ("reboot", "restart"):
            self.engine.init_game()
            self._log("[OK] prod-dc1 cluster rebooted.", "#00f5d4")
        else:
            self._log(f"bash: {raw}: command not found (type 'help')", "#ff595e")

    def run_kill_subnet(self):
        if self.engine.cmd_kill9_subnet():
            self._log("[EXEC] kill -9 -1 -> 3D EMP subnet purge!", "#ff0055")
        else:
            self._log("[DENIED] Need 35E Ops-CPU.", "#ff595e")

    def run_iptables(self):
        if self.engine.cmd_iptables():
            self._log("[EXEC] iptables -A INPUT -p tcp --syn -j DROP", "#00bbf9")
        else:
            self._log("[DENIED] Need 25E Ops-CPU.", "#ff595e")

    def run_zfs(self, node_idx):
        if self.engine.cmd_zfs_rollback(node_idx):
            target = NODE_NAMES[node_idx] if node_idx >= 0 else "cluster@snap-clean"
            self._log(f"[EXEC] zfs rollback {target} -> Clean snapshot restored!", "#f15bb5")
        else:
            self._log("[DENIED] Need 35E Ops-CPU.", "#ff595e")

    def run_nmap(self):
        if self.engine.cmd_nmap():
            self._log("[EXEC] nmap -sV -p- -> Stealth rootkits exposed!", "#00f5d4")
        else:
            self._log("[DENIED] Need 15E Ops-CPU.", "#ff595e")

    # --- 3D Entity Renderers ---
    def _render_3d_server(self, idx, srv, ox, oy):
        wx, wy = float(srv.x), float(srv.y)
        h = srv.height

        if srv.encrypted:
            top_c, left_c, right_c, out_c, led_c = "#800f2f", "#590d22", "#3b0918", "#ff0055", "#ff0055"
        elif srv.isolated:
            top_c, left_c, right_c, out_c, led_c = "#5a189a", "#3c096c", "#240046", "#9b5de5", "#c77dff"
        elif srv.health < 50:
            top_c, left_c, right_c, out_c, led_c = "#9e7b00", "#664d00", "#3d2e00", "#fee440", "#fee440"
        else:
            top_c, left_c, right_c, out_c, led_c = "#1d3557", "#14243b", "#0d1829", "#00f5d4", "#00f5d4"

        # 3D Server Cabinet Prism
        self._draw_iso_prism(wx, wy, 0.0, 0.85, 0.85, h, top_c, left_c, right_c, out_c, ox, oy)

        # Animated 3D Server Blade LEDs on Front-Left Face
        for b in range(3):
            bz = 0.25 + b * 0.35
            if bz < h - 0.15:
                p1 = self._iso_project(wx - 0.28, wy + 0.43, bz, ox, oy)
                p2 = self._iso_project(wx + 0.28, wy + 0.43, bz, ox, oy)
                blink = led_c if ((self.frame_tick + idx + b) % 6 != 0) else "#070a12"
                self.canvas.create_line(p1, p2, fill=blink, width=2)

        # Floating 3D Roof Label & Status
        tx, ty = self._iso_project(wx, wy, h + 0.35, ox, oy)
        self.canvas.create_text(tx, ty, text=NODE_NAMES[idx].upper(), fill=out_c, font=("Consolas", 8, "bold"))
        if srv.encrypted:
            cx, cy = self._iso_project(wx, wy, h + 0.8, ox, oy)
            self.canvas.create_text(cx, cy, text="[LOCKED $]", fill="#ff0055", font=("Consolas", 8, "bold"))

    def _render_3d_firewall(self, fw, ox, oy):
        wx, wy = float(fw.x), float(fw.y)
        self._draw_iso_prism(wx, wy, 0.0, 0.75, 0.75, 0.42, "#0077b6", "#023e8a", "#03045e", "#00bbf9", ox, oy)

    def _render_3d_enemy(self, en, ox, oy):
        wx, wy, wz = en.x, en.y, en.z
        # Ground Drop-Shadow on Floor Plane (z=0)
        sh_x, sh_y = self._iso_project(wx, wy, 0.01, ox, oy)
        self.canvas.create_oval(sh_x - 8, sh_y - 4, sh_x + 8, sh_y + 4, fill="#030508", outline="")

        if en.type == 3 and not en.revealed:
            self.canvas.create_oval(sh_x - 5, sh_y - 3, sh_x + 5, sh_y + 3, outline="#5a189a")
            return

        if en.type == 0:    # MEM_LEAK: Purple 3D Octahedron
            self._draw_iso_octahedron(wx, wy, wz, 0.38, 0.36, "#c77dff", "#7b2cbf", "#ffffff", ox, oy)
        elif en.type == 1:  # RANSOMWARE: Crimson 3D Cube
            self._draw_iso_prism(wx, wy, wz - 0.2, 0.55, 0.55, 0.45, "#ff4d6d", "#c9184a", "#800f2f", "#fee440", ox, oy)
        elif en.type == 2:  # SYN_FLOOD: Amber 3D Pyramid/Diamond
            self._draw_iso_octahedron(wx, wy, wz, 0.30, 0.28, "#ffbe0b", "#fb5607", "#ffffff", ox, oy)
        elif en.type == 3:  # ROOTKIT: Neon Magenta Stealth Prism
            self._draw_iso_prism(wx, wy, wz - 0.2, 0.58, 0.58, 0.50, "#f15bb5", "#9b5de5", "#3c096c", "#ffffff", ox, oy)
        else:               # APT_BOSS: Towering 3D Monolith
            self._draw_iso_prism(wx, wy, 0.15, 0.95, 0.95, 1.45, "#ff0055", "#a4133c", "#590d22", "#fee440", ox, oy)

        lx, ly = self._iso_project(wx, wy, wz + (1.4 if en.type == 4 else 0.55), ox, oy)
        self.canvas.create_text(lx, ly, text=f"PID:{en.pid}", fill="#e0fbfc", font=("Consolas", 7, "bold"))

    def _render_3d_player(self, ox, oy):
        wx, wy, wz = self.state.playerX, self.state.playerY, self.state.playerZ
        # Ground Shadow
        sh_x, sh_y = self._iso_project(wx, wy, 0.01, ox, oy)
        self.canvas.create_oval(sh_x - 10, sh_y - 5, sh_x + 10, sh_y + 5, fill="#020306", outline="#00f5d4")

        # 3D Hovering Cyber-Netrunner Core + Visor Ring
        self._draw_iso_prism(wx, wy, wz - 0.15, 0.62, 0.62, 0.42, "#00f5d4", "#00bbf9", "#0077b6", "#ffffff", ox, oy)
        vx, vy = self._iso_project(wx, wy, wz + 0.15, ox, oy)
        self.canvas.create_line(vx - 7, vy, vx + 7, vy, fill="#ff0055", width=3)

    def _render(self):
        self.frame_tick += 1
        self.canvas.delete("all")
        ox = random.randint(-3, 3) if self.state.screenShake > 0 else 0
        oy = random.randint(-3, 3) if self.state.screenShake > 0 else 0

        # 1. 3D Isometric Datacenter Floor Slab & Grid Lines
        c0 = self._iso_project(0, 0, 0, ox, oy)
        c1 = self._iso_project(GRID_W - 1, 0, 0, ox, oy)
        c2 = self._iso_project(GRID_W - 1, GRID_H - 1, 0, ox, oy)
        c3 = self._iso_project(0, GRID_H - 1, 0, ox, oy)
        self.canvas.create_polygon(c0, c1, c2, c3, fill="#0b101b", outline="#00bbf9", width=2)

        for x in range(0, GRID_W, 2):
            p_start = self._iso_project(x, 0, 0, ox, oy)
            p_end = self._iso_project(x, GRID_H - 1, 0, ox, oy)
            self.canvas.create_line(p_start, p_end, fill="#131c2e")
        for y in range(0, GRID_H, 2):
            p_start = self._iso_project(0, y, 0, ox, oy)
            p_end = self._iso_project(GRID_W - 1, y, 0, ox, oy)
            self.canvas.create_line(p_start, p_end, fill="#131c2e")

        # 2. Suspended 3D Fiber Optic Dependency Cables (DB-MASTER <-> API/AUTH)
        if self.state.serverCount >= 8:
            db = self.state.servers[6]
            p_db = self._iso_project(db.x, db.y, db.height * 0.85, ox, oy)
            for dep_idx in (2, 3, 4):
                dep = self.state.servers[dep_idx]
                p_dep = self._iso_project(dep.x, dep.y, dep.height * 0.85, ox, oy)
                cable_col = "#ff0055" if (db.encrypted or db.isolated) else "#1d3557"
                self.canvas.create_line(p_db, p_dep, fill=cable_col, width=2, dash=(4, 3))

        # 3. Floor-Plane 3D EMP Shockwave Ring
        if self.state.empRadius > 0.0:
            pts = []
            for deg in range(0, 360, 15):
                rad = math.radians(deg)
                px = self.state.empX + math.cos(rad) * self.state.empRadius
                py = self.state.empY + math.sin(rad) * self.state.empRadius
                pts.extend(self._iso_project(px, py, 0.08, ox, oy))
            self.canvas.create_polygon(pts, fill="", outline="#00f5d4", width=3)

        # 4. Painter's Algorithm Depth-Sort for All 3D Objects (Back-to-Front)
        render_queue = []
        for i in range(self.state.serverCount):
            srv = self.state.servers[i]
            render_queue.append((self._depth_key(srv.x, srv.y), "server", i, srv))

        for i in range(self.state.firewallCount):
            fw = self.state.firewalls[i]
            render_queue.append((self._depth_key(fw.x, fw.y), "firewall", i, fw))

        for i in range(self.state.enemyCount):
            en = self.state.enemies[i]
            if en.active:
                render_queue.append((self._depth_key(en.x, en.y), "enemy", i, en))

        render_queue.append((self._depth_key(self.state.playerX, self.state.playerY), "player", 0, None))
        render_queue.sort(key=lambda item: item[0])

        for _, kind, idx, obj in render_queue:
            if kind == "server":
                self._render_3d_server(idx, obj, ox, oy)
            elif kind == "firewall":
                self._render_3d_firewall(obj, ox, oy)
            elif kind == "enemy":
                self._render_3d_enemy(obj, ox, oy)
            elif kind == "player":
                self._render_3d_player(ox, oy)

        # 5. 3D Elevated Packet Trace Laser Beam
        if self.state.traceActive:
            p1 = self._iso_project(self.state.traceX1, self.state.traceY1, self.state.playerZ + 0.15, ox, oy)
            p2 = self._iso_project(self.state.traceX2, self.state.traceY2, 0.45, ox, oy)
            self.canvas.create_line(p1, p2, fill="#00f5d4", width=4)
            self.canvas.create_line(p1, p2, fill="#ffffff", width=1)

        # 6. HUD Overlay & Game Over Modal
        angles = ["0° NE", "90° NW", "180° SW", "270° SE"]
        self.canvas.create_text(14, 16, text=f"3D VIEWPORT: {angles[self.cam_rot]}  |  WASD: Move  |  Click: Packet Trace", fill="#00bbf9", font=("Consolas", 8, "bold"), anchor="w")

        if self.state.gameOver:
            self.canvas.create_rectangle(140, 185, self.canvas_w - 140, 345, fill="#0d111a", outline="#ff0055", width=3)
            self.canvas.create_text(self.canvas_w // 2, 230, text="503 PRODUCTION OUTAGE", fill="#ff0055", font=("Consolas", 20, "bold"))
            self.canvas.create_text(self.canvas_w // 2, 270, text=f"INCIDENT SCORE: {self.state.score}  |  BEST: {self.state.highScore}", fill="#ffffff", font=("Consolas", 11, "bold"))
            self.canvas.create_text(self.canvas_w // 2, 305, text="Press [R] or type 'reboot' to restore cluster", fill="#00f5d4", font=("Consolas", 10))

        sla_pct = f"{self.state.slaNines / 100.0:.2f}%"
        self.lbl_stats.config(
            text=f"SLA:{sla_pct} | OPS-CPU:{self.state.energy}% | SEV-{self.state.wave} | PTS:{self.state.score} (HI:{self.state.highScore})"
        )

        self.telemetry_canvas.delete("all")
        self.telemetry_canvas.create_text(8, 10, text="3D CLUSTER CPU TELEMETRY:", fill="#00bbf9", font=("Consolas", 8, "bold"), anchor="w")
        for i in range(self.state.serverCount):
            load = self.state.servers[i].cpuLoad
            bx = 8 + i * 46
            bar_h = int(32 * (load / 100.0))
            col = "#ff0055" if load > 80 else ("#fee440" if load > 50 else "#00f5d4")
            self.telemetry_canvas.create_rectangle(bx, 56 - bar_h, bx + 36, 56, fill=col, outline="")
            short_name = NODE_NAMES[i][:5].upper()
            self.telemetry_canvas.create_text(bx + 18, 48, text=short_name, fill="#ffffff", font=("Consolas", 6, "bold"))

    def _game_loop(self):
        dt = 0.033
        # Screen-aligned WASD movement mapped cleanly to rotated 3D isometric axes
        sx, sy = 0.0, 0.0
        spd = 0.24
        if "w" in self.keys_down or "up" in self.keys_down:
            sx -= spd
            sy -= spd
        if "s" in self.keys_down or "down" in self.keys_down:
            sx += spd
            sy += spd
        if "a" in self.keys_down or "left" in self.keys_down:
            sx -= spd
            sy += spd
        if "d" in self.keys_down or "right" in self.keys_down:
            sx += spd
            sy -= spd

        if sx != 0.0 or sy != 0.0:
            # Rotate movement vector to match current camera orbit
            if self.cam_rot == 1:
                dx, dy = sy, -sx
            elif self.cam_rot == 2:
                dx, dy = -sx, -sy
            elif self.cam_rot == 3:
                dx, dy = -sy, sx
            else:
                dx, dy = sx, sy
            self.engine.move_player(dx, dy)

        self.engine.update_tick(dt)
        self.engine.get_render_state(ctypes.byref(self.state))

        for i in range(self.state.serverCount):
            enc = self.state.servers[i].encrypted
            if enc and not self.prev_encrypted[i]:
                self._log(f"[CRITICAL] Ransomware encrypted {NODE_NAMES[i]}! Run: zfs rollback {NODE_NAMES[i]}", "#ff0055")
            self.prev_encrypted[i] = enc

        aud = self.engine.pop_audio_events()
        if aud & AUD_PATCH:
            self.synth.play("patch")
        if aud & AUD_SQUASH:
            self.synth.play("squash")
        if aud & AUD_ALARM:
            self.synth.play("alarm")
        if aud & AUD_EMP:
            self.synth.play("emp")
        if aud & AUD_REWIND:
            self.synth.play("rewind")
        if aud & AUD_SCAN:
            self.synth.play("scan")
        if aud & AUD_TRACE:
            self.synth.play("laser")
        if aud & AUD_BOSS:
            self.synth.play("boss")
            self._log("[SEV-0] 3D APT Monolith spawned on datacenter floor!", "#ff0055")
        if aud & AUD_GAMEOVER:
            self.synth.play("gameover")

        self._render()
        self.root.after(33, self._game_loop)

if __name__ == "__main__":
    root = tk.Tk()
    app = Isometric3DSecOpsApp(root)
    root.mainloop()