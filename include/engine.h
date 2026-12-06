#ifndef ENGINE_H
#define ENGINE_H

#include <cstdint>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

const int GRID_W = 24;
const int GRID_H = 18;
const int MAX_ENEMIES = 32;
const int MAX_SERVERS = 8;
const int MAX_FIREWALLS = 48;

#pragma pack(push, 1)
struct CEnemy {
    int pid;        // Linux PID (e.g., 1337, 4092)
    float x, y, z;  // 3D World Coordinates (z = hover height)
    float vx, vy;
    int type;       // 0 = MEM_LEAK, 1 = RANSOMWARE, 2 = SYN_FLOOD, 3 = ROOTKIT, 4 = APT_BOSS
    int hp;
    int maxHp;
    int active;
    int revealed;   // 0 if stealth rootkit until 'nmap' or 'ps'
    int targetNode; // Target server rack (0-7)
};

struct CServer {
    int x, y;
    float height;   // 3D Rack extrusion height
    int health;     // 0 - 100
    int encrypted;  // 0 = clean, 1 = ransomware locked (requires zfs rollback)
    int isolated;   // 1 = network quarantined
    int cpuLoad;    // 0 - 100
    int memLoad;    // 0 - 100
};

struct CFirewall {
    int x, y;
    int ttl;
};

struct RenderState {
    float playerX, playerY, playerZ;
    int score;
    int highScore;
    int slaNines;       // e.g., 9999 = 99.99%
    int uptime;         // 0 - 100
    int energy;         // Ops-CPU budget (0 - 100)
    int wave;           // Severity level (SEV-1, SEV-2...)
    int gameOver;
    float empRadius;
    float empX, empY;
    int screenShake;
    int scanTimer;
    int traceActive;
    float traceX1, traceY1, traceX2, traceY2;
    int traceTimer;
    int serverCount;
    CServer servers[MAX_SERVERS];
    int enemyCount;
    CEnemy enemies[MAX_ENEMIES];
    int firewallCount;
    CFirewall firewalls[MAX_FIREWALLS];
};
#pragma pack(pop)

extern "C" {
    EXPORT void init_game();
    EXPORT void move_player(float dx, float dy);
    EXPORT int trace_and_block(float targetX, float targetY);
    EXPORT void update_tick(float dt);
    EXPORT void get_render_state(RenderState* outState);
    EXPORT int pop_audio_events();

    // SecOps CLI Commands
    EXPORT int cmd_kill_pid(int pid);
    EXPORT int cmd_kill9_subnet();
    EXPORT int cmd_iptables();
    EXPORT int cmd_zfs_rollback(int nodeIdx);
    EXPORT int cmd_systemctl_restart(int nodeIdx);
    EXPORT int cmd_nmap();
    EXPORT int cmd_isolate_node(int nodeIdx);
}

#endif