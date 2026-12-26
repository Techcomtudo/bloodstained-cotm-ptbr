"""Bloodstained: Curse of the Moon - extrair, montar, conferir, instalar.

  cotm.py exportar      original/Data -> textos/textos.json (preserva o que ja foi traduzido)
  cotm.py montar        textos.json -> build/Data (so os arquivos alterados)
  cotm.py conferir      relatorio de limites, marcas e textos sem traducao
  cotm.py previa        desenha as falas do build em imagens/previa_*.png
  cotm.py instalar      copia o build para o jogo (guarda o original antes)
  cotm.py restaurar     devolve os arquivos originais ao jogo
"""
import collections, hashlib, json, os, re, shutil, struct, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from motores import inti

J = os.path.join(AQUI, "..", "jogos", "bloodstained-cotm")
ORIG, BUILD = os.path.join(J, "original", "Data"), os.path.join(J, "build", "Data")
TEXTOS = os.path.join(J, "textos", "textos.json")
PT = os.path.join(J, "textos", "traducao_pt.json")
JOGO = os.environ.get("COTM_DIR", os.path.expanduser(
    "~/.steam/debian-installation/steamapps/common/Bloodstained Curse of the Moon"))

# textos que sobraram de Mighty Gunvolt Burst: nao aparecem neste jogo
TTB_SOBRA = ("3e06eb1a", "afe712f4", "f280b35d", "88324d3f", "a6c57f5a")
FALAS = {  # sprites montados letra a letra: familia da fonte
    "ce3ff7ca": "D", "fc87cf73": "D", "14ec4a4a": "D", "000f0f5e": "D", "3e73c006": "D",
    "48fb4636": "D", "eb9e8a78": "D", "cf733726": "D", "d065293b": "M", "f9cf9391": "M"}
DIGITA = ("ce3ff7ca", "fc87cf73", "14ec4a4a")   # efeito maquina de escrever
MARCA = re.compile(r"<[^>]+>|btn\d\d|%\w|[↑↓→※＋]")

ACENTO = {"́": ("....##..", "...##..."), "̀": ("..##....", "...##..."),
          "̂": ("...##...", "..#..#.."), "̃": ("..##..#.", ".#..##..")}
LETRAS = json.load(open(os.path.join(J, "letras.json")))   # impressao digital do desenho -> letra


def arq(pref, pasta=ORIG):
    return next(os.path.join(pasta, n) for n in os.listdir(pasta) if n.startswith(pref))


def digital(m):
    return hashlib.md5(np.packbits(m).tobytes()).hexdigest()[:12]


def mascara(cel):
    return (cel[..., 3] > 0) & (cel[..., :3].max(2) > 120)


def pecas(d):
    """Por quadro: [(char ou None, laranja, x, y_topo, vertices crus)]"""
    W, H, b = inti.imagem(d)
    A = np.frombuffer(b, np.uint8).reshape(H, W, 4)
    f = struct.unpack_from("<I", d, 0x1C)[0]
    cache, r = {}, []
    for i, q in enumerate(inti.ler_quadros(d)):
        p = f + 4 + 24 * i
        pv = p + struct.unpack_from("<I", d, p + 8)[0]
        L = []
        for k, (x0, y0, x1, y1, u0, v0, u1, v1) in enumerate(q):
            uv = (round(u0), round(v0), round(u1), round(v1))
            if uv not in cache:
                c = A[uv[1]:uv[3], uv[0]:uv[2]]
                ch, lar = None, False
                if c.shape[:2] == (8, 8) and x1 - x0 == 8:
                    m = mascara(c)
                    ch = LETRAS.get(digital(m))
                    if ch and m.any():
                        lar = tuple(c[m][0][:3]) != (255, 255, 255)
                cache[uv] = ch, lar
            L.append((*cache[uv], round(x0), round(y0), d[pv + 80 * k:pv + 80 * k + 80]))
        r.append(L)
    return r


