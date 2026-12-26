/* Instalador para Windows: uma janela so. Tambem aceita --instalar/--remover "pasta". */
#include "nucleo.h"
#include <shlobj.h>
#include <commctrl.h>
static char jogo[CAM]; static HWND campo, estado_t; static HFONT fonte, grande; static HBRUSH branco;
static void utf8(const wchar_t *w, char *c) { if (!WideCharToMultiByte(CP_UTF8, 0, w, -1, c, CAM, 0, 0)) c[0] = 0; }
static int reg(HKEY r, const wchar_t *k, const wchar_t *v, char *c) { wchar_t w[1024]; DWORD t = sizeof w - 2; memset(w, 0, sizeof w); if (RegGetValueW(r, k, v, RRF_RT_REG_SZ, 0, w, &t)) return 0; for (wchar_t *p = w; *p; p++) if (*p == '/') *p = '\\'; utf8(w, c); return 1; }
static void achar(void) { char r[CAM];
    if (reg(HKEY_CURRENT_USER, L"Software\\Valve\\Steam", L"SteamPath", r) && na_steam(r, jogo)) return;
    if (reg(HKEY_LOCAL_MACHINE, L"SOFTWARE\\WOW6432Node\\Valve\\Steam", L"InstallPath", r) && na_steam(r, jogo)) return;
    if (reg(HKEY_LOCAL_MACHINE, L"SOFTWARE\\Valve\\Steam", L"InstallPath", r) && na_steam(r, jogo)) return;
    if (na_steam("C:\\Program Files (x86)\\Steam", jogo)) return;
    for (char d = 'C'; d <= 'Z'; d++) { snprintf(r, CAM, "%c:\\SteamLibrary", d); if (GetDriveTypeA((char[]){d, ':', '\\', 0}) == DRIVE_FIXED && na_steam(r, jogo)) return; }
    jogo[0] = 0; }
static int CALLBACK inicio(HWND h, UINT m, LPARAM l, LPARAM d) { (void)l; if (m == BFFM_INITIALIZED && d) SendMessageW(h, BFFM_SETSELECTIONW, TRUE, d); return 0; }
static void mostra(void) { SetWindowTextW(estado_t, jogo[0] ? L"Jogo encontrado. É só clicar em Instalar." : L"Não achei o jogo sozinho. Clique em Procurar e escolha a pasta dele."); }
static LRESULT CALLBACK janela(HWND h, UINT m, WPARAM w, LPARAM l) {
    if (m == WM_CTLCOLORSTATIC) { SetBkMode((HDC)w, TRANSPARENT); return (LRESULT)branco; }
    if (m == WM_DESTROY) { PostQuitMessage(0); return 0; }
    if (m == WM_COMMAND && HIWORD(w) == BN_CLICKED) { wchar_t p[CAM]; int id = LOWORD(w);
        if (id == IDCANCEL) { DestroyWindow(h); return 0; }
        GetWindowTextW(campo, p, CAM);
        if (id == 3) { BROWSEINFOW b = {0}; b.hwndOwner = h; b.lpszTitle = L"Escolha a pasta do jogo (a que tem a pasta Data dentro)"; b.ulFlags = BIF_RETURNONLYFSDIRS | BIF_NEWDIALOGSTYLE | BIF_NONEWFOLDERBUTTON; b.lpfn = inicio; b.lParam = p[0] ? (LPARAM)p : 0;
            LPITEMIDLIST i = SHBrowseForFolderW(&b); if (i) { if (SHGetPathFromIDListW(i, p)) { char c[CAM]; utf8(p, c); SetWindowTextW(campo, p); int ok = pasta_do_jogo(c); snprintf(jogo, CAM, "%s", ok ? c : ""); if (ok) mostra(); else SetWindowTextW(estado_t, L"Esta pasta não é a do jogo: falta a pasta Data dentro dela."); } CoTaskMemFree(i); } }
        if (id == 1 || id == 2) { utf8(p, jogo); SetWindowTextW(estado_t, L"Trabalhando..."); UpdateWindow(estado_t); HCURSOR c = SetCursor(LoadCursor(0, IDC_WAIT));
            int ok = id == 1 ? instalar(jogo) : remover(jogo); SetCursor(c); SetWindowTextW(estado_t, ok ? L"Pronto." : L"Não deu certo."); MessageBoxW(h, W(aviso), L"Tradução PT-BR", ok ? MB_ICONINFORMATION : MB_ICONWARNING); }
        return 0; }
    return DefWindowProcW(h, m, w, l); }
