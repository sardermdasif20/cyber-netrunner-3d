#include "../include/engine.h"
#include <vector>
#include <deque>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <cstring>
#include <algorithm>
#include <fstream>

const int AUD_NONE     = 0;
const int AUD_PATCH    = 1 << 0;
const int AUD_SQUASH   = 1 << 1;
const int AUD_ALARM    = 1 << 2;
const int AUD_EMP      = 1 << 3;
const int AUD_REWIND   = 1 << 4;
const int AUD_SCAN     = 1 << 5;
const int AUD_TRACE    = 1 << 6;
const int AUD_BOSS     = 1 << 7;
const int AUD_GAMEOVER = 1 << 8;

struct Snapshot {
    float playerX, playerY;
    int uptime, wave;
    std::vector<CServer> servers;
    std::vector<CEnemy> enemies;
    std::vector<CFirewall> firewalls;
};

static float playerX = 12.0f;
static float playerY = 9.0f;
static float playerZ = 0.45f;
static int score = 0;
static int highScore = 0;
static int uptime = 100;
static int energy = 100;
static int wave = 1;
static int gameOver = 0;
static int nextPid = 1024;

static float empRadius = 0.0f;
static float empX = 0.0f, empY = 0.0f;
static int screenShake = 0;
static int scanTimer = 0;
static float tickAccum = 0.0f;
static float simTime = 0.0f;
static int stepCounter = 0;
static int audioMask = 0;

static float traceX1 = 0.0f, traceY1 = 0.0f, traceX2 = 0.0f, traceY2 = 0.0f;
static int traceTimer = 0;

static std::vector<CServer> servers;
static std::vector<CEnemy> enemies;
static std::vector<CFirewall> firewalls;
static std::deque<Snapshot> history;
const size_t MAX_HISTORY = 90;

static void load_highscore() {
    std::ifstream in("netrunner_hi.bin", std::ios::binary);
    if (in.is_open()) {
        in.read(reinterpret_cast<char*>(&highScore), sizeof(highScore));
        in.close();
    }
}

static void save_highscore() {
    if (score > highScore) {
        highScore = score;
        std::ofstream out("netrunner_hi.bin", std::ios::binary);
        if (out.is_open()) {
            out.write(reinterpret_cast<const char*>(&highScore), sizeof(highScore));
            out.close();
        }
    }
}

static void record_snapshot() {
    Snapshot s;
    s.playerX = playerX;
    s.playerY = playerY;
    s.uptime = uptime;
    s.wave = wave;
    s.servers = servers;
    s.enemies = enemies;
    s.firewalls = firewalls;
    history.push_back(s);
    if (history.size() > MAX_HISTORY) history.pop_front();
}

static void spawn_enemy(int type) {
    if ((int)enemies.size() >= MAX_ENEMIES) return;
    float ex = (std::rand() % 2 == 0) ? 1.5f : (GRID_W - 2.5f);
    float ey = (float)((std::rand() % (GRID_H - 4)) + 2);
    float ez = (type == 4) ? 0.9f : 0.45f;

    int target = std::rand() % MAX_SERVERS;
    if (type == 1 || type == 4) {
        target = (std::rand() % 100 < 65) ? (6 + (std::rand() % 2)) : (std::rand() % MAX_SERVERS);
    }

    float speed = (type == 2) ? 4.4f : ((type == 1) ? 2.1f : ((type == 4) ? 1.3f : 2.6f));
    float angle = ((std::rand() % 360) * 3.14159f) / 180.0f;
    int hp = (type == 4) ? (10 + wave * 2) : ((type == 3) ? 2 : 1);
    int revealed = (type == 3) ? 0 : 1;

    nextPid += (std::rand() % 17) + 3;
    enemies.push_back({nextPid, ex, ey, ez, std::cos(angle) * speed, std::sin(angle) * speed, type, hp, hp, 1, revealed, target});
    if (type == 4) {
        audioMask |= AUD_BOSS;
        screenShake = 8;
    }
}

