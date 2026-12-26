/* Instalador para Linux e Steam Deck: janela pelo zenity ou kdialog; sem eles, terminal. */
#include "nucleo.h"
static char jogo[CAM];
static void aspas(char *d, size_t t, const char *s) { size_t k = 0; d[k++] = '\''; for (; *s && k + 6 < t; s++) { if (*s == '\'') { memcpy(d + k, "'\\''", 4); k += 4; } else d[k++] = *s; } d[k++] = '\''; d[k] = 0; }
static int roda(char *sai, const char *f, ...) { static char c[CAM * 6]; va_list a; va_start(a, f); vsnprintf(c, sizeof c, f, a); va_end(a);
    FILE *p = popen(c, "r"); if (!p) return -1; if (sai) { if (!fgets(sai, CAM, p)) sai[0] = 0; sai[strcspn(sai, "\n")] = 0; } char l[256]; while (fgets(l, sizeof l, p)); int r = pclose(p); return r < 0 ? -1 : r >> 8 & 255; }
static int tem(const char *p) { return roda(0, "command -v %s 2>/dev/null", p) == 0; }
static void achar(void) { static const char *P[] = {".steam/steam", ".steam/root", ".local/share/Steam", ".steam/debian-installation", ".var/app/com.valvesoftware.Steam/.local/share/Steam", ".var/app/com.valvesoftware.Steam/data/Steam", "snap/steam/common/.local/share/Steam"};
    const char *h = getenv("HOME"); char r[CAM]; if (h) for (unsigned i = 0; i < sizeof P / sizeof *P; i++) { snprintf(r, CAM, "%s/%s", h, P[i]); if (na_steam(r, jogo)) return; } jogo[0] = 0; }
#define TIT "'Tradução PT-BR " PT_VERSAO "'"
int main(int n, char **a) {
    if (n > 1) { int rem = !strcmp(a[1], "--remover"); if (!rem && strcmp(a[1], "--instalar")) { printf("%s - tradução PT-BR %s\nuso: %s [--instalar | --remover] [pasta do jogo]\n", JOGO_NOME, PT_VERSAO, a[0]); return 2; }
        if (n > 2) snprintf(jogo, CAM, "%s", a[2]); else achar();
        if (!jogo[0]) { puts("Não achei o jogo. Informe a pasta dele."); return 1; }
        int ok = rem ? remover(jogo) : instalar(jogo); puts(aviso); return !ok; }
    achar();
    int tela = getenv("DISPLAY") || getenv("WAYLAND_DISPLAY"), z = tela && tem("zenity"), k = tela && !z && tem("kdialog");
    if (!z && !k) { char l[CAM]; printf("%s - tradução PT-BR %s\n", JOGO_NOME, PT_VERSAO);
        if (!jogo[0]) { printf("Pasta do jogo: "); fflush(stdout); if (!fgets(jogo, CAM, stdin)) return 1; jogo[strcspn(jogo, "\n")] = 0; }
        printf("Jogo: %s\n[1] Instalar  [2] Remover  [outro] Sair: ", jogo); fflush(stdout); if (!fgets(l, CAM, stdin)) return 1;
        if (l[0] != '1' && l[0] != '2') return 0; int ok = l[0] == '2' ? remover(jogo) : instalar(jogo); puts(aviso); return !ok; }
    for (;;) { char m[CAM * 2], q[CAM * 3], s[CAM] = ""; int faz = 0, r;
        if (jogo[0]) snprintf(m, sizeof m, "%s\n\nJogo encontrado em:\n%s", JOGO_NOME, jogo); else snprintf(m, sizeof m, "%s\n\nNão achei o jogo sozinho. Escolha a pasta dele.", JOGO_NOME);
        aspas(q, sizeof q, m);
        if (z) { r = jogo[0] ? roda(s, "zenity --question --no-markup --width=520 --title=" TIT " --text=%s --ok-label='Instalar tradução' --cancel-label=Fechar --extra-button='Remover tradução' --extra-button='Escolher pasta' 2>/dev/null", q)
                             : roda(s, "zenity --question --no-markup --width=520 --title=" TIT " --text=%s --ok-label='Escolher pasta' --cancel-label=Fechar 2>/dev/null", q);
            faz = !strncmp(s, "Remover", 7) ? 2 : !strncmp(s, "Escolher", 8) ? 3 : r == 0 ? (jogo[0] ? 1 : 3) : 0; }
        else { roda(s, "kdialog --title " TIT " --menu %s %s 3 'Escolher outra pasta' 2>/dev/null", q, jogo[0] ? "1 'Instalar tradução' 2 'Remover tradução'" : ""); faz = atoi(s); }
        if (!faz) return 0;
        if (faz == 3) { s[0] = 0; if (z) roda(s, "zenity --file-selection --directory --title='Pasta do jogo' 2>/dev/null"); else roda(s, "kdialog --getexistingdirectory \"$HOME\" 2>/dev/null");
            if (!s[0]) continue; if (pasta_do_jogo(s)) { strcpy(jogo, s); continue; } falha("Esta pasta não é a do jogo. Escolha a pasta \"%s\", a que tem a pasta Data dentro.", JOGO_PASTA); r = 0; }
        else r = faz == 2 ? remover(jogo) : instalar(jogo);
        aspas(q, sizeof q, aviso);
        if (z) roda(0, "zenity --%s --no-markup --width=460 --title=" TIT " --text=%s 2>/dev/null", r ? "info" : "error", q); else roda(0, "kdialog --title " TIT " --%s %s 2>/dev/null", r ? "msgbox" : "error", q);
        if (r) return 0; }
}