def COR(d):
    """Cor de destaque (BGR) usada nas letras deste arquivo."""
    W, H, b = inti.imagem(d)
    A = np.frombuffer(b, np.uint8).reshape(H, W, 4)
    n = collections.Counter()
    for q in inti.ler_quadros(d):
        for x0, y0, x1, y1, u0, v0, u1, v1 in q:
            c = A[round(v0):round(v1), round(u0):round(u1)]
            if c.shape[:2] == (8, 8):
                m = mascara(c)
                if m.any() and digital(m) in LETRAS:
                    n[tuple(int(v) for v in c[m][0][:3])] += 1
    return next((k for k, _ in n.most_common() if k != (255, 255, 255)), (57, 190, 247))


def texto_de(P):
    """Texto de um quadro + geometria. {..} = laranja. Espaco = lacuna."""
    linhas = collections.defaultdict(list)
    for c, lar, x, y, _ in P:
        if c and c != " ":
            linhas[y].append((x, c, lar))
    ys = sorted(linhas, reverse=True)
    xs = [min(l)[0] for l in linhas.values()]
    if not ys:
        return "", None
    esq = min(xs)
    sai, geo = [], []
    for y in ys:
        l = sorted(linhas[y])
        s, px, cor = "", l[0][0], False
        for x, c, lar in l:
            s += ("}" if cor and not lar else "") + " " * round((x - px) / 8) + ("{" if lar and not cor else "") + c
            cor, px = lar, x + 8
        sai.append(s + ("}" if cor else ""))
        geo.append([l[0][0], y, l[-1][0] + 8 - l[0][0]])
    return "\n".join(sai), geo


def paginas(n8, P):
    if n8 not in DIGITA:
        return [(i, i) for i in range(len(P))]
    ini, r = 0, []
    for i in range(len(P)):
        # um quadro solto no comeco (ordem trocada no original) pertence a pagina seguinte
        if i + 1 == len(P) or (len(P[i + 1]) < len(P[i]) and i - ini > 2):
            r.append((ini, i)); ini = i + 1
    return r


def exportar():
    velho = {}
    if os.path.exists(TEXTOS):
        velho = {t["id"]: t for t in json.load(open(TEXTOS))}
    elif os.path.exists(PT):
        velho = json.load(open(PT))
    T = []
    for n in sorted(os.listdir(ORIG)):
        b = open(os.path.join(ORIG, n), "rb").read()
        if inti.identificar(b) == "ttb" and not n.startswith(TTB_SOBRA):
            r = sorted(inti.ler_ttb(inti.abrir(b, "ttb")), key=lambda x: x[3])
            for ja, en in zip(r[::2], r[1::2]):
                s = en[4].decode()
                if re.search(r"[A-Za-z]{2}", re.sub(r"<[^>]+>", "", s)):
                    T.append(dict(id=f"{n[:8]}:{en[0]:08x}", ja=ja[4].decode(), en=s))
    for n8 in FALAS:
        P = pecas(inti.abrir(open(arq(n8), "rb").read(), "osb"))
        for a, z in paginas(n8, P):
            s, geo = texto_de(P[z])
            if re.search(r"[A-Za-z]{2}", s):
                T.append(dict(id=f"{n8}:{a}-{z}", en=s, geo=geo))
    for t in T:
        t.update({k: v for k, v in velho.get(t["id"], {"pt": ""}).items() if k in ("pt", "alinhar", "max")})
    os.makedirs(os.path.dirname(TEXTOS), exist_ok=True)
    json.dump(T, open(TEXTOS, "w"), ensure_ascii=False, indent=1)
    print(len(T), "textos,", len({t["en"] for t in T}), "distintos,", sum(bool(t["pt"]) for t in T), "traduzidos")


def banco():
    """Desenhos das letras, por familia de fonte."""
    B = {"D": {}, "M": {}}
    for n8, fam in FALAS.items():
        d = inti.abrir(open(arq(n8), "rb").read(), "osb")
        W, H, b = inti.imagem(d)
        A = np.frombuffer(b, np.uint8).reshape(H, W, 4)
        for q in inti.ler_quadros(d):
            for x0, y0, x1, y1, u0, v0, u1, v1 in q:
                c = A[round(v0):round(v1), round(u0):round(u1)]
                if c.shape[:2] == (8, 8):
                    m = mascara(c)
                    ch = LETRAS.get(digital(m))
                    if ch and m.any():
                        B[fam].setdefault(ch, m)
    return B