static float point_to_segment_dist(float px, float py, float x1, float y1, float x2, float y2) {
    float dx = x2 - x1;
    float dy = y2 - y1;
    float lenSq = dx * dx + dy * dy;
    if (lenSq == 0.0f) return std::hypot(px - x1, py - y1);
    float t = ((px - x1) * dx + (py - y1) * dy) / lenSq;
    t = std::max(0.0f, std::min(1.0f, t));
    return std::hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

extern "C" {

EXPORT void init_game() {
    std::srand((unsigned int)std::time(nullptr));
    load_highscore();

    playerX = GRID_W / 2.0f;
    playerY = GRID_H / 2.0f;
    playerZ = 0.45f;
    score = 0;
    uptime = 100;
    energy = 100;
    wave = 1;
    gameOver = 0;
    nextPid = 1024;
    empRadius = 0.0f;
    screenShake = 0;
    scanTimer = 0;
    tickAccum = 0.0f;
    simTime = 0.0f;
    stepCounter = 0;
    audioMask = 0;
    traceTimer = 0;

    servers.clear();
    enemies.clear();
    firewalls.clear();
    history.clear();

    int coords[8][2] = {
        {4, 3}, {4, 7}, {4, 11}, {4, 15},
        {19, 3}, {19, 7}, {19, 11}, {19, 15}
    };
    float heights[8] = {1.55f, 1.35f, 1.45f, 1.45f, 1.50f, 1.30f, 1.85f, 1.65f};
    for (int i = 0; i < 8; ++i) {
        servers.push_back({coords[i][0], coords[i][1], heights[i], 100, 0, 0, 14, 22});
    }

    spawn_enemy(0);
    spawn_enemy(2);
    spawn_enemy(1);
}

EXPORT void move_player(float dx, float dy) {
    if (gameOver) return;
    float nx = playerX + dx;
    float ny = playerY + dy;

    if (nx >= 1.0f && nx <= GRID_W - 2.0f) playerX = nx;
    if (ny >= 1.0f && ny <= GRID_H - 2.0f) playerY = ny;

    for (auto& srv : servers) {
        if (std::hypot(playerX - srv.x, playerY - srv.y) <= 1.7f) {
            if (!srv.encrypted && srv.health < 100) {
                srv.health = std::min(100, srv.health + 35);
                srv.memLoad = std::max(20, srv.memLoad - 30);
                score += 100;
                audioMask |= AUD_PATCH;
            }
        }
    }

    for (auto& en : enemies) {
        if (en.active && std::hypot(playerX - en.x, playerY - en.y) <= 1.25f) {
            en.hp--;
            en.revealed = 1;
            if (en.hp <= 0) {
                en.active = 0;
                score += (en.type == 4) ? 800 : 90;
                energy = std::min(100, energy + 6);
                audioMask |= AUD_SQUASH;
            } else {
                en.x = std::max(1.5f, std::min((float)GRID_W - 2.5f, en.x + dx * 2.2f));
                en.y = std::max(1.5f, std::min((float)GRID_H - 2.5f, en.y + dy * 2.2f));
                audioMask |= AUD_SQUASH;
            }
        }
    }
}

EXPORT int trace_and_block(float targetX, float targetY) {
    if (gameOver || energy < 6) return 0;
    energy -= 6;

    float ang = std::atan2(targetY - playerY, targetX - playerX);
    traceX1 = playerX;
    traceY1 = playerY;
    traceX2 = playerX + std::cos(ang) * 26.0f;
    traceY2 = playerY + std::sin(ang) * 26.0f;
    traceTimer = 4;
    audioMask |= AUD_TRACE;

    for (auto& en : enemies) {
        if (!en.active) continue;
        float dist = point_to_segment_dist(en.x, en.y, traceX1, traceY1, traceX2, traceY2);
        if (dist <= 1.2f) {
            en.hp -= 1;
            en.revealed = 1;
            if (en.hp <= 0) {
                en.active = 0;
                score += 85;
                audioMask |= AUD_SQUASH;
            }
        }
    }
    return 1;
}

EXPORT int cmd_kill_pid(int pid) {
    if (gameOver || energy < 15) return 0;
    for (auto& en : enemies) {
        if (en.active && en.pid == pid) {
            energy -= 15;
            en.active = 0;
            score += (en.type == 4) ? 900 : 150;
            screenShake = 4;
            audioMask |= AUD_SQUASH;
            return 1;
        }
    }
    return 0;
}

EXPORT int cmd_kill9_subnet() {
    if (gameOver || energy < 35) return 0;
    energy -= 35;
    empX = playerX;
    empY = playerY;
    empRadius = 0.8f;
    screenShake = 8;
    audioMask |= AUD_EMP;
    return 1;
}

EXPORT int cmd_iptables() {
    if (gameOver || energy < 25) return 0;
    energy -= 25;
    int px = (int)std::round(playerX);
    int py = (int)std::round(playerY);
    for (int ox = -2; ox <= 2; ++ox) {
        for (int oy = -2; oy <= 2; ++oy) {
            if (std::abs(ox) == 2 || std::abs(oy) == 2) {
                int fx = px + ox;
                int fy = py + oy;
                if (fx > 0 && fx < GRID_W - 1 && fy > 0 && fy < GRID_H - 1) {
                    if ((int)firewalls.size() < MAX_FIREWALLS) {
                        firewalls.push_back({fx, fy, 360});
                    }
                }
            }
        }
    }
    audioMask |= AUD_PATCH;
    return 1;
}

EXPORT int cmd_zfs_rollback(int nodeIdx) {
    if (gameOver || energy < 35) return 0;
    energy -= 35;
    bool restoredAny = false;
    for (int i = 0; i < (int)servers.size(); ++i) {
        if (nodeIdx == -1 || nodeIdx == i) {
            if (servers[i].encrypted || servers[i].health < 100) {
                servers[i].encrypted = 0;
                servers[i].health = 100;
                servers[i].memLoad = 20;
                restoredAny = true;
            }
        }
    }
    if (restoredAny) {
        score += 200;
        audioMask |= AUD_REWIND;
        return 1;
    }
    if (history.size() >= 25) {
        int steps = std::min((int)history.size() - 1, 70);
        for (int i = 0; i < steps; ++i) history.pop_back();
        Snapshot snap = history.back();
        uptime = snap.uptime;
        servers = snap.servers;
        enemies = snap.enemies;
        audioMask |= AUD_REWIND;
        return 1;
    }
    return 0;
}

EXPORT int cmd_systemctl_restart(int nodeIdx) {
    if (gameOver || energy < 20) return 0;
    if (nodeIdx < 0 || nodeIdx >= (int)servers.size()) return 0;
    if (servers[nodeIdx].encrypted) return -1;
    energy -= 20;
    servers[nodeIdx].health = 100;
    servers[nodeIdx].memLoad = 18;
    servers[nodeIdx].cpuLoad = 15;
    score += 120;
    audioMask |= AUD_PATCH;
    return 1;
}

EXPORT int cmd_isolate_node(int nodeIdx) {
    if (gameOver || energy < 10) return 0;
    if (nodeIdx < 0 || nodeIdx >= (int)servers.size()) return 0;
    energy -= 10;
    servers[nodeIdx].isolated = servers[nodeIdx].isolated ? 0 : 1;
    audioMask |= AUD_SCAN;
    return 1;
}

EXPORT int cmd_nmap() {
    if (gameOver || energy < 15) return 0;
    energy -= 15;
    scanTimer = 220;
    for (auto& en : enemies) {
        en.revealed = 1;
        en.vx *= 0.6f;
        en.vy *= 0.6f;
    }
    audioMask |= AUD_SCAN;
    return 1;
}

EXPORT void update_tick(float dt) {
    if (gameOver) return;

    simTime += dt;
    tickAccum += dt;
    stepCounter++;

    playerZ = 0.42f + 0.12f * std::sin(simTime * 5.0f);

    if (stepCounter % 2 == 0) record_snapshot();
    if (screenShake > 0) screenShake--;
    if (scanTimer > 0) scanTimer--;
    if (traceTimer > 0) traceTimer--;

    if (stepCounter % 12 == 0 && energy < 100) energy++;

    if (tickAccum >= 20.0f) {
        tickAccum = 0.0f;
        wave++;
        spawn_enemy(0);
        spawn_enemy(1);
        if (wave >= 2) spawn_enemy(2);
        if (wave % 2 == 0) spawn_enemy(3);
        if (wave % 3 == 0) spawn_enemy(4);
    }

    if (empRadius > 0.0f) {
        empRadius += 14.0f * dt;
        for (auto& en : enemies) {
            if (!en.active) continue;
            float d = std::hypot(en.x - empX, en.y - empY);
            if (std::abs(d - empRadius) <= 1.35f) {
                en.hp -= 2;
                en.revealed = 1;
                if (en.hp <= 0) {
                    en.active = 0;
                    score += 110;
                }
                audioMask |= AUD_SQUASH;
            }
        }
        if (empRadius > 8.5f) empRadius = 0.0f;
    }

    for (auto it = firewalls.begin(); it != firewalls.end();) {
        it->ttl--;
        if (it->ttl <= 0) it = firewalls.erase(it);
        else ++it;
    }

    for (auto& en : enemies) {
        if (!en.active) continue;

        float baseZ = (en.type == 4) ? 0.95f : 0.48f;
        en.z = baseZ + 0.14f * std::sin(simTime * 4.2f + en.pid);

        if (en.type == 4 && stepCounter % 120 == 0) {
            spawn_enemy(2);
        }

        if (en.type == 1 || en.type == 3 || en.type == 4) {
            int tidx = en.targetNode % (int)servers.size();
            if (servers[tidx].encrypted || servers[tidx].isolated) {
                for (int i = 0; i < (int)servers.size(); ++i) {
                    if (!servers[i].encrypted && !servers[i].isolated) {
                        tidx = i;
                        en.targetNode = i;
                        break;
                    }
                }
            }
            float tx = (float)servers[tidx].x;
            float ty = (float)servers[tidx].y;
            float ang = std::atan2(ty - en.y, tx - en.x);
            float spd = (en.type == 4) ? 1.3f : ((en.type == 3) ? 1.8f : 2.2f);
            en.vx = std::cos(ang) * spd;
            en.vy = std::sin(ang) * spd;
        }

        float nx = en.x + en.vx * dt;
        float ny = en.y + en.vy * dt;

        if (nx <= 1.0f || nx >= GRID_W - 2.0f) {
            en.vx *= -1.0f;
            nx = en.x;
        }
        if (ny <= 1.0f || ny >= GRID_H - 2.0f) {
            en.vy *= -1.0f;
            ny = en.y;
        }

        bool hitWall = false;
        for (auto& fw : firewalls) {
            if (std::abs(nx - fw.x) < 0.75f && std::abs(ny - fw.y) < 0.75f) {
                hitWall = true;
                fw.ttl -= (en.type == 4) ? 85 : 35;
                en.vx *= -1.0f;
                en.vy *= -1.0f;
                en.revealed = 1;
                break;
            }
        }

        if (!hitWall) {
            en.x = nx;
            en.y = ny;
        }

        for (auto& srv : servers) {
            if (srv.isolated) continue;
            if (std::hypot(en.x - srv.x, en.y - srv.y) < 1.05f) {
                en.revealed = 1;
                if ((en.type == 1 || en.type == 3 || en.type == 4) && !srv.encrypted) {
                    srv.encrypted = 1;
                    srv.health = 20;
                    screenShake = 5;
                    audioMask |= AUD_ALARM;
                } else if (stepCounter % 15 == 0) {
                    srv.health = std::max(0, srv.health - 12);
                    srv.memLoad = std::min(100, srv.memLoad + 18);
                    audioMask |= AUD_ALARM;
                }
            }
        }
    }

    enemies.erase(std::remove_if(enemies.begin(), enemies.end(), [](const CEnemy& e) { return !e.active; }), enemies.end());
    while ((int)enemies.size() < 2 + wave) {
        spawn_enemy(std::rand() % 3);
    }

    bool dnsDown = (servers[0].encrypted || servers[0].health < 40 || servers[0].isolated);
    bool dbDown  = (servers[6].encrypted || servers[6].health < 40 || servers[6].isolated);

    int degraded = 0;
    for (int i = 0; i < (int)servers.size(); ++i) {
        auto& srv = servers[i];
        int cascadePenalty = 0;
        if (dnsDown && i != 0) cascadePenalty += 25;
        if (dbDown && (i == 2 || i == 3 || i == 4)) cascadePenalty += 30;

        if (srv.encrypted || srv.health < 50) {
            degraded++;
            srv.cpuLoad = 92 + (std::rand() % 8);
        } else if (srv.isolated) {
            degraded++;
            srv.cpuLoad = 5;
        } else {
            srv.cpuLoad = std::min(99, 14 + wave * 4 + cascadePenalty + (std::rand() % 10));
        }
    }

    if (stepCounter % 25 == 0) {
        if (degraded > 0) {
            uptime -= degraded;
        } else if (uptime < 100) {
            uptime++;
            score += 20;
        }
    }

    if (uptime <= 0) {
        uptime = 0;
        gameOver = 1;
        save_highscore();
        audioMask |= AUD_GAMEOVER;
    }
}

EXPORT int pop_audio_events() {
    int out = audioMask;
    audioMask = 0;
    return out;
}

EXPORT void get_render_state(RenderState* outState) {
    if (!outState) return;
    outState->playerX = playerX;
    outState->playerY = playerY;
    outState->playerZ = playerZ;
    outState->score = score;
    outState->highScore = highScore;
    outState->slaNines = 9900 + uptime;
    outState->uptime = uptime;
    outState->energy = energy;
    outState->wave = wave;
    outState->gameOver = gameOver;
    outState->empRadius = empRadius;
    outState->empX = empX;
    outState->empY = empY;
    outState->screenShake = screenShake;
    outState->scanTimer = scanTimer;
    outState->traceActive = (traceTimer > 0) ? 1 : 0;
    outState->traceX1 = traceX1;
    outState->traceY1 = traceY1;
    outState->traceX2 = traceX2;
    outState->traceY2 = traceY2;
    outState->traceTimer = traceTimer;

    outState->serverCount = std::min((int)servers.size(), MAX_SERVERS);
    for (int i = 0; i < outState->serverCount; ++i) {
        outState->servers[i] = servers[i];
    }

    outState->enemyCount = std::min((int)enemies.size(), MAX_ENEMIES);
    for (int i = 0; i < outState->enemyCount; ++i) {
        outState->enemies[i] = enemies[i];
    }

    outState->firewallCount = std::min((int)firewalls.size(), MAX_FIREWALLS);
    for (int i = 0; i < outState->firewallCount; ++i) {
        outState->firewalls[i] = firewalls[i];
    }
}

} // extern "C"