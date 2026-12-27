// The arcade board, as far as its picture is concerned: 6809, memory map, two tile layers, sprites, palette.
// Only a reference for the colours and scenes of the NES version; no sound. Built by board.py.
#include <cstdint>
#include <cstring>
#include <cstdlib>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef int8_t s8; typedef int16_t s16;

struct Board {
  u8 main[0x18000], gfx1[0x4000], gfx2[0x18000], gfx3[0x20000];
  u8 ram[0x4000], spr[0x200], in[5], bank; u32 fb[256 * 224]; u16 sx, sy; int bad;
  // 6809
  u16 pc, x, y, u, s; u8 a, b, dp, cc; int cyc; bool irq, wait_, sync_;
  enum { C = 1, V = 2, Z = 4, N = 8, I = 16, H = 32, F = 64, E = 128 };
  u16 d() { return a << 8 | b; } void d(u16 v) { a = v >> 8; b = v; }

  u8 rd(u16 ad) {
    if (ad < 0x3000) return ram[ad];
    if (ad < 0x3005) return in[ad - 0x3000];
    if (ad < 0x4000) return ram[ad];
    if (ad < 0x6000) return bank == 4 ? main[0x4000 + ad - 0x4000] : main[0x10000 + (bank & 3) * 0x2000 + ad - 0x4000];
    return main[ad];
  }
  void wr(u16 ad, u8 v) {
    if (ad < 0x4000) ram[ad] = v;
    if (ad == 0x3b08) sx = (sx & 0x100) | v; if (ad == 0x3b09) sx = (sx & 0xff) | (v & 1) << 8;
    if (ad == 0x3b0a) sy = (sy & 0x100) | v; if (ad == 0x3b0b) sy = (sy & 0xff) | (v & 1) << 8;
    if (ad == 0x3c00) memcpy(spr, ram + 0x1e00, 0x200);
    if (ad == 0x3e00) bank = v == 4 ? 4 : v & 3;
  }
  u16 rw(u16 ad) { return rd(ad) << 8 | rd(ad + 1); }
  void ww(u16 ad, u16 v) { wr(ad, v >> 8); wr(ad + 1, v); }
  u8 im() { return rd(pc++); } u16 iw() { u16 v = rw(pc); pc += 2; return v; }
  void nz8(u8 v) { cc = (cc & ~(N | Z | V)) | (v & 0x80 ? N : 0) | (v ? 0 : Z); }
  void nz16(u16 v) { cc = (cc & ~(N | Z | V)) | (v & 0x8000 ? N : 0) | (v ? 0 : Z); }
  u8 add8(u8 p, u8 q, int c) { int r = p + q + c; cc &= ~(H | N | Z | V | C); if ((p ^ q ^ r) & 0x10) cc |= H; if (r & 0x80) cc |= N; if (!(r & 0xff)) cc |= Z;
    if ((p ^ r) & (q ^ r) & 0x80) cc |= V; if (r & 0x100) cc |= C; return r; }
  u8 sub8(u8 p, u8 q, int c) { int r = p - q - c; cc &= ~(N | Z | V | C); if (r & 0x80) cc |= N; if (!(r & 0xff)) cc |= Z; if ((p ^ q) & (p ^ r) & 0x80) cc |= V; if (r & 0x100) cc |= C; return r; }
  u16 add16(u16 p, u16 q) { u32 r = p + q; cc &= ~(N | Z | V | C); if (r & 0x8000) cc |= N; if (!(r & 0xffff)) cc |= Z; if ((p ^ r) & (q ^ r) & 0x8000) cc |= V; if (r & 0x10000) cc |= C; return r; }
  u16 sub16(u16 p, u16 q) { u32 r = p - q; cc &= ~(N | Z | V | C); if (r & 0x8000) cc |= N; if (!(r & 0xffff)) cc |= Z; if ((p ^ q) & (p ^ r) & 0x8000) cc |= V; if (r & 0x10000) cc |= C; return r; }
  u16 &reg(int n) { static u16 *t[4]; t[0] = &x; t[1] = &y; t[2] = &u; t[3] = &s; return *t[n]; }
  u16 idx() {
    u8 p = im(); u16 &r = reg(p >> 5 & 3); u16 e; bool ind = p & 0x10;
    if (!(p & 0x80)) { int o = p & 31; if (o & 16) o -= 32; cyc += 1; return r + o; }
    switch (p & 15) {
      case 0: e = r; r += 1; cyc += 2; break; case 1: e = r; r += 2; cyc += 3; break; case 2: r -= 1; e = r; cyc += 2; break; case 3: r -= 2; e = r; cyc += 3; break;
      case 4: e = r; break; case 5: e = r + (s8)b; cyc++; break; case 6: e = r + (s8)a; cyc++; break; case 8: e = r + (s8)im(); cyc++; break;
      case 9: e = r + iw(); cyc += 4; break; case 11: e = r + d(); cyc += 4; break; case 12: { s8 o = im(); e = pc + o; cyc++; break; }
      case 13: { u16 o = iw(); e = pc + o; cyc += 5; break; } case 15: e = iw(); cyc += 2; break; default: e = 0; bad = pc; }
    if (ind) { e = rw(e); cyc += 3; } return e;
  }
  u16 ea(int m) { if (m == 1) return dp << 8 | im(); if (m == 2) return idx(); return iw(); }
  void push(u16 &sp, u8 v) { wr(--sp, v); } u8 pull(u16 &sp) { return rd(sp++); }
  void pushm(u16 &sp, u16 other, u8 m) { if (m & 128) { push(sp, pc); push(sp, pc >> 8); } if (m & 64) { push(sp, other); push(sp, other >> 8); } if (m & 32) { push(sp, y); push(sp, y >> 8); }
    if (m & 16) { push(sp, x); push(sp, x >> 8); } if (m & 8) push(sp, dp); if (m & 4) push(sp, b); if (m & 2) push(sp, a); if (m & 1) push(sp, cc); for (int i = 0; i < 8; i++) if (m >> i & 1) cyc += i > 3 ? 2 : 1; }
  void pullm(u16 &sp, u16 &other, u8 m) { u16 v; if (m & 1) cc = pull(sp); if (m & 2) a = pull(sp); if (m & 4) b = pull(sp); if (m & 8) dp = pull(sp);
    if (m & 16) { v = pull(sp) << 8; x = v | pull(sp); } if (m & 32) { v = pull(sp) << 8; y = v | pull(sp); } if (m & 64) { v = pull(sp) << 8; other = v | pull(sp); } if (m & 128) { v = pull(sp) << 8; pc = v | pull(sp); }
    for (int i = 0; i < 8; i++) if (m >> i & 1) cyc += i > 3 ? 2 : 1; }
  u16 getr(int n) { switch (n) { case 0: return d(); case 1: return x; case 2: return y; case 3: return u; case 4: return s; case 5: return pc; case 8: return 0xff00 | a; case 9: return 0xff00 | b; case 10: return 0xff00 | cc; case 11: return 0xff00 | dp; } return 0xffff; }
  void setr(int n, u16 v) { switch (n) { case 0: d(v); break; case 1: x = v; break; case 2: y = v; break; case 3: u = v; break; case 4: s = v; break; case 5: pc = v; break; case 8: a = v; break; case 9: b = v; break; case 10: cc = v; break; case 11: dp = v; } }
  bool cond(int c) { bool r; switch (c >> 1) { case 0: r = true; break; case 1: r = !(cc & (C | Z)); break; case 2: r = !(cc & C); break; case 3: r = !(cc & Z); break; case 4: r = !(cc & V); break; case 5: r = !(cc & N); break;
      case 6: r = !(cc & N) == !(cc & V); break; default: r = !(cc & N) == !(cc & V) && !(cc & Z); } return c & 1 ? !r : r; }
  u8 rmw(int o, u8 v) { u8 c = cc & C, r;
    switch (o) {
      case 0: return sub8(0, v, 0); case 3: r = ~v; nz8(r); cc |= C; return r; case 4: r = v >> 1; nz8(r); cc = (cc & ~C) | (v & 1); return r;
      case 6: r = v >> 1 | c << 7; nz8(r); cc = (cc & ~C) | (v & 1); return r; case 7: r = v >> 1 | (v & 0x80); nz8(r); cc = (cc & ~C) | (v & 1); return r;
      case 8: r = v << 1; nz8(r); cc = (cc & ~(C | V)) | v >> 7 | ((v ^ r) & 0x80 ? V : 0); return r; case 9: r = v << 1 | c; nz8(r); cc = (cc & ~(C | V)) | v >> 7 | ((v ^ r) & 0x80 ? V : 0); return r;
      case 10: r = v - 1; nz8(r); if (v == 0x80) cc |= V; return r; case 12: r = v + 1; nz8(r); if (v == 0x7f) cc |= V; return r;
      case 13: nz8(v); return v; case 15: nz8(0); cc &= ~C; return 0; } bad = pc; return v; }
  u8 alu(int o, u8 r, u8 v) { switch (o) { case 0: case 1: return sub8(r, v, 0); case 2: return sub8(r, v, cc & C); case 4: case 5: r &= v; nz8(r); return r; case 6: nz8(v); return v; case 8: r ^= v; nz8(r); return r;
      case 9: return add8(r, v, cc & C); case 10: r |= v; nz8(r); return r; case 11: return add8(r, v, 0); } bad = pc; return r; }
  void one() {
    if (irq && !(cc & I)) { irq = false; if (!wait_) { cc |= E; pushm(s, u, 255); } wait_ = false; cc |= I; pc = rw(0xfff8); cyc += 19; }
    if (wait_) { cyc += 10; return; }
    u8 op = im(); int pg = 0; while (op == 0x10 || op == 0x11) { pg = op; op = im(); cyc++; }
    int hi = op >> 4, lo = op & 15; cyc += 2;
    if (hi == 2) { if (pg == 0x10) { u16 o = iw(); cyc += 3; if (cond(lo)) { pc += o; cyc++; } } else { s8 o = im(); cyc += 1; if (cond(lo)) pc += o; } return; }
    if (hi == 0 || hi == 6 || hi == 7) { if (hi == 0 && 0) return; u16 e = ea(hi == 0 ? 1 : hi == 6 ? 2 : 3); cyc += 4;
      if (lo == 14) { pc = e; cyc -= 3; return; } u8 v = lo == 15 ? 0 : rd(e); u8 r = rmw(lo, v); if (lo != 13) wr(e, r); return; }
    if (hi == 4) { a = rmw(lo, a); return; } if (hi == 5) { b = rmw(lo, b); return; }
    if (hi == 1) { switch (lo) {
        case 2: break; case 3: cyc += 2; break; case 6: { u16 o = iw(); pc += o; cyc += 3; break; } case 7: { u16 o = iw(); push(s, pc); push(s, pc >> 8); pc += o; cyc += 7; break; }
        case 9: { u8 c = cc & C, add = 0; if ((a & 15) > 9 || cc & H) add |= 6; if (a > 0x99 || c || (a > 0x8f && (a & 15) > 9)) add |= 0x60, c = 1; a += add; nz8(a); cc = (cc & ~C) | c; break; }
        case 10: cc |= im(); cyc++; break; case 12: cc &= im(); cyc++; break; case 13: a = b & 0x80 ? 0xff : 0; nz16(d()); break;
        case 14: { u8 p = im(); u16 t = getr(p >> 4), q = getr(p & 15); setr(p >> 4, q); setr(p & 15, t); cyc += 6; break; } case 15: { u8 p = im(); setr(p & 15, getr(p >> 4)); cyc += 4; break; } default: bad = pc; } return; }
    if (hi == 3) { switch (lo) {
        case 0: x = idx(); cc = (cc & ~Z) | (x ? 0 : Z); cyc += 2; break; case 1: y = idx(); cc = (cc & ~Z) | (y ? 0 : Z); cyc += 2; break; case 2: s = idx(); cyc += 2; break; case 3: u = idx(); cyc += 2; break;
        case 4: { u8 m = im(); pushm(s, u, m); cyc += 3; break; } case 5: { u8 m = im(); pullm(s, u, m); cyc += 3; break; } case 6: { u8 m = im(); pushm(u, s, m); cyc += 3; break; } case 7: { u8 m = im(); pullm(u, s, m); cyc += 3; break; }
        case 9: pc = pull(s) << 8; pc |= pull(s); cyc += 3; break; case 10: x += b; cyc++; break; case 11: { cc = pull(s); pullm(s, u, cc & E ? 0xfe : 0x80); cyc += 4; break; }
        case 12: cc &= im(); cc |= E; pushm(s, u, 255); wait_ = true; cyc += 6; break; case 13: { u16 r = a * b; d(r); cc = (cc & ~(Z | C)) | (r ? 0 : Z) | (r & 0x80 ? C : 0); cyc += 9; break; }
        case 15: cc |= E; pushm(s, u, 255); if (!pg) { cc |= I | F; pc = rw(0xfffa); } else pc = rw(pg == 0x10 ? 0xfff4 : 0xfff2); cyc += 5; break; default: bad = pc; } return; }
    int m = hi & 3; bool B = hi >= 12; bool w = lo == 3 || lo >= 12; u16 e = 0;
    if (m) { e = ea(m); cyc += m == 3 ? 3 : 2; }
    if (!w) { u8 &r = B ? b : a; if (lo == 7) { nz8(r); wr(e, r); return; } u8 v = m ? rd(e) : im(); u8 q = alu(lo, r, v); if (lo != 1 && lo != 5) r = q; return; }
    if (lo == 13 && !B) { if (m == 0) { s8 o = im(); push(s, pc); push(s, pc >> 8); pc += o; cyc += 5; } else { push(s, pc); push(s, pc >> 8); pc = e; cyc += 4; } return; }
    cyc += 2;
    if (lo == 13 || lo == 15) { u16 v = lo == 13 ? d() : !B ? (pg ? y : x) : (pg ? s : u); nz16(v); ww(e, v); return; }
    u16 v = m ? rw(e) : iw();
    if (lo == 3) { if (B) d(add16(d(), v)); else if (pg == 0x10) sub16(d(), v); else if (pg == 0x11) sub16(u, v); else d(sub16(d(), v)); }
    else if (lo == 12) { if (B) { d(v); nz16(v); } else sub16(pg == 0x10 ? y : pg == 0x11 ? s : x, v); }
    else { nz16(v); if (!B) (pg ? y : x) = v; else (pg ? s : u) = v; }
  }
  u32 col(int i) { u8 rg = ram[0x3800 + i], bx = ram[0x3900 + i]; int r = rg >> 4, g = rg & 15, bl = bx >> 4; return (r * 17) << 16 | (g * 17) << 8 | bl * 17; }
  int tile(int c, int px, int py) { int o = c * 32 + (px & 8 ? 16 : 0) + py, bt = 7 - (px & 7); return (gfx2[0x10000 + o] >> bt & 1) << 2 | (gfx2[0x8000 + o] >> bt & 1) << 1 | (gfx2[o] >> bt & 1); }
  int sprite(int c, int px, int py) { int o = c * 64 + (px & 8 ? 32 : 0) + py * 2 + (px >> 2 & 1), k = 3 - (px & 3); u8 lo = gfx3[o], hi = gfx3[0x10000 + o]; return (hi >> k & 1) << 3 | (hi >> (k + 4) & 1) << 2 | (lo >> k & 1) << 1 | (lo >> (k + 4) & 1); }
  void draw(int layers) {
    static u8 pr[256 * 256]; static u32 f[256 * 256];
    for (int yy = 0; yy < 256; yy++) for (int xx = 0; xx < 256; xx++) { int wx = (xx + sx) & 511, wy = (yy + sy) & 511, i = (wx >> 4) * 32 + (wy >> 4); u8 at = ram[0x2c00 + i]; int c = ram[0x2800 + i] | (at & 0xc0) << 2;
        int px = wx & 15, py = wy & 15; if (at & 0x10) px = 15 - px; if (at & 0x20) py = 15 - py; int p = tile(c, px, py); f[yy * 256 + xx] = layers & 1 ? col((at & 7) * 8 + p) : 0; pr[yy * 256 + xx] = (at & 8) && p != 0 && p != 6; }
    if (layers & 2) for (int o = 0x1fc; o >= 0; o -= 4) { u8 at = spr[o + 1]; int X = spr[o + 3] - 256 * (at & 1), Y = spr[o + 2], c = spr[o] | ((at << 2) & 0x300); for (int j = 0; j < 16; j++) for (int i = 0; i < 16; i++) { int p = sprite(c, at & 4 ? 15 - i : i, at & 8 ? 15 - j : j);
          int q = X + i, r = Y + j; if (p != 15 && q >= 0 && q < 256 && r < 256 && !pr[r * 256 + q]) f[r * 256 + q] = col(0x40 + (at >> 4 & 3) * 16 + p); } }
    if (layers & 4) for (int i = 0; i < 1024; i++) { u8 at = ram[0x2400 + i]; int c = ram[0x2000 + i] | (at & 0xc0) << 2; for (int j = 0; j < 64; j++) { int px = j & 7, py = j >> 3; if (at & 0x10) px = 7 - px; if (at & 0x20) py = 7 - py;
          int k = 3 - (px & 3); u8 v = gfx1[c * 16 + py * 2 + (px >> 2)]; int p = (v >> k & 1) << 1 | (v >> (k + 4) & 1); if (p != 3) f[((i >> 5) * 8 + (j >> 3)) * 256 + (i & 31) * 8 + (j & 7)] = col(0x80 + (at & 15) * 4 + p); } }
    memcpy(fb, f + 16 * 256, sizeof fb);
  }
};
extern "C" {
Board *b_new() { Board *m = (Board *)calloc(1, sizeof(Board)); memset(m->in, 0xff, 5); return m; }
u8 *b_ptr(Board *m, int k) { return k == 0 ? m->main : k == 1 ? m->gfx1 : k == 2 ? m->gfx2 : k == 3 ? m->gfx3 : k == 4 ? m->ram : k == 5 ? m->spr : k == 6 ? (u8 *)m->fb : m->in; }
void b_reset(Board *m) { m->cc = 0x50; m->dp = 0; m->pc = m->rw(0xfffe); m->bad = 0; }
int b_frame(Board *m, int n) { for (; n > 0; n--) { m->cyc = 0; m->irq = true; while (m->cyc < 25150 && !m->bad) m->one(); if (m->bad) break; } return m->bad; }
void b_draw(Board *m, int layers) { m->draw(layers); }
int b_get(Board *m, int k) { return k == 0 ? m->pc : k == 1 ? m->sx : k == 2 ? m->sy : k == 3 ? m->bank : m->bad; }
Board *b_clone(Board *m) { Board *q = (Board *)malloc(sizeof(Board)); memcpy(q, m, sizeof(Board)); return q; }
void b_free(Board *m) { free(m); }
}
