// A player who can die. He searches his way through the game with the core: from every place he has reached alive he tries on with
// random buttons, and keeps the new places that he survives. Nothing in the game's memory is changed, so the result is a list
// of buttons from power-on that wins honestly, without losing a life.
//     player ROM MOVIE.in|MOVIE.places|- MOVIE.out SECONDS SEED [LEVELS]
// GOD=1 in the environment: he gets his armour back before every frame and the minutes never fall to 0, so that no hit kills him;
// pits and water still do. (Making him untouchable does not work: he then takes no key, and the invisible traps, kind $21, which wait
// for his touch are never sprung, fill all places for objects and keep the boss from coming.) For the mechanical run through the whole
// game. The frames played so are marked in the movie itself.
// A movie holds one byte of buttons for each frame; the bit of SELECT, which the search never presses, says "armour in this frame".
// "Level" counts the sections passed since the start of the search; at every
// new one the movie so far is written to MOVIE.out.LEVEL and played once more from power-on. The search ends after LEVELS of them
// (default 99), when the game leaves play for good (the ending), or when the time is over: then the movie of the place where a fight stands best, or of the farthest.
// MOVIE.out.places holds the places of the newest level; a later run goes on from them.
#include "core.cpp"
#include <cstdio>
#include <cstddef>
#include <vector>
#include <unordered_map>
#include <cmath>
#include <ctime>
#include <cstdlib>
#include <string>
using namespace std;

static const size_t HEAD = offsetof(Nes, fb);
struct Snap { vector<u8> d; u8 reg2, mm3ram; bool warm; };
static void save(Nes *m, Snap &s) { s.d.assign((u8 *)m, (u8 *)m + HEAD); s.reg2 = m->reg2; s.mm3ram = m->mm3ram; s.warm = m->warm; }
static void load(Nes *m, const Snap &s) { u8 *prg = m->prg; memcpy(m, s.d.data(), HEAD); m->prg = prg; m->reg2 = s.reg2; m->mm3ram = s.mm3ram; m->warm = s.warm; m->nhits = m->napu = 0; }

// nes_frame, but the loop at C39C that waits for the next tick (LDA $4E, CMP $32, BCC: 9 cycles) is not run instruction by
// instruction. again() plays every result with the real nes_frame and compares the memory.
static int quick(Nes *m, u8 joy) {
  m->joy = joy; u32 f = m->frame; const u8 *r = m->ram;
  while (m->frame == f) {
    if (m->pc == 0xC39C && !m->nmi && r[0x4E] < r[0x32]) {
      for (int i = 0; i < 3; i++) { m->nstep(); m->ppu(); }        // once for real: A and the flags
      if (m->pc != 0xC39C || m->nmi || m->frame != f) continue;
      while (m->line != 240) { while (m->cyc < m->linecyc) m->cyc += 9; m->ppu(); if (m->frame != f) break; }
      while (m->cyc + 9 < m->linecyc) m->cyc += 9;
      if (m->frame != f) break;
    }
    m->nstep(); if (m->jam) return 2; m->ppu();
  }
  return 0;
}

enum { A = 1, B = 2, START = 8, UP = 16, DOWN = 32, LEFT = 64, RIGHT = 128, SAFE = 4 };
static u64 rs;
static u32 rnd(u32 n) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (u32)(rs >> 20) % n; }

struct Cell { Snap s; int parent; vector<u8> in; u32 frames, tried, died, seen = 0; u32 x, y; int level; int rank = 0; };
static vector<Cell> cells;
static unordered_map<u64, int> at;
static unordered_map<u32, u32> crowd;            // how many places there are at each spot, whatever the state of the game
static vector<vector<int>> levels(1);              // the places of each level, oldest first
static Nes *m;
static u8 *R;
static const u8 *rom; static u32 romsize; static vector<u8> intro;

