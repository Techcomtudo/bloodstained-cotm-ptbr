"""Gera os instaladores (Windows e Linux) da traducao de um jogo.

    python3 gerar.py jogos/bloodstained-cotm VERSAO

Leva so as diferencas entre original/ e build/: sem o jogo, o instalador nao
serve para nada e nenhum arquivo do jogo vai junto. Saida em <jogo>/pacote/.
"""
import collections, ctypes, glob, hashlib, json, os, shutil, struct, subprocess, sys, tarfile, zipfile, zlib
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from motores import inti


def diferencas(a, b, bl=16):
    """(copia_de, copia_n, bytes novos)*: copia do original tudo que der."""
    ix = {}
    for i in range(0, len(a) - bl + 1, bl):
        ix.setdefault(a[i:i + bl], i)
    ops, i, de, n, ini = [], 0, 0, 0, 0
    while i <= len(b) - bl:
        # primeiro tenta seguir alinhado com a ultima copia
        j = de + n + (i - ini) if ops or n else i
        if b[i:i + bl] != a[j:j + bl] or b[i:i + bl].count(b[i]) == bl:
            j = ix.get(b[i:i + bl], -1) if b[i:i + bl].count(b[i]) != bl else (j if b[i:i + bl] == a[j:j + bl] else -1)
        if j < 0:
            i += 1; continue
        k = bl
        while i + k < len(b) and j + k < len(a):
            p = min(4096, len(b) - i - k, len(a) - j - k)
            if b[i + k:i + k + p] == a[j + k:j + k + p]:
                k += p; continue
            while b[i + k] == a[j + k]: k += 1
            break
        while i > ini and j and b[i - 1] == a[j - 1]:
            i -= 1; j -= 1; k += 1
        ops.append((de, n, b[ini:i])); de, n = j, k
        i += k; ini = i
    ops.append((de, n, b[ini:]))
    return struct.pack("<I", len(b)) + b"".join(struct.pack("<3I", d, m, len(x)) + x for d, m, x in ops)


def main(jogo, versao):
    J = os.path.abspath(jogo); cfg = json.load(open(os.path.join(J, "instalador.json")))
    O, N = os.path.join(J, "original", "Data"), os.path.join(J, "build", "Data")
    tmp = os.path.join(J, "build", "instalador"); os.makedirs(tmp, exist_ok=True)
    s = lambda t: json.dumps(t, ensure_ascii=False)
    # o compactador do instalador e usado aqui tambem, para saber como o arquivo final vai ficar
    open(os.path.join(tmp, "dados.h"), "w").write('#define JOGO_PASTA ""\n#define JOGO_VERSAO ""\n#define N_ITENS 1\nstatic const Item itens[1]; static const u8 pacote[1];\n')
    open(os.path.join(tmp, "z.c"), "w").write('#include "nucleo.h"\nBuf fecha(u8*p,size_t n,const char*s){Buf b={p,n};return fechar(b,s);}\n')
    subprocess.check_call(["gcc", "-O2", "-w", "-shared", "-fPIC", "-I" + tmp, "-I" + AQUI, "-o", tmp + "/z.so", tmp + "/z.c"])
    class Buf(ctypes.Structure): _fields_ = [("p", ctypes.POINTER(ctypes.c_uint8)), ("n", ctypes.c_size_t)]
    z = ctypes.CDLL(tmp + "/z.so"); z.fecha.restype = Buf; z.fecha.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p]
    itens, pac, novos = [], b"", 0
    os.makedirs(tmp + "/esperado", exist_ok=True)
    for n in sorted(os.listdir(N)):
        o, b = (open(os.path.join(p, n), "rb").read() for p in (O, N))
        t = inti.identificar(o); a, c = inti.abrir(o, t), inti.abrir(b, t)
        d = diferencas(a, c)
        novos += len(d); x = zlib.compress(d, 9)
        r = z.fecha(c, len(c), inti.TIPOS[t][0].encode()); f = ctypes.string_at(r.p, r.n)
        assert inti.abrir(f, t) == c
        open(f"{tmp}/esperado/{n}", "wb").write(f)
        h = lambda q: "{" + ",".join(str(v) for v in hashlib.sha256(q).digest()) + "}"
        itens.append(f'{{"{n}","{inti.TIPOS[t][0]}",{h(o)},{h(f)},{h(c)},{len(pac)},{len(x) - 4},{len(d)}}}')
        pac += x[:-4]
        print(f"{n[:8]} {t} original {len(a):>9,} novo {len(c):>9,} diferenca {len(x):>8,}")
    with open(os.path.join(tmp, "dados.h"), "w") as f:
        for k in ("JOGO_NOME", "JOGO_PASTA", "JOGO_VERSAO"): f.write(f"#define {k} {s(cfg[k])}\n")
        f.write(f"#define PT_VERSAO {s(versao)}\n#define N_ITENS {len(itens)}\nstatic const Item itens[] = {{\n" + ",\n".join(itens) + "};\nstatic const u8 pacote[] = {" + ",".join(map(str, pac)) + "};\n")
    print(f"diferencas: {len(pac):,} bytes")
    P = os.path.join(J, "pacote"); shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
    base = cfg["arquivo"]
    op = ["-O2", "-Wall", "-Wno-misleading-indentation", "-Wno-format-truncation", "-s", "-I" + tmp, "-I" + AQUI]
    lin = f"{P}/{base}-linux"
    subprocess.check_call(["gcc", *op, "-static", "-o", lin, AQUI + "/linux.c"])
    MW = sorted(glob.glob(os.path.expanduser("~/.local/opt/llvm-mingw-*/bin")))[-1]
    subprocess.check_call([MW + "/i686-w64-mingw32-windres", "-I" + AQUI, AQUI + "/windows.rc", tmp + "/w.o"])
    exe = f"{P}/{base}-windows.exe"
    subprocess.check_call([MW + "/i686-w64-mingw32-gcc", *op, "-static", "-municode", "-mwindows", "-o", exe, AQUI + "/windows.c", tmp + "/w.o", "-lcomctl32", "-lole32", "-lshell32", "-lgdi32", "-ladvapi32", "-luuid"])
    leia = open(os.path.join(J, "LEIA-ME.txt")).read().replace("{VERSAO}", versao)
    open(P + "/LEIA-ME.txt", "w", encoding="utf-8-sig", newline="\r\n").write(leia)
    with zipfile.ZipFile(f"{P}/{base}-{versao}-windows.zip", "w", zipfile.ZIP_DEFLATED) as f:
        f.write(exe, os.path.basename(exe)); f.write(P + "/LEIA-ME.txt", "LEIA-ME.txt")
    def limpa(i): i.uid = i.gid = 0; i.uname = i.gname = ""; return i   # nada do computador do dono
    with tarfile.open(f"{P}/{base}-{versao}-linux.tar.gz", "w:gz") as f:
        f.add(lin, os.path.basename(lin), filter=limpa); f.add(P + "/LEIA-ME.txt", "LEIA-ME.txt", filter=limpa)
    for n in sorted(os.listdir(P)): print(f"{os.path.getsize(P + '/' + n):>9,} {n}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
