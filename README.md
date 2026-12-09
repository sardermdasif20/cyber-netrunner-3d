# ◈ CYBERNET 3D // Isometric Datacenter & Netrunner Deck (v6.0)

[![C++17](https://img.shields.io/badge/Engine-C%2B%2B17-00599C?style=flat-square&logo=c%2B%2B)](https://isocpp.org/)
[![Python 3](https://img.shields.io/badge/Frontend-Python%203%20Tkinter-3776AB?style=flat-square&logo=python)](https://www.python.org/)
[![Architecture](https://img.shields.io/badge/FFI-ctypes%20Packed%20Structs-00f5d4?style=flat-square)]()
[![Dependencies](https://img.shields.io/badge/External%20Deps-Zero-f15bb5?style=flat-square)]()

**CYBERNET 3D** is a dual-pane **3D Isometric Datacenter & Cybersecurity Incident Response Simulation** built on a hybrid **C++17 + Python 3 architecture**. Defend an 8-node production cluster (`dns-01`, `lb-nginx`, `api-01`, `api-02`, `auth-sso`, `redis-01`, `db-master`, `backup-s3`) against cascading outages, stealth rootkits, SYN floods, and ransomware attacks using real Linux SysAdmin & SecOps commands.

---

## ✨ Key Features

- **True 3D Isometric Viewport (Zero External Graphics Libraries):**
  - Custom 3D isometric projection (`X, Y, Z`) with **Painter's Algorithm depth-sorting**, extruded server cabinets, animated LED blade telemetry, suspended fiber-optic dependency cables, and **4-angle camera orbit rotation (`[Z]` / `[X]`)**.
- **High-Speed C++17 Simulation Core (`src/engine.cpp`):**
  - Exposes a zero-overhead `extern "C"` ABI using `#pragma pack(push, 1)` structs bridged directly to Python via `ctypes` at 30 FPS.
  - **Circular Ring-Buffer State Rewind (`std::deque`):** Stores continuous cluster snapshots to power `zfs rollback` disaster recovery.
  - **Cascading Infrastructure Dependencies:** Outages or ransomware encryption on `dns-01` or `db-master` trigger realistic upstream latency spikes across dependent API and Auth nodes.
- **Interactive Linux Incident Response Shell (`root@prod-dc1:~#`):**
  - Execute real troubleshooting commands alongside live node CPU bar graphs:
    - `ps` / `top` — Inspect active rogue processes, Linux PIDs, and target nodes.
    - `kill -9 <PID>` — Terminate a specific malicious PID (or run `kill -9` for a subnet EMP purge).
    - `systemctl restart <node>` — Clear memory leaks and restore degraded services (e.g., `systemctl restart api-01`).
    - `zfs rollback <node>` — Restore ransomware-encrypted nodes from immutable snapshots.
    - `isolate <node>` — Quarantine a compromised node's network interface (`eth0`).
    - `iptables` — Deploy 3D perimeter firewall barriers around your current subnet.
    - `nmap` — Run a deep scan to reveal cloaked stealth rootkits.
- **Procedural 8-Bit Chiptune Synthesizer (`src/audio_synth.py`):**
  - Generates retro square-wave, sawtooth, and sine `.wav` sound effects in memory/temp on startup using Python's standard `wave`, `struct`, and `math` libraries.

---

## 🎮 Controls

| Input | Action |
| :--- | :--- |
| **`W A S D` / Arrow Keys** | Pilot Cyber-Netrunner drone across the 3D datacenter floor (auto-patches adjacent degraded nodes) |
| **`Left-Click` (on 3D Grid)** | Fire elevated packet-trace & block beam toward cursor coordinates |
| **`Z` / `X`** | Orbit 3D isometric camera (`0°`, `90°`, `180°`, `270°`) |
| **`1` – `4` Hotkeys** | Quick-trigger `kill -9`, `iptables`, `zfs rollback`, and `nmap -sV` |
| **`/` or `Enter`** | Focus the right-hand `root#` interactive terminal (`Esc` returns focus to grid) |
| **`R`** | Hard reboot cluster after a `503 Production Outage` |

---

## 🚀 Quick Start (Windows / Linux / macOS)

### Windows (VS Code + MSYS2 / MinGW `g++`)
Run the one-click build and launch script:
```powershell
.\build.bat
```

### Build the engine with CMake

From the repository root, run `cmake -S . -B build` followed by `cmake --build build`. With a single-configuration generator, the shared library is written beside `main.py`. Launch the interface with `python main.py` using a Python installation with Tk support.
