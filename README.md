# ◈ CYBERNET // 8-Bit Netrunner Deck v3.0

A dual-pane **Cyberpunk Netrunner GUI & 8-Bit Arcade Simulation** powered by a **C++17 continuous-physics & state-rewind engine** bridged to a **Python 3 Tkinter CRT Canvas & Interactive Root Shell** via `ctypes` packed C-structs.

## ✨ Features
- **Zero-Dependency 8-Bit Graphical CRT Window:** Smooth 30 FPS pixel-art arena with CRT scanlines, screen shake, particle bursts, and glowing server health bars.
- **Dual-Pane Netrunner Interface:**
  - **Left Pane (Live 8-Bit Datacenter Grid):** Move your Cyber-Netrunner (`WASD` / Arrow keys) to patch servers and squash malware on contact, or trigger abilities via hotkeys (`1`–`5`).
  - **Right Pane (Interactive Linux Root Shell & CPU Telemetry):** Type real CLI commands (`kill -9`, `iptables`, `git revert`, `nmap`, `fsck`, `overclock`, `reboot`) directly into the simulated root terminal while watching live CPU load bars (`N0`–`N7`).
- **Cloaked Rootkit Bosses (`R`):** Invisible until revealed by running `nmap` in the terminal.
- **`git revert` Time-Rewind Engine:** C++ circular ring-buffer rewinds the entire datacenter state backward by ~3 seconds.

## 🚀 Quick Start on Windows (VS Code)
Run the included one-click build & launch script:
```powershell
.\build.bat
```
Or compile manually with your 64-bit MSYS2 compiler:
```powershell
& "C:\msys64\ucrt64\bin\g++.exe" -O3 -std=c++17 -shared -static src/engine.cpp -o engine.dll
python main.py
```