static int foes() {                              // strength left of the big enemies: big men, giants, Satan, dragon, final devil
  int h = 0;
  for (int i = 1; i < 22; i++) if (R[0x4F0 + i] & 0x80) { u8 t = R[0x631 + i]; if (t == 5) h += 1 + max(0, 15 - R[0x61D + i]); else if (t == 9 || t == 0x15 || t == 0x1F) h += 1 + max(0, 31 - R[0x647 + i]); else if (t == 8) h += 1 + (R[0x61D + i] & 31) / 3; }
  return h;
}
static bool big(int i) { u8 t = R[0x631 + i]; return R[0x4F0 + i] & 0x80 && (t == 5 || t == 8 || t == 9 || t == 0x15 || t == 0x1F); }
static bool play() { return R[0xCD] == 3 && R[0x4F0] & 0x80; }
static const bool GOD = getenv("GOD") != nullptr;
static u8 shield(Nes *k, u8 b) { if (b & SAFE && k->pc >= 0xC39C && k->pc < 0xC3A2 && k->ram[0xCD] == 3 && (k->ram[0x4F0] & 0x81) == 0x80) { k->ram[0x4F0] &= 0xDF; if (!k->ram[0x6F6]) k->ram[0x6F6] = 1; } return b & ~SAFE; }
static bool dying() { return R[0x4F0] & 0x80 && R[0x4F0] & 1 && (!GOD || R[0x4F0] & 0x20); }
static u32 px() { return R[0x583] * 256 + R[0x5AF]; }
static u32 py() { return R[0x56D] * 240 + R[0x599]; }
static u64 key(int level) {
  u32 y = py();
  u64 k = level; k = k << 12 | px() >> 4; k = k << 8 | (y >> 4 & 255); k = k << 1 | (R[0x4F0] >> 5 & 1);          // armour
  k = k << 1 | (R[0xC9] != 0); k = k << 1 | (R[0xBF] != 0); k = k << 7 | (foes() & 127); k = k << 3 | (R[0xC5] & 7);
  return k;
}
static vector<u8> movie_to(int end, const vector<u8> &more) {
  vector<int> path; for (int k = end; k >= 0; k = cells[k].parent) path.push_back(k);
  vector<u8> v = intro;
  for (size_t i = path.size(); i-- > 0;) v.insert(v.end(), cells[path[i]].in.begin(), cells[path[i]].in.end());
  v.insert(v.end(), more.begin(), more.end());
  return v;
}
static void write(const char *name, const vector<u8> &v) { FILE *f = fopen(name, "wb"); fwrite(v.data(), 1, v.size(), f); fclose(f); }
// once more from power-on: does the list of buttons alone lead there?
static bool again(const vector<u8> &v, const Nes *want) {
  Nes *k = nes_new(rom, romsize, nullptr); k->render = false; for (u8 b : v) nes_frame(k, shield(k, b));
  bool ok = !want || !memcmp(k->ram, want->ram, 0x800);
  printf("    from power-on: %zu frames, section %d, round %02X, x %u, lives %d, armour %s, weapon %02X, time %d:%d%d%s\n", v.size(), k->ram[0xC2], k->ram[0xAA],
         k->ram[0x583] * 256 + k->ram[0x5AF], k->ram[0x715], k->ram[0x4F0] & 0x20 ? "no" : "yes", k->ram[0xC5], k->ram[0x6F6], k->ram[0x6FA], k->ram[0x6FC], !want ? "" : ok ? ", memory equal" : ", MEMORY DIFFERS");
  fflush(stdout); free(k); return ok;
}
// unharmed he may go straight for the nearest big enemy: up to it, face it and throw, now and then with a jump
static u8 fight(int i, int hop) {
  int near = 0, d = 99999; for (int k = 1; k < 22; k++) if (big(k)) { int e = R[0x583 + k] * 256 + R[0x5AF + k] - (int)px(); if (abs(e) < abs(d)) d = e, near = k; }
  if (!near) return 0;
  return (abs(d) > 56 || i % 16 < 3 ? (d > 0 ? RIGHT : LEFT) : 0) | (i % 8 < 4 ? B : 0) | (hop && i % hop < 6 ? A : 0);
}
static u32 spot(const Cell &c) { return c.level << 20 | (c.x >> 4) << 8 | (c.y >> 4 & 255); }
// how far the fight has come: the key or a beaten boss is best, then the less strength is left the better
// (Satan does not mind the weapon $36, the dragon not the lance)
static int rank_of(const Cell &c) { const u8 *r = c.s.d.data() + offsetof(Nes, ram); int h = 0, n = 0; bool no = false;
  for (int i = 1; i < 22; i++) if (r[0x4F0 + i] & 0x80) { u8 t = r[0x631 + i]; if (t == 5) h += 1 + max(0, 15 - r[0x61D + i]), n++;       // giants count the hits up, the others too, but in $0647
    else if (t == 9 || t == 0x15 || t == 0x1F) h += 1 + max(0, 31 - r[0x647 + i]), n++, no |= r[0xC5] == (t == 9 ? 0x36 : t == 0x15 ? 0x40 : 0); else if (t == 0x1E) n++; }
  return (r[0xC9] ? 1000 : 0) + (r[0xBF] ? 1000 : 0) + (n && !no ? 200 - h : 0); }