def desenho(B, fam, ch):
    """Celula 8x14: linhas 0-3 para acento, 4-11 a letra, 12-13 para a cedilha."""
    import unicodedata
    base, *ac = unicodedata.normalize("NFD", ch)
    g = B[fam].get(base)
    if g is None:
        raise KeyError(f"sem desenho para {ch!r} na fonte {fam}")
    c = np.zeros((14, 8), bool)
    c[4:12] = g
    if ac:
        topo = 4
        if ac[0] == "̧":
            c[12, 3:5] = True; c[13, 2:4] = True
            return c
        if base in "ij":
            linhas = np.flatnonzero(g.any(1))
            vazio = next(k for k in range(linhas[0], 8) if not g[k].any())
            c[4:4 + vazio] = False
        topo = int(np.flatnonzero(c.any(1))[0])
        for k, l in enumerate(ACENTO[ac[0]]):
            c[max(0, topo - 3) + k] |= np.array([x == "#" for x in l])
    return c


def posicionar(t, linhas):
    """[(char, laranja, x, y)] mantendo alinhamento e alturas do original."""
    geo = t["geo"]
    en = [re.sub("[{}]", "", l) for l in t["en"].split("\n")]
    esq = {g[0] for g in geo}
    centros = [g[0] + g[2] / 2 for g in geo]
    if t.get("alinhar"):
        al = t["alinhar"]
    elif len(esq) == 1 and geo[0][0] >= 0:
        al = "esq"
    elif max(centros) - min(centros) <= 9 and (len(geo) > 1 or geo[0][0] < 0):
        al = "centro"
    else:
        al = "linha"      # cada linha comeca onde a original comecava
    r = []
    for k, l in enumerate(linhas):
        if not l.strip():
            continue
        nu = re.sub("[{}]", "", l)
        g = geo[k]
        a = al if isinstance(al, str) else al[k]
        if a == "centro":
            x = round((sum(centros) / len(centros) if isinstance(al, str) else centros[k]) - len(nu) * 4)
        elif a == "dir":
            x = g[0] + g[2] - len(nu) * 8
        else:
            x = g[0]
        lar = False
        for c in l:
            if c in "{}":
                lar = c == "{"
                continue
            if c != " ":
                r.append((c, lar, x, g[1]))
            x += 8
    return r