int WINAPI wWinMain(HINSTANCE in, HINSTANCE x, PWSTR cmd, int show) { (void)x; (void)cmd;
    int n; wchar_t **a = CommandLineToArgvW(GetCommandLineW(), &n);
    if (n > 1) { int rem = !wcscmp(a[1], L"--remover"); if (!rem && wcscmp(a[1], L"--instalar")) return 2; if (n > 2) utf8(a[2], jogo); else achar();
        int ok = rem ? remover(jogo) : instalar(jogo); HANDLE o = GetStdHandle(STD_OUTPUT_HANDLE); DWORD g; if (o) WriteFile(o, aviso, strlen(aviso), &g, 0); return !ok; }
    CoInitialize(0); INITCOMMONCONTROLSEX ic = {sizeof ic, ICC_STANDARD_CLASSES}; InitCommonControlsEx(&ic); achar();
    HDC dc = GetDC(0); int dpi = GetDeviceCaps(dc, LOGPIXELSY); ReleaseDC(0, dc);
#define E(v) MulDiv(v, dpi, 96)
    fonte = CreateFontW(-E(14), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, L"Segoe UI"); grande = CreateFontW(-E(21), 0, 0, 0, 600, 0, 0, 0, 1, 0, 0, 5, 0, L"Segoe UI"); branco = GetSysColorBrush(COLOR_WINDOW);
    WNDCLASSW c = {0}; c.lpfnWndProc = janela; c.hInstance = in; c.hbrBackground = branco; c.lpszClassName = L"PTBR"; c.hCursor = LoadCursor(0, IDC_ARROW); c.hIcon = LoadIcon(in, MAKEINTRESOURCE(1)); RegisterClassW(&c);
    RECT r = {0, 0, E(560), E(236)}; DWORD est = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX; AdjustWindowRect(&r, est, 0); int lw = r.right - r.left, lh = r.bottom - r.top;
    HWND h = CreateWindowW(L"PTBR", W("Tradução PT-BR " PT_VERSAO), est, (GetSystemMetrics(SM_CXSCREEN) - lw) / 2, (GetSystemMetrics(SM_CYSCREEN) - lh) / 2, lw, lh, 0, 0, in, 0);
#define C(cl, tx, es, X, Y, L, A, id, f) ({ HWND q = CreateWindowExW(0, cl, tx, WS_CHILD | WS_VISIBLE | (es), E(X), E(Y), E(L), E(A), h, (HMENU)(INT_PTR)(id), in, 0); SendMessageW(q, WM_SETFONT, (WPARAM)(f), 0); q; })
    C(L"STATIC", W(JOGO_NOME), SS_NOPREFIX, 20, 16, 520, 30, 0, grande);
    C(L"STATIC", L"Tradução para português do Brasil", 0, 20, 48, 520, 22, 0, fonte);
    C(L"STATIC", L"Pasta do jogo:", 0, 20, 84, 300, 20, 0, fonte);
    campo = C(L"EDIT", W(jogo), WS_BORDER | WS_TABSTOP | ES_AUTOHSCROLL, 20, 106, 414, 26, 0, fonte);
    C(L"BUTTON", L"Procurar...", WS_TABSTOP, 442, 105, 98, 28, 3, fonte);
    estado_t = C(L"STATIC", L"", SS_NOPREFIX, 20, 142, 520, 22, 0, fonte); mostra();
    HWND b = C(L"BUTTON", L"Instalar tradução", WS_TABSTOP | BS_DEFPUSHBUTTON, 20, 186, 170, 34, 1, fonte);
    C(L"BUTTON", L"Remover tradução", WS_TABSTOP, 200, 186, 170, 34, 2, fonte); C(L"BUTTON", L"Fechar", WS_TABSTOP, 442, 186, 98, 34, IDCANCEL, fonte);
    ShowWindow(h, show); SetFocus(b); MSG m; while (GetMessageW(&m, 0, 0, 0) > 0) if (!IsDialogMessageW(h, &m)) { TranslateMessage(&m); DispatchMessageW(&m); }
    return 0; }