static void add(u64 k, Cell &&q) { q.rank = rank_of(q); at[k] = cells.size(); crowd[spot(q)]++; if ((int)levels.size() <= q.level) levels.resize(q.level + 1); levels[q.level].push_back(cells.size()); cells.push_back(move(q)); }

// the places of the newest level, for the next run: at each spot the two reached soonest, with and without armour
// (with GOD also one for every state of a fight and every weapon)
static void keep(const char *name) {
  unordered_map<u64, int> best; auto &L = levels.back();
  for (int j : L) { if (cells[j].s.d.empty()) continue; const u8 *r = cells[j].s.d.data() + offsetof(Nes, ram); u64 k = (u64)spot(cells[j]) << 1 | (r[0x4F0] >> 5 & 1); if (GOD) k = (k << 12 | cells[j].rank) << 3 | (r[0xC5] >> 1 & 7);
    auto it = best.find(k); if (it == best.end() || cells[j].frames < cells[it->second].frames) best[k] = j; }
  FILE *f = fopen((string(name) + ".tmp").c_str(), "wb"); u32 n = best.size(); fwrite("GNGPLACE", 1, 8, f); fwrite(&n, 4, 1, f);
  for (auto &b : best) { Cell &c = cells[b.second]; auto v = movie_to(b.second, {}); u32 z = v.size(); u8 e[3] = {c.s.reg2, c.s.mm3ram, c.s.warm};
    fwrite(&c.frames, 4, 1, f); fwrite(&z, 4, 1, f); fwrite(v.data(), 1, z, f); fwrite(c.s.d.data(), 1, HEAD, f); fwrite(e, 1, 3, f); }
  fclose(f); rename((string(name) + ".tmp").c_str(), name);
}

static void map(int lv) {                        // where he has been: one sign for 16 points, the number of places there
  int x0 = 9999, x1 = 0, y0 = 9999, y1 = 0; unordered_map<int, int> n;
  for (int j : levels[lv]) { int x = cells[j].x >> 4, y = cells[j].y >> 4; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y); n[y * 4096 + x]++; }
  for (int y = y0; y <= y1; y++) { printf("    %4d ", y * 16); for (int x = x0; x <= x1; x++) { int k = n[y * 4096 + x]; putchar(!k ? '.' : k < 10 ? '0' + k : '+'); } putchar('\n'); }
  printf("         from x %d\n", x0 * 16); fflush(stdout);
}