def montar_osb(n8, itens, B):
    d = inti.abrir(open(arq(n8), "rb").read(), "osb")
    w = struct.unpack_from("<14I", d)
    W, H, nf, fo = w[3], w[4], w[9], w[7]
    P = pecas(d)
    fam = FALAS[n8]
    cor = COR(d)
    pos = {}
    for t in itens:
        a, z = map(int, t["id"].split(":")[1].split("-"))
        pos[a, z] = posicionar(t, t["pt"].split("\n"))
    precisa = sorted({(c, l) for v in pos.values() for c, l, *_ in v})
    cols = (W - 1) // 10
    H2 = H
    while H2 - H < 16 * -(-len(precisa) // cols) + 1:
        H2 *= 2
    img = np.zeros((2, H2, W, 4), np.uint8)
    for k, o in enumerate((w[5], w[13])):
        img[k, :H] = np.frombuffer(d, np.uint8, W * H * 4, o).reshape(H, W, 4)
    cel = {}
    for k, (c, lar) in enumerate(precisa):
        x, y = 1 + k % cols * 10, H + 1 + k // cols * 16
        m = desenho(B, fam, c)
        img[0, y:y + 14, x:x + 8][m] = (*(cor if lar else (255, 255, 255)), 255)
        img[1, y:y + 14, x:x + 8][m] = (0, 128, 128, 255)
        cel[c, lar] = x, y
    esc = H / H2

    def cru(v):                       # peca que nao e letra: so corrige a coordenada vertical
        f = list(struct.unpack("<20f", v))
        for k in range(4, 20, 5):
            f[k] *= esc
        return struct.pack("<20f", *f)

    def letra(c, lar, x, y):
        u, v = cel[c, lar]
        u0, u1, v0, v1 = u / W, (u + 8) / W, v / H2, (v + 14) / H2
        t, b = y + 4, y - 10
        return struct.pack("<20f", x, b, 0, u0, v1, x, t, 0, u0, v0, x + 8, t, 0, u1, v0, x + 8, b, 0, u1, v1)

    novo = [[cru(p[4]) for p in q] for q in P]
    for (a, z), L in pos.items():
        for i in range(a, z + 1):
            q = P[i]
            tl = [k for k, p in enumerate(q) if p[0]]
            corte = tl[0] if tl else 0
            antes = [cru(p[4]) for p in q[:corte] if not p[0]]
            depois = [cru(p[4]) for p in q[corte:] if not p[0]]
            tot = sum(1 for p in P[z] if p[0]) or 1
            qt = -(-len(L) * sum(1 for p in q if p[0]) // tot)
            novo[i] = antes + [letra(*x) for x in L[:qt]] + depois
    # bloco de quadros
    nv = [4 * len(q) for q in novo]
    tab, ov = 4 + 24 * nf, 4 + 24 * nf
    oi = ov + 20 * sum(nv)
    cab = [struct.pack("<I", nf)]
    for i, n in enumerate(nv):
        p = 4 + 24 * i
        cab.append(struct.pack("<6I", 24, 0, ov - p, oi - p, n, n * 6 // 4))
        ov += 20 * n; oi += 3 * n
    ind = [struct.pack("<6H", *(k + x for x in (0, 1, 2, 0, 2, 3))) for n in nv for k in range(0, n, 4)]
    bloco = b"".join(cab + [v for q in novo for v in q] + ind)
    tam = W * H2 * 4
    c = bytearray(d[:w[5]])
    for o, v in ((0x04, tam), (0x10, H2), (0x18, len(bloco)), (0x1C, w[5] + 2 * tam),
                 (0x2C, tam), (0x34, w[5] + tam)):
        struct.pack_into("<I", c, o, v)
    return bytes(c) + img[0].tobytes() + img[1].tobytes() + bloco


def montar():
    T = [t for t in json.load(open(TEXTOS)) if t["pt"]]
    shutil.rmtree(BUILD, ignore_errors=True)
    os.makedirs(BUILD)
    G = collections.defaultdict(list)
    for t in T:
        G[t["id"][:8]].append(t)
    B = banco()
    for n8, itens in G.items():
        cam = arq(n8)
        if n8 in FALAS:
            novo, tipo = montar_osb(n8, itens, B), "osb"
        else:
            tr = {int(t["id"][9:], 16): t["pt"].encode() for t in itens}
            regs = inti.ler_ttb(inti.abrir(open(cam, "rb").read(), "ttb"))
            novo, tipo = inti.montar_ttb([(h, e, r, o, tr.get(h, x)) for h, e, r, o, x in regs]), "ttb"
        fora = inti.fechar(novo, tipo)
        assert inti.abrir(fora, tipo) == novo
        open(os.path.join(BUILD, os.path.basename(cam)), "wb").write(fora)
    import cotm_imagens
    cotm_imagens.montar(arq, BUILD)
    json.dump({t["id"]: {k: t[k] for k in ("pt", "alinhar", "max") if k in t} for t in T},
              open(PT, "w"), ensure_ascii=False, indent=1)
    print(len(G), "arquivos montados,", len(T), "textos")


def conferir():
    T = json.load(open(TEXTOS))
    B = banco()
    er = []
    for t in T:
        en, pt = t["en"], t["pt"]
        if not pt:
            er.append((t["id"], "sem traducao", en[:40])); continue
        if collections.Counter(MARCA.findall(en)) != collections.Counter(MARCA.findall(pt)):
            er.append((t["id"], "marcas diferentes", pt[:60]))
        a, b = en.split("\n"), pt.split("\n")
        lim = max(len(re.sub("[{}]", "", l)) for l in a)
        if "geo" in t:
            fam = FALAS[t["id"][:8]]
            if len(b) > len(a):
                er.append((t["id"], f"{len(b)} linhas, cabem {len(a)}", pt[:40]))
            for c in set(re.sub(r"[{}\s]", "", pt)):
                try: desenho(B, fam, c)
                except KeyError as e: er.append((t["id"], str(e), pt[:40]))
            lim = t.get("max") or {"48fb4636": 48, "eb9e8a78": 48, "3e73c006": 48}.get(t["id"][:8]) \
                or (43 if t["id"][:8] in DIGITA else max(lim, 45) if t["id"][:8] == "cf733726" else 30 if fam == "D" else lim + 4)
        else:
            lim = max(lim, 44) if len(a) > 1 else round(lim * 1.25) + 4
            if len(b) > len(a) + 1:
                er.append((t["id"], f"{len(b)} linhas, original {len(a)}", pt[:40]))
        for l in b:
            if len(re.sub("[{}]", "", l)) > lim:
                er.append((t["id"], f"linha com {len(l)} (limite {lim})", l))
    falta = [e for e in er if e[1] == "sem traducao"]
    for e in [e for e in er if e not in falta] + falta[:10]:
        print(*map(repr, e[1:]), e[0], sep=" | ")
    print(len(T), "textos,", len(er), "avisos")
    return er


def previa():
    from PIL import Image, ImageDraw
    for n8 in FALAS:
        try: d = inti.abrir(open(arq(n8, BUILD), "rb").read(), "osb")
        except StopIteration: continue
        W, H, b = inti.imagem(d)
        A = np.frombuffer(b, np.uint8).reshape(H, W, 4)
        Q = inti.ler_quadros(d)
        ids = {int(t["id"].split("-")[1]) for t in json.load(open(TEXTOS)) if t["id"].startswith(n8) and t["pt"]}
        ims = []
        for i in sorted(ids):
            q = Q[i]
            mx, my = min(r[0] for r in q), max(r[1] for r in q)
            im = Image.new("RGBA", (int(max(r[2] for r in q) - mx), int(my - min(r[3] for r in q))), (20, 20, 45, 255))
            for x0, y0, x1, y1, u0, v0, u1, v1 in q:
                s = A[round(min(v0, v1)):round(max(v0, v1)), round(min(u0, u1)):round(max(u0, u1))][..., [2, 1, 0, 3]]
                if s.size:
                    s = Image.fromarray(s.copy(), "RGBA")
                    im.alpha_composite(s, (max(0, int(x0 - mx)), max(0, int(my - y0)))) if x0 - mx + s.width <= im.width and my - y0 + s.height <= im.height else im.paste(s, (int(x0 - mx), int(my - y0)), s)
            ims.append((i, im))
        w = max(i.width for _, i in ims) + 10
        cols = max(1, 960 // w)
        rows = [ims[k:k + cols] for k in range(0, len(ims), cols)]
        S = Image.new("RGB", (w * cols, sum(max(i.height for _, i in r) + 14 for r in rows)), (70, 70, 70))
        D, y = ImageDraw.Draw(S), 0
        for r in rows:
            for k, (i, im) in enumerate(r):
                D.text((k * w, y), str(i), fill=(255, 255, 0)); S.paste(im, (k * w, y + 12), im)
            y += max(i.height for _, i in r) + 14
        S.save(os.path.join(J, "imagens", f"previa_{n8}.png"))
        print(n8, len(ims), S.size)


def _copiar(origem):
    dest = os.path.join(JOGO, "Data")
    for n in sorted(os.listdir(BUILD)):
        o = open(os.path.join(ORIG, n), "rb").read()
        a = open(os.path.join(dest, n), "rb").read()
        assert hashlib.md5(o).digest() == hashlib.md5(open(os.path.join(ORIG, n), "rb").read()).digest()
        shutil.copyfile(os.path.join(origem, n), os.path.join(dest, n))
    print(len(os.listdir(BUILD)), "arquivos copiados para", dest)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"exportar": exportar, "montar": montar, "conferir": conferir, "previa": previa,
     "instalar": lambda: _copiar(BUILD), "restaurar": lambda: _copiar(ORIG)}.get(cmd, lambda: print(__doc__))()
