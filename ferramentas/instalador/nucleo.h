/* Nucleo do instalador: confere, aplica as diferencas, guarda e devolve os originais. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdarg.h>
#include <sys/stat.h>
#ifdef _WIN32
#include <windows.h>
#include <direct.h>
#define BARRA "\\"
#else
#include <unistd.h>
#include <errno.h>
#define BARRA "/"
#endif
typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64;
#define CAM 4096
typedef struct { u8 *p; size_t n; } Buf;
typedef struct { const char *nome, *senha; u8 orig[32], novo[32], conteudo[32]; u32 pos, tam, aberto; } Item;
#include "dados.h"   /* gerado por gerar.py: JOGO_*, itens[], N_ITENS, pacote[] */

static char aviso[2048];
static int falha(const char *f, ...) { va_list a; va_start(a, f); vsnprintf(aviso, sizeof aviso, f, a); va_end(a); return 0; }

/* ---- arquivos (caminhos sempre em UTF-8) ---- */
#ifdef _WIN32
static wchar_t *W(const char *s) { static wchar_t b[4][CAM]; static int k; k = (k + 1) & 3; MultiByteToWideChar(CP_UTF8, 0, s, -1, b[k], CAM); return b[k]; }
static FILE *abre(const char *c, const char *m) { return _wfopen(W(c), W(m)); }
static int troca(const char *a, const char *b) { return MoveFileExW(W(a), W(b), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0; }
static void apaga(const char *c) { DeleteFileW(W(c)); }
static void apaga_pasta(const char *c) { RemoveDirectoryW(W(c)); }
static int cria_pasta(const char *c) { return CreateDirectoryW(W(c), 0) || GetLastError() == ERROR_ALREADY_EXISTS; }
#else
static FILE *abre(const char *c, const char *m) { return fopen(c, m); }
static int troca(const char *a, const char *b) { return rename(a, b) == 0; }
static void apaga(const char *c) { unlink(c); }
static void apaga_pasta(const char *c) { rmdir(c); }
static int cria_pasta(const char *c) { return mkdir(c, 0755) == 0 || errno == EEXIST; }
#endif
static Buf ler(const char *c) {
    Buf b = {0, 0}; FILE *f = abre(c, "rb"); if (!f) return b;
    fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    if (n >= 0 && (b.p = malloc(n + 1))) { b.n = fread(b.p, 1, n, f); b.p[b.n] = 0; if (b.n != (size_t)n) { free(b.p); b.p = 0; b.n = 0; } }
    fclose(f); return b;
}
/* grava ao lado e so depois troca: se faltar luz, nunca fica arquivo pela metade */
static int gravar(const char *c, const u8 *p, size_t n) {
    char t[CAM + 8]; snprintf(t, sizeof t, "%s.tmp", c);
    FILE *f = abre(t, "wb"); if (!f) return 0;
    int ok = fwrite(p, 1, n, f) == n; ok = fflush(f) == 0 && ok; ok = fclose(f) == 0 && ok;
    if (ok) ok = troca(t, c);
    if (!ok) apaga(t);
    return ok;
}

/* ---- SHA-256 ---- */
static void sha256(const u8 *d, size_t n, u8 *s) {
    static const u32 K[64] = {
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    u32 h[8] = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
#define R(x,k) ((x) >> (k) | (x) << (32 - (k)))
    size_t tot = (n + 72) / 64 * 64;
    for (size_t o = 0; o < tot; o += 64) {
        u8 b[64]; u32 w[64], v[8];
        for (int i = 0; i < 64; i++) { size_t q = o + i;
            b[i] = q < n ? d[q] : q == n ? 0x80 : q >= tot - 8 ? (u8)((u64)n * 8 >> (8 * (tot - 1 - q))) : 0; }
        for (int i = 0; i < 16; i++) w[i] = (u32)b[4*i] << 24 | b[4*i+1] << 16 | b[4*i+2] << 8 | b[4*i+3];
        for (int i = 16; i < 64; i++) w[i] = w[i-16] + w[i-7] + (R(w[i-15],7) ^ R(w[i-15],18) ^ w[i-15] >> 3) + (R(w[i-2],17) ^ R(w[i-2],19) ^ w[i-2] >> 10);
        memcpy(v, h, 32);
        for (int i = 0; i < 64; i++) {
            u32 a = v[7] + (R(v[4],6) ^ R(v[4],11) ^ R(v[4],25)) + ((v[4] & v[5]) ^ (~v[4] & v[6])) + K[i] + w[i];
            u32 c = (R(v[0],2) ^ R(v[0],13) ^ R(v[0],22)) + ((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]));
            memmove(v + 1, v, 28); v[4] += a; v[0] = a + c; }
        for (int i = 0; i < 8; i++) h[i] += v[i];
    }
#undef R
    for (int i = 0; i < 32; i++) s[i] = h[i / 4] >> (24 - 8 * (i & 3));
}

/* ---- descompactar (deflate), com todos os limites conferidos ---- */
typedef struct { const u8 *p; size_t n, i; u32 b; int k, ruim; } Bits;
static u32 bit(Bits *s, int n) { while (s->k < n) { if (s->i >= s->n) { s->ruim = 1; return 0; } s->b |= (u32)s->p[s->i++] << s->k; s->k += 8; }
    u32 r = s->b & ((1u << n) - 1); s->b >>= n; s->k -= n; return r; }
typedef struct { short c[16], s[288]; } Huf;
static void huf(Huf *h, const u8 *l, int n) { short o[16]; memset(h->c, 0, sizeof h->c); for (int i = 0; i < n; i++) h->c[l[i]]++;
    h->c[0] = 0; o[1] = 0; for (int i = 1; i < 15; i++) o[i + 1] = o[i] + h->c[i]; for (int i = 0; i < n; i++) if (l[i]) h->s[o[l[i]]++] = i; }
static int simb(Bits *s, Huf *h) { int c = 0, f = 0, x = 0; for (int l = 1; l < 16; l++) { c |= bit(s, 1); if (s->ruim) return -1; int n = h->c[l];
    if (c - n < f) return h->s[x + c - f]; x += n; f = (f + n) << 1; c <<= 1; } return -1; }
static const short LB[29] = {3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258}, LX[29] = {0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0};
static const short DB[30] = {1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577}, DX[30] = {0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13};
static int inflar(const u8 *p, size_t n, u8 *o, size_t tam) {
    Bits s = {p, n, 0, 0, 0, 0}; size_t w = 0; int fim;
    do { fim = bit(&s, 1); int t = bit(&s, 2);
        if (t == 0) { s.b = 0; s.k = 0; if (s.i + 4 > n) return 0; u32 l = p[s.i] | p[s.i + 1] << 8; s.i += 4; if (l > n - s.i || l > tam - w) return 0; memcpy(o + w, p + s.i, l); w += l; s.i += l; continue; }
        if (t == 3) return 0;
        Huf L, D; u8 q[320]; memset(q, 0, sizeof q);
        if (t == 1) { for (int i = 0; i < 288; i++) q[i] = i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8; huf(&L, q, 288); memset(q, 5, 30); huf(&D, q, 30); }
        else { static const u8 ord[19] = {16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15}; int nl = bit(&s, 5) + 257, nd = bit(&s, 5) + 1, nc = bit(&s, 4) + 4, i = 0;
            if (nl > 286 || nd > 30) return 0;
            for (int k = 0; k < nc; k++) q[ord[k]] = bit(&s, 3);
            huf(&L, q, 19); memset(q, 0, sizeof q);
            while (i < nl + nd) { int c = simb(&s, &L), v = 0, r; if (c < 0) return 0; if (c < 16) { q[i++] = c; continue; }
                if (c == 16) { if (!i) return 0; v = q[i - 1]; r = 3 + bit(&s, 2); } else r = c == 17 ? 3 + bit(&s, 3) : 11 + bit(&s, 7);
                if (i + r > nl + nd) return 0; while (r--) q[i++] = v; }
            huf(&L, q, nl); huf(&D, q + nl, nd); }
        for (;;) { int c = simb(&s, &L); if (c < 0 || s.ruim) return 0; if (c == 256) break;
            if (c < 256) { if (w >= tam) return 0; o[w++] = c; continue; }
            if ((c -= 257) > 28) return 0; u32 l = LB[c] + bit(&s, LX[c]); c = simb(&s, &D); if (c < 0 || c > 29) return 0;
            u32 d = DB[c] + bit(&s, DX[c]); if (s.ruim || d > w || l > tam - w) return 0; while (l--) { o[w] = o[w - d]; w++; } }
    } while (!fim && !s.ruim);
    return w == tam && !s.ruim;
}

/* ---- compactar (deflate, codigo fixo): a saida e sempre igual, em qualquer sistema ---- */
typedef struct { u8 *p; size_t n; u32 b; int k; } Sai;
static void poe(Sai *s, u32 v, int n) { s->b |= v << s->k; s->k += n; while (s->k >= 8) { s->p[s->n++] = s->b; s->b >>= 8; s->k -= 8; } }
static void poeh(Sai *s, u32 v, int n) { u32 r = 0; for (int i = 0; i < n; i++) r |= (v >> i & 1) << (n - 1 - i); poe(s, r, n); }
static void lit(Sai *s, int c) { if (c < 144) poeh(s, 48 + c, 8); else if (c < 256) poeh(s, 400 + c - 144, 9); else if (c < 280) poeh(s, c - 256, 7); else poeh(s, 192 + c - 280, 8); }
static Buf compactar(const u8 *d, size_t n) {
    Buf r = {0, 0}; Sai s = {malloc(n + n / 4 + 64), 0, 0, 0}; int *cab = malloc(65536 * sizeof(int)), *ant = malloc((n + 1) * sizeof(int));
    if (!s.p || !cab || !ant) { free(s.p); free(cab); free(ant); return r; }
    memset(cab, 255, 65536 * sizeof(int)); s.p[s.n++] = 0x78; s.p[s.n++] = 0xDA; poe(&s, 1, 1); poe(&s, 1, 2);
#define H(i) (((u32)d[i] | (u32)d[(i)+1] << 8 | (u32)d[(i)+2] << 16) * 2654435761u >> 16)
    for (size_t i = 0; i < n;) { size_t ml = 0, md = 0, lim = n - i < 258 ? n - i : 258;
        if (lim >= 3) { int j = cab[H(i)]; for (int t = 0; j >= 0 && i - j <= 32768 && t < 128 && ml < lim; t++, j = ant[j])
            if (d[j + ml] == d[i + ml]) { size_t l = 0; while (l < lim && d[j + l] == d[i + l]) l++; if (l > ml) { ml = l; md = i - j; } } }
        size_t anda = 1;
        if (ml >= 3) { int a = 28; while (LB[a] > (int)ml) a--; lit(&s, 257 + a); poe(&s, ml - LB[a], LX[a]);
            a = 29; while (DB[a] > (int)md) a--; poeh(&s, a, 5); poe(&s, md - DB[a], DX[a]); anda = ml; }
        else lit(&s, d[i]);
        while (anda--) { if (i + 3 <= n) { u32 h = H(i); ant[i] = cab[h]; cab[h] = i; } i++; } }
#undef H
    lit(&s, 256); poe(&s, 0, 7); u32 a = 1, b = 0; for (size_t i = 0; i < n; i++) { a = (a + d[i]) % 65521; b = (b + a) % 65521; }
    s.p[s.n++] = b >> 8; s.p[s.n++] = b; s.p[s.n++] = a >> 8; s.p[s.n++] = a;
    free(cab); free(ant); r.p = s.p; r.n = s.n; return r;
}

/* ---- formato dos arquivos do jogo ---- */
static void cifra(const char *senha, u8 *p, size_t n, int fecha) {
    u64 k = 0xA1B34F58CAD705B2ull; for (; *senha; senha++) k = (k + (u8)*senha) * 141;
    for (size_t i = 0; i < n; i++) { u8 x = p[i], y = x ^ (u8)(k >> (i & 31)); p[i] = y; k = (k + (fecha ? y : x)) * 141; } }
static Buf abrir(Buf b, const char *senha) {
    Buf r = {0, 0}; if (b.n < 7) return r; u8 *c = malloc(b.n); if (!c) return r; memcpy(c, b.p, b.n); cifra(senha, c, b.n, 0);
    u32 t = c[0] | c[1] << 8 | c[2] << 16 | (u32)c[3] << 24;
    if (t && t < 1u << 28 && c[4] == 0x78 && (r.p = malloc(t))) { r.n = t; if (!inflar(c + 6, b.n - 6, r.p, t)) { free(r.p); r.p = 0; r.n = 0; } }
    free(c); return r;
}
static Buf fechar(Buf b, const char *senha) {
    Buf z = compactar(b.p, b.n), r = {0, 0}; if (z.p && (r.p = malloc(z.n + 4))) { r.n = z.n + 4;
        for (int i = 0; i < 4; i++) r.p[i] = b.n >> 8 * i; memcpy(r.p + 4, z.p, z.n); cifra(senha, r.p, r.n, 1); } free(z.p); return r;
}
/* diferencas: u32 tamanho final; depois (u32 copia_de, u32 copia_n, u32 novo_n, bytes)* */
static u32 le32(const u8 *p) { return p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24; }
static Buf aplicar(Buf o, const Item *it) {
    Buf r = {0, 0}; u8 *d = malloc(it->aberto); if (!d) return r;
    if (inflar(pacote + it->pos + 2, it->tam - 2, d, it->aberto) && it->aberto >= 4) { u32 t = le32(d); size_t w = 0, i = 4; int ok = (r.p = malloc(t + 1)) != 0;
        while (ok && i < it->aberto) { if (i + 12 > it->aberto) { ok = 0; break; } u32 a = le32(d + i), n = le32(d + i + 4), m = le32(d + i + 8); i += 12;
            if (a > o.n || n > o.n - a || n > t - w || m > t - w - n || m > it->aberto - i) { ok = 0; break; }
            memcpy(r.p + w, o.p + a, n); w += n; memcpy(r.p + w, d + i, m); w += m; i += m; }
        if (ok && w == t) r.n = t; else { free(r.p); r.p = 0; } }
    free(d); return r;
}
static Buf traduzir(Buf orig, const Item *it) { Buf a = abrir(orig, it->senha), n = {0, 0}, r = {0, 0}; if (a.p) n = aplicar(a, it); if (n.p) r = fechar(n, it->senha); free(a.p); free(n.p); return r; }

/* ---- instalar / remover ---- */
#define GUARDA "traducao-ptbr-originais"
static int pasta_do_jogo(const char *j) { char c[CAM]; snprintf(c, CAM, "%s" BARRA "Data" BARRA "%s", j, itens[0].nome); FILE *f = abre(c, "rb"); if (f) fclose(f); return f != 0; }
enum { FALTA, ORIGINAL, NOVA, ANTIGA, IGUAL, OUTRO };
static int estado(Buf b, const Item *it, Buf marca) {
    if (!b.p) return FALTA; u8 h[32]; sha256(b.p, b.n, h);
    if (!memcmp(h, it->orig, 32)) return ORIGINAL; if (!memcmp(h, it->novo, 32)) return NOVA;
    if (marca.p) { char x[128]; int k = snprintf(x, sizeof x, "%s ", it->nome); for (int i = 0; i < 32; i++) k += snprintf(x + k, sizeof x - k, "%02x", h[i]); if (strstr((char *)marca.p, x)) return ANTIGA; }
    Buf a = abrir(b, it->senha); int r = OUTRO; if (a.p) { sha256(a.p, a.n, h); if (!memcmp(h, it->conteudo, 32)) r = IGUAL; } free(a.p); return r;
}
static void cam(char *c, const char *j, const char *p, const char *n) { snprintf(c, CAM, "%s" BARRA "%s" BARRA "%s", j, p, n); }
static Buf guardado(const char *j, const Item *it) { char c[CAM]; u8 h[32]; cam(c, j, GUARDA, it->nome); Buf b = ler(c); if (b.p) { sha256(b.p, b.n, h); if (memcmp(h, it->orig, 32)) { free(b.p); b.p = 0; b.n = 0; } } return b; }

static int instalar(const char *j) {
    static Buf atual[N_ITENS], orig[N_ITENS], novo[N_ITENS]; char c[CAM]; int ok = 0, faltam = 0, i;
    if (!pasta_do_jogo(j)) return falha("Esta pasta não é a do jogo. Escolha a pasta \"%s\", a que tem a pasta Data dentro.", JOGO_PASTA);
    cam(c, j, GUARDA, "instalado.txt"); Buf marca = ler(c);
    memset(atual, 0, sizeof atual); memset(orig, 0, sizeof orig); memset(novo, 0, sizeof novo);
    /* 1: prepara tudo na memoria, sem tocar no jogo */
    for (i = 0; i < N_ITENS; i++) { const Item *it = &itens[i]; cam(c, j, "Data", it->nome); atual[i] = ler(c); int e = estado(atual[i], it, marca);
        if (e == NOVA || e == IGUAL) continue;
        if (e == ORIGINAL) { if ((orig[i].p = malloc(atual[i].n))) { orig[i].n = atual[i].n; memcpy(orig[i].p, atual[i].p, atual[i].n); } } else if (e == ANTIGA) orig[i] = guardado(j, it);
        if (!orig[i].p) { falha("O jogo está numa versão diferente da esperada (%s) ou foi modificado por outro mod.\n\nNada foi alterado. Na Steam, use Propriedades > Arquivos instalados > Verificar integridade e tente de novo.", JOGO_VERSAO); goto fim; }
        novo[i] = traduzir(orig[i], it); u8 h[32]; if (novo[i].p) sha256(novo[i].p, novo[i].n, h);
        if (!novo[i].p || memcmp(h, it->novo, 32)) { falha("Não consegui montar um dos arquivos traduzidos. Nada foi alterado."); goto fim; }
        faltam++; }
    if (!faltam) { ok = 1; falha("A tradução já está instalada."); goto fim; }
    /* 2: guarda os originais */
    snprintf(c, CAM, "%s" BARRA GUARDA, j); if (!cria_pasta(c)) { falha("Sem permissão para gravar na pasta do jogo. Nada foi alterado."); goto fim; }
    for (i = 0; i < N_ITENS; i++) if (orig[i].p) { Buf g = guardado(j, &itens[i]); if (!g.p) { cam(c, j, GUARDA, itens[i].nome);
            if (!gravar(c, orig[i].p, orig[i].n)) { falha("Não consegui guardar os arquivos originais (falta espaço ou permissão). O jogo não foi alterado."); goto fim; } } free(g.p); }
    /* 3: troca; se um falhar, desfaz os anteriores */
    for (i = 0; i < N_ITENS; i++) if (novo[i].p) { cam(c, j, "Data", itens[i].nome); if (!gravar(c, novo[i].p, novo[i].n)) {
            int volta = 1; for (int k = 0; k < i; k++) if (novo[k].p) { cam(c, j, "Data", itens[k].nome); volta &= gravar(c, atual[k].p, atual[k].n); }
            falha("Não consegui trocar os arquivos. Feche o jogo e tente de novo%s", volta ? ".\n\nO jogo ficou como estava." : ". Depois verifique a integridade dos arquivos na Steam."); goto fim; } }
     /* 4: anota o que instalou, para uma versao futura reconhecer */
    { char *t = malloc(N_ITENS * 128 + 1); int k = 0; if (t) { for (i = 0; i < N_ITENS; i++) { k += sprintf(t + k, "%s ", itens[i].nome); for (int b = 0; b < 32; b++) k += sprintf(t + k, "%02x", itens[i].novo[b]); k += sprintf(t + k, "\n"); }
      cam(c, j, GUARDA, "instalado.txt"); gravar(c, (u8 *)t, k); } free(t); }
    ok = 1; falha("Tradução instalada!\n\nÉ só abrir o jogo. Se ele estiver em japonês, troque o idioma nas opções: o português entra no lugar do inglês.");
fim: for (i = 0; i < N_ITENS; i++) { free(atual[i].p); free(orig[i].p); free(novo[i].p); } free(marca.p); return ok;
}
static int remover(const char *j) {
    char c[CAM]; int feitos = 0, sem = 0, erro = 0, outro = 0; if (!pasta_do_jogo(j)) return falha("Esta pasta não é a do jogo. Escolha a pasta \"%s\".", JOGO_PASTA);
    cam(c, j, GUARDA, "instalado.txt"); Buf marca = ler(c);
    for (int i = 0; i < N_ITENS; i++) { cam(c, j, "Data", itens[i].nome); Buf a = ler(c); int e = estado(a, &itens[i], marca); free(a.p);
        if (e == ORIGINAL) continue; if (e == OUTRO) { outro++; continue; }   /* jogo atualizado: nao mexe */
        Buf g = guardado(j, &itens[i]); if (!g.p) sem++; else if (gravar(c, g.p, g.n)) feitos++; else erro++; free(g.p); }
    free(marca.p);
    if (erro) return falha("Não consegui devolver %d arquivo(s). Feche o jogo e tente de novo.", erro);
    if (sem) return falha("Os originais de %d arquivo(s) não estão guardados. Na Steam, use Propriedades > Arquivos instalados > Verificar integridade para voltar ao original.", sem);
    for (int i = 0; i < N_ITENS; i++) { cam(c, j, GUARDA, itens[i].nome); apaga(c); } cam(c, j, GUARDA, "instalado.txt"); apaga(c); snprintf(c, CAM, "%s" BARRA GUARDA, j); apaga_pasta(c);
    if (!feitos) falha(outro ? "Não há tradução para remover: o jogo parece ter sido atualizado." : "O jogo já está no original."); else falha("Tradução removida. O jogo voltou ao original.");
    return 1;
}

/* ---- achar o jogo nas pastas da Steam ---- */
static int na_steam(const char *raiz, char *r) {
    char c[CAM]; snprintf(r, CAM, "%s" BARRA "steamapps" BARRA "common" BARRA "%s", raiz, JOGO_PASTA); if (pasta_do_jogo(r)) return 1;
    snprintf(c, CAM, "%s" BARRA "steamapps" BARRA "libraryfolders.vdf", raiz); Buf b = ler(c); int ok = 0;
    for (char *p = (char *)b.p; !ok && p && (p = strstr(p, "\"path\""));) { p = strchr(p + 6, '"'); if (!p) break; char l[CAM]; int k = 0; for (p++; *p && *p != '"' && k < CAM - 1; p++) { if (*p == '\\' && p[1]) p++; l[k++] = *p; } l[k] = 0;
        snprintf(r, CAM, "%s" BARRA "steamapps" BARRA "common" BARRA "%s", l, JOGO_PASTA); ok = pasta_do_jogo(r); }
    free(b.p); if (!ok) r[0] = 0; return ok;
}