int main(int c, char **v) {
  FILE *f = fopen(v[1], "rb"); static u8 bytes[1 << 20]; romsize = fread(bytes, 1, sizeof bytes, f); fclose(f); rom = bytes;
  m = nes_new(rom, romsize, nullptr); R = m->ram; m->render = false;
  double secs = atof(v[4]); rs = 88172645463325252ull ^ (u64)atoi(v[5]) * 0x9E3779B97F4A7C15ull; int target = c > 6 ? atoi(v[6]) : 99;
  bool places = false; u32 np = 0; f = strcmp(v[2], "-") ? fopen(v[2], "rb") : nullptr; char head[8] = "";
  if (f && fread(head, 1, 8, f) == 8 && !memcmp(head, "GNGPLACE", 8)) {         // the places an earlier run has kept
    places = true; if (fread(&np, 4, 1, f) != 1) return 2;
    for (u32 i = 0; i < np; i++) { Cell q; u32 z; u8 e[3]; q.s.d.resize(HEAD); if (fread(&q.frames, 4, 1, f) != 1 || fread(&z, 4, 1, f) != 1) return 2; q.in.resize(z);
      if (fread(q.in.data(), 1, z, f) != z || fread(q.s.d.data(), 1, HEAD, f) != HEAD || fread(e, 1, 3, f) != 3) return 2;
      q.s.reg2 = e[0]; q.s.mm3ram = e[1]; q.s.warm = e[2]; q.parent = -1; q.tried = q.died = 0; q.level = 0; load(m, q.s); q.x = px(); q.y = py(); add(key(0), move(q)); }
    printf("%u places from %s\n", np, v[2]);
  }
  if (f) fclose(f);
  if (!places) {
  if (strcmp(v[2], "-")) { f = fopen(v[2], "rb"); int b; while ((b = fgetc(f)) != EOF) intro.push_back(b); fclose(f); }
  for (u8 b : intro) nes_frame(m, shield(m, b));
  if (intro.empty()) {                           // title, file screen, the empty file 1, then until he stands in the game
    auto go = [&](int k, u8 b) { while (k--) { nes_frame(m, b); intro.push_back(b); } };
    go(200, 0); go(6, START); go(60, 0); go(5, A); go(20, 0);
    for (int i = 0; i < 3000 && !play(); i++) go(1, i % 40 < 5 ? START : 0);
  }
  for (int i = 0; i < 1500 && !play(); i++) { nes_frame(m, 0); intro.push_back(0); }
  if (!play()) { printf("not in play: section %d\n", R[0xC2]); return 2; }
  printf("start: section %d, round %02X, lives %d, weapon %02X, armour %s, time %d:%d%d\n", R[0xC2], R[0xAA], R[0x715], R[0xC5], R[0x4F0] & 0x20 ? "no" : "yes", R[0x6F6], R[0x6FA], R[0x6FC]);
  Cell first; save(m, first.s); first.parent = -1; first.frames = first.tried = first.died = 0; first.x = px(); first.y = py(); first.level = 0; add(key(0), move(first)); }
  auto now = [] { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; };
  double t0 = now(), since = t0, say = 30; int said = 0; u64 frames = 0; u32 runs = 0, deaths = 0; bool over = false; string out = v[3];
  while (now() - t0 < secs && !over && (int)levels.size() - 1 < target) {
    // choose a level: the newest, but the longer nothing new comes the more often an earlier one; then one of its newest places
    // or any; the less often tried and the less often fatal the better
    int lv = levels.size() - 1; u32 back = 5 + min(35.0, (now() - since) / 15);
    while (lv > 0 && (int)levels.size() - lv < 3 && rnd(100) < back) lv--;
    vector<int> &L = levels[lv]; int pick = L[0]; double top = -1;
    for (int i = 0; i < 25; i++) {
      int k = rnd(3) == 0 ? L[L.size() - 1 - rnd(min<u32>(L.size(), 60))] : L[rnd(L.size())];
      double w = (1.0 + rnd(100) / 100.0) / (1 + cells[k].tried + 2 * cells[k].died) / sqrt(1 + cells[k].seen) / crowd[spot(cells[k])];
      if (w > top) top = w, pick = k;
    }
    if (GOD && rnd(2)) { int hi = 0; for (int j : L) if (!cells[j].s.d.empty()) hi = max(hi, cells[j].rank);       // half of the tries: on from where the fight stands best
      if (hi) { top = -1; for (int i = 0; i < 400; i++) { int k = L[rnd(L.size())]; if (cells[k].rank < hi - 2 || cells[k].s.d.empty()) continue; double w = (1.0 + rnd(100) / 100.0) / (1 + cells[k].tried); if (w > top) top = w, pick = k; } } }
    else if (GOD && cells[pick].s.d.size() && cells[pick].s.d[offsetof(Nes, ram) + 0xC2] >= 11 && rnd(2)) {        // the castle: the way leads up
      u32 low = 99999; for (int j : L) if (!cells[j].s.d.empty()) low = min(low, cells[j].y);
      top = -1; for (int i = 0; i < 400; i++) { int k = L[rnd(L.size())]; if (cells[k].s.d.empty() || cells[k].y > low + 100) continue; double w = (1.0 + rnd(100) / 100.0) / (1 + cells[k].tried) / sqrt(crowd[spot(cells[k])]); if (w > top) top = w, pick = k; } }
    bool brave = GOD && rnd(3);
    int hop = rnd(3) ? 34 + rnd(60) : 0;
    cells[pick].tried++; runs++;
    load(m, cells[pick].s);
    u8 sec = R[0xC2], round = R[0xAA], lives = R[0x715]; bool dead = false, won = false;
    struct Pend { u64 k; Snap s; vector<u8> in; u32 fr; }; vector<Pend> pend;
    vector<u8> in; u8 dir = 0; int left = 0, jump = 0, shoot = 0; u32 bias = rnd(3), y0 = 0; int len = brave ? 420 : 260, climb = 0; u8 seek = 0; bool held = false;
    for (int i = 0; i < len; i++) {
      if (left-- <= 0) {
        u32 q = rnd(24);
        dir = q < 9 ? (bias == 2 ? LEFT : RIGHT) : q < 13 ? (bias == 2 ? RIGHT : LEFT) : q < 18 ? UP : q < 21 ? DOWN : 0;
        left = dir & (UP | DOWN) ? 16 + rnd(90) : 4 + rnd(rnd(3) ? 36 : 80);
        seek = dir & (LEFT | RIGHT) && rnd(3) == 0 ? (rnd(3) ? UP : DOWN) : 0; if (seek) left = 30 + rnd(120);      // walk to the next ladder and take it
        climb = 0; jump = !(dir & UP) && rnd(3) == 0; shoot = rnd(3) != 0;
      }
      if (dir & (UP | DOWN) && ++climb % 12 == 0) { u32 y = py(); if (climb > 12 && y == y0 && (dir & UP || rnd(3) == 0)) left = 0; y0 = y; }     // no ladder here
      u8 b = dir | (jump && left % 12 > 6 ? A : 0) | (shoot && i % 8 < 4 ? B : 0);
      if (seek) { bool on = (R[0x522] & 0xFC) == 0x14; if (on) { b = seek; left = max(left, 2); held = true; } else if (held) held = false, seek = 0, left = 0, b = 0; else b = left % 10 < 4 ? seek : dir; }
      if (brave) { u8 f = fight(i, hop); if (f) b = f; }
      if (R[0xCD] != 3) b = 0;
      if (GOD) b |= SAFE;
      if (quick(m, shield(m, b)) == 2) { printf("the program stopped\n"); in.push_back(b); write(v[3], movie_to(pick, in)); return 3; }
      frames++; in.push_back(b);
      if (R[0x715] < lives || dying()) { dead = true; break; }
      if (R[0xC2] != sec || R[0xAA] != round) { won = true; break; }
      if (R[0xCD] != 3 && i == len - 1 && len < 9000) len++;                 // between two stages: wait
      if (i % 8 == 7 && play() && !dying() && (GOD || !(R[0x4F0] & 0x40))) { pend.push_back({key(lv), {}, in, cells[pick].frames + (u32)in.size()}); save(m, pend.back().s); }
      while (!pend.empty() && pend[0].in.size() + 48 < in.size()) {      // alive most of a second later: a place to start from
        Pend &p = pend[0]; auto it = at.find(p.k);
        if (it == at.end() || cells[it->second].frames > p.fr + 60) {      // new, or reached a second sooner than before
          Cell q; q.s = move(p.s); q.parent = pick; q.in = move(p.in); q.frames = p.fr; q.tried = q.died = 0; q.level = lv;
          u8 *r = q.s.d.data() + offsetof(Nes, ram); q.x = r[0x583] * 256 + r[0x5AF]; q.y = r[0x56D] * 240 + r[0x599];
          if (it != at.end()) for (size_t j = 0; j < L.size(); j++) if (L[j] == it->second) { cells[L[j]].s.d = vector<u8>(); L.erase(L.begin() + j); break; }
          add(p.k, move(q)); since = max(since, now() - 300);
        }
        else cells[it->second].seen++;                                     // the places he seldom gets to are tried more
        pend.erase(pend.begin());
        if (cells[pick].s.d.empty()) break;
      }
    }
    if (dead) { deaths++; cells[pick].died++; }
    if (won || (!dead && R[0xCD] != 3)) {          // over the map into the next section, or the end
      int i = 0; for (; i < 12000 && !play(); i++) { u8 b = GOD ? SAFE : 0; quick(m, shield(m, b)); in.push_back(b); if (R[0x715] < lives) break; }
      if (R[0x715] < lives) { deaths++; continue; }
      bool end = !play(); auto mv = movie_to(pick, in);
      u64 k = key(lv + 1); auto it = at.find(k); int fr = cells[pick].frames + in.size();
      bool fresh = (int)levels.size() == lv + 1;
      if (end || fresh) {
        printf("%s level %d after %.0f s: section %d -> %d, round %02X -> %02X, frame %zu, %zu places, %u deaths in %u tries\n", end ? "THE GAME HAS LEFT PLAY," : "PASSED:", lv + 1, now() - t0, sec, R[0xC2], round, R[0xAA], mv.size(), cells.size(), deaths, runs);
        write((out + "." + to_string(lv + 1)).c_str(), mv); again(mv, m); since = now();
      }
      if (end) { write(v[3], mv); over = true; break; }
      if (it == at.end() || cells[it->second].frames > (u32)fr + 60) {
        Cell q; save(m, q.s); q.parent = pick; q.in = in; q.frames = fr; q.tried = q.died = 0; q.x = px(); q.y = py(); q.level = lv + 1; add(k, move(q));
        for (int o = 0; o + 3 < (int)levels.size(); o++) for (int j : levels[o]) cells[j].s.d = vector<u8>();       // room
      }
    }
    if (now() - t0 > say) { say += 60; u32 far = 0; for (int j : levels.back()) far = max(far, cells[j].x);
      printf("  %4.0f s: level %zu, %zu places here, farthest x %u, fight %d, %u tries, %u deaths, %.0f frames a second\n", now() - t0, levels.size() - 1, levels.back().size(), far, [] { int h = 0; for (int j : levels.back()) h = max(h, cells[j].rank); return h; }(), runs, deaths, frames / (now() - t0)); fflush(stdout); if (++said % 5 == 0) { map(levels.size() - 1); keep((out + ".places").c_str()); } }
  }
  if (!over) { keep((out + ".places").c_str()); int e = levels.back()[0]; for (int j : levels.back()) if (!cells[j].s.d.empty() && (cells[j].rank != cells[e].rank ? cells[j].rank > cells[e].rank : cells[j].x > cells[e].x)) e = j; auto mv = movie_to(e, {}); write(v[3], mv); printf("time over\n"); map(levels.size() - 1); load(m, cells[e].s); again(mv, m); }
  return over ? 0 : 1;
}
