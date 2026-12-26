"""Imagens com texto desenhado de Curse of the Moon, refeitas em portugues.

Chamado por `cotm.py montar`. Sempre parte do original; nada e editado a mao.
"""
import os
import struct
import numpy as np
from motores import inti

# ---------------------------------------------------------------- creditos (letra 8x8)
CARGOS = {
    "DIRECTOR": "DIREÇÃO", "SCENARIO SUPERVISOR": "SUPERVISÃO DE ROTEIRO", "PLANNER": "PLANEJAMENTO",
    "LEAD CHARACTER GRAPHICS": "LÍDER DE PERSONAGENS", "CHARACTER GRAPHICS": "ARTE DE PERSONAGENS",
    "LEAD BACKGROUND GRAPHICS": "LÍDER DE CENÁRIOS", "BACKGROUND GRAPHICS": "ARTE DE CENÁRIOS",
    "LEAD UI GRAPHICS": "LÍDER DE INTERFACE", "UI GRAPHICS": "ARTE DE INTERFACE",
    "LEAD PROGRAMMER": "LÍDER DE PROGRAMAÇÃO", "PROGRAMMER": "PROGRAMAÇÃO",
    "SOUND DESIGNER": "DESIGN DE SOM", "SOUND ENGINEER": "ENGENHARIA DE SOM",
    "ASSISTANT ENGINEER": "ASSISTÊNCIA DE SOM", "SOUND EFFECTS": "EFEITOS SONOROS", "MUSIC": "MÚSICA",
    "SOUND PRODUCER": "PRODUÇÃO DE SOM", "LOCALIZATION DIRECTOR": "DIREÇÃO DE LOCALIZAÇÃO",
    "ENGLISH LOCALIZATION": "LOCALIZAÇÃO EM INGLÊS", "E-MANUAL LOCALIZATION": "LOCALIZAÇÃO DO MANUAL",
    "QC": "CONTROLE DE QUALIDADE", "CHARACTER ILLUSTRATOR": "DESENHO DE PERSONAGENS",
    "LOGO DESIGNER": "DESIGN DO LOGO", "PR": "RELAÇÕES PÚBLICAS", "SPECIAL THANKS": "AGRADECIMENTOS",
    "PRODUCER": "PRODUÇÃO", "PRODUCTION/OORIGINAL WORKS": "PRODUÇÃO/OBRA ORIGINAL",
    "ALL INTI STAFF": "TODA A EQUIPE INTI", "Thank you for playing!!": "Obrigado por jogar!!"}
CENTRO = ("PRODUCTION/OORIGINAL WORKS", "Thank you for playing!!")

# ---------------------------------------------------------------- letras goticas 24x24
# '#' corpo, 'x' sombra, 'a' contorno. Linhas "E5" = copia a linha 5 da letra E original.
PE = ["   a###xaaa", "  a#####aa#a", " a##x#######xa", "a##xax#####xa", " a##aaxxxxxa", "  aa  aaaaa"]
RETO = "   a###xa"
GOTICAS = {
    "F": [f"E{i}" for i in range(15)] + ["   a###xa    a"] + [RETO] * 2 + PE,
    "P": [f"R{i}" for i in range(11)] + ["axa####xa##xaa", " aax###xaxaa", "   a###xaa"] + [RETO] * 4 + PE,
    "D": [f"R{i}" for i in range(6)] + [("R", "O", i) for i in range(6, 18)] + [
        "   a###xa         a##xa", "  a######aa      a##xa", " a##########aaaaa##xa", "a##xa############xa",
        "a#xa aaa#######xaa", " aa     aaaaaaaa"],
    "B": [f"R{i}" for i in range(14)] + ["   a###xa      a###xa"] * 5 + [
        "  a######aa    a##xa", " a##########aaa##xa", "a##xa##########xa", "a#xa aaa#####xaa", " aa     aaaaaa"],
    "J": ["  " + l for l in [
        "       aa", "      a##aaa", "     a#x####aaa  a", "     axax######aa#a", "      a a########xa",
        "        a###x###xa", "        a###xx#xa", "        a###xa#xa", "        a###xa#xa", "        a###xa#xa",
        "     a  a###xa#xa", "    axa a###xa#xa", "   a#xa a###xa#xa", "  a##xa a###xa#xa", " a###xa a###xa#xa",
        " a###xa a###xa#xa", " a####xaa###xa#xa", "  a####aa##xa##xa", "   a####a#xa##xa", "    a####aa##xa",
        "     a######xa", "      a####xa", "       aaaaa", ""]],
}
AGUDO = ["              aaaa", "             a###a", "            a###xa", "           a##xxa", "          a##xaa", "          aaaa"]
LUGAR = {"G": (0, -100), "A": (0, -76), "M": (0, -52), "E": (0, -28), "O": (0, 4), "R": (0, 76),
         "N": (4, -144), "I": (4, 72), "S": (4, 144), "!": (4, 168)}
PALAVRA = {0: "FIM DE JOGO", 2: "FIM DE JOGO", 3: "FIM DE JOGO", 4: "PARABÉNS!", 6: "PARABÉNS!", 7: "PARABÉNS!"}

# ---------------------------------------------------------------- letra 6x7 (dobrada na tela de agradecimento)
L6 = {"O": ".####. ##..## ##..## ##..## ##..## ##..## .####.", "B": "#####. ##..## ##..## #####. ##..## ##..## #####.",
      "R": "#####. ##..## ##..## #####. ##..## ##..## ##..##", "I": "..##.. ..##.. ..##.. ..##.. ..##.. ..##.. ..##..",
      "G": ".####. ##..## ##.... ##.### ##..## ##..## .####.", "A": ".####. ##..## ##..## ###### ##..## ##..## ##..##",
      "D": "####.. ##.##. ##..## ##..## ##..## ##.##. ####..", "P": "#####. ##..## ##..## #####. ##.... ##.... ##....",
      "J": "....## ....## ....## ....## ##..## ##..## .####.", "!": "..##.. ..##.. ..##.. ..##.. ..##.. ...... ..##.."}
SELO = {"Z": "####### ....### ...###. ..###.. .###... ###.... #######", "E": "####### ##..... ##..... ######. ##..... ##..... #######",
        "R": "######. ##...## ##...## ######. ##...## ##...## ##...##", "A": ".#####. ##...## ##...## ####### ##...## ##...## ##...##",
        "D": "######. ##...## ##...## ##...## ##...## ##...## ######.", "O": ".#####. ##...## ##...## ##...## ##...## ##...## .#####."}


def _folha(d, qual=0x14):
    W, H, b = inti.imagem(d, qual)
    return np.frombuffer(b, np.uint8).reshape(H, W, 4)


def _crus(d):
    f = struct.unpack_from("<I", d, 0x1C)[0]
    r = []
    for i, q in enumerate(inti.ler_quadros(d)):
        p = f + 4 + 24 * i
        pv = p + struct.unpack_from("<I", d, p + 8)[0]
        r.append([d[pv + 80 * k:pv + 80 * k + 80] for k in range(len(q))])
    return r


def refazer(d, mudar):
    """mudar(quadro, pecas) -> lista de pecas: bytes = original; (x, y_topo, bitmap BGRA) = nova. None = nao muda."""
    w = struct.unpack_from("<14I", d)
    W, H, nf = w[3], w[4], w[9]
    crus = _crus(d)
    quadros = [mudar(i, q, crus[i]) or crus[i] for i, q in enumerate(inti.ler_quadros(d))]
    lugar, x, y, alt = {}, 1, H + 1, 0
    for q in quadros:
        for p in q:
            if isinstance(p, tuple) and p[2].tobytes() + bytes(p[2].shape) not in lugar:
                h, l = p[2].shape[:2]
                if x + l + 1 > W:
                    x, y, alt = 1, y + alt + 2, 0
                lugar[p[2].tobytes() + bytes(p[2].shape)] = x, y, p[2]
                x += l + 2; alt = max(alt, h)
    H2 = H
    while H2 < y + alt + 1:
        H2 *= 2
    im = np.zeros((2, H2, W, 4), np.uint8)
    im[0, :H], im[1, :H] = _folha(d), _folha(d, 0x34)
    for x, y, b in lugar.values():
        h, l = b.shape[:2]
        im[0, y:y + h, x:x + l] = b
        im[1, y:y + h, x:x + l][b[..., 3] > 0] = (0, 128, 128, 255)

    def peca(p):
        if not isinstance(p, tuple):
            f = list(struct.unpack("<20f", p))
            for k in range(4, 20, 5):
                f[k] *= H / H2
            return struct.pack("<20f", *f)
        x, t, b = p
        u, v, _ = lugar[b.tobytes() + bytes(b.shape)]
        h, l = b.shape[:2]
        u0, u1, v0, v1 = u / W, (u + l) / W, v / H2, (v + h) / H2
        return struct.pack("<20f", x, t - h, 0, u0, v1, x, t, 0, u0, v0, x + l, t, 0, u1, v0, x + l, t - h, 0, u1, v1)
    novo = [[peca(p) for p in q] for q in quadros]
    nv = [4 * len(q) for q in novo]
    ov = 4 + 24 * nf
    oi = ov + 20 * sum(nv)
    cab = [struct.pack("<I", nf)]
    for i, n in enumerate(nv):
        p = 4 + 24 * i
        cab.append(struct.pack("<6I", 24, 0, ov - p, oi - p, n, n * 6 // 4))
        ov += 20 * n; oi += 3 * n
    ind = [struct.pack("<6H", *(k + z for z in (0, 1, 2, 0, 2, 3))) for n in nv for k in range(0, n, 4)]
    bloco = b"".join(cab + [v for q in novo for v in q] + ind)
    tam = W * H2 * 4
    c = bytearray(d[:w[5]])
    for o, v in ((4, tam), (0x10, H2), (0x18, len(bloco)), (0x1C, w[5] + 2 * tam), (0x2C, tam), (0x34, w[5] + tam)):
        struct.pack_into("<I", c, o, v)
    return bytes(c) + im[0].tobytes() + im[1].tobytes() + bloco


def creditos(d):
    import cotm
    B, P, cor = cotm.banco(), cotm.pecas(d), cotm.COR(d)
    vistos = set()

    def mudar(i, q, crus):
        linhas, sai = {}, []
        for k, (c, lar, x, y, _) in enumerate(P[i]):
            linhas.setdefault((y, lar), []).append((x, c, k))
        for (y, lar), l in linhas.items():
            l.sort(key=lambda t: t[0])
            s, px = "", l[0][0]
            for x, c, _ in l:
                s += " " * round((x - px) / 8) + (c or "?"); px = x + 8
            pt = CARGOS.get(s.strip())
            if pt is None:
                assert not lar, s
                sai += [crus[k] for *_, k in l]; continue
            vistos.add(s.strip())
            x = l[0][0]
            if s.strip() in CENTRO:
                x = round((l[0][0] + l[-1][0] + 8) / 2 - len(pt) * 4)
            for c in pt:
                if c != " ":
                    b = np.zeros((14, 8, 4), np.uint8)
                    b[cotm.desenho(B, "D", c)] = (*(cor if lar else (255, 255, 255)), 255)
                    sai.append((x, y + 4, b))
                x += 8
        return sai
    r = refazer(d, mudar)
    assert vistos == set(CARGOS), set(CARGOS) - vistos
    return r


def fim_de_jogo(d):
    A, Q = _folha(d), inti.ler_quadros(d)
    cel = lambda f, x: next(A[round(q[5]):round(q[7]), round(q[4]):round(q[6])] for q in Q[f] if round(q[0]) == x)
    tipo = lambda g: ["".join(" " if v[3] == 0 else "#" if v[1] >= 100 else "x" if v[:3].max() == 0 else "a" for v in l) for l in g]
    molde = {c: tipo(cel(*LUGAR[c])) for c in "ERO"}

    def letra(c, f):
        base = 0 if f < 4 else 4
        if c in LUGAR:       # letra que ja existe, na cor deste quadro
            f0, x = LUGAR[c]
            x = x if f0 == base else {"A": -72, "R": -96, "O": -168, "G": -120}.get(c) if base else {}.get(c)
            if x is not None:
                return cel(f, x)
        cor = {}
        for t, v in zip("".join(tipo(cel(base, -100 if not base else -120))), cel(f, -100 if not base else -120).reshape(-1, 4)):
            cor.setdefault(t, {}).setdefault(tuple(map(int, v)), 0)
            cor[t][tuple(map(int, v))] += 1
        cor = {t: max(v, key=v.get) for t, v in cor.items()}
        if c in LUGAR or c == "É":
            L = tipo(cel(*LUGAR["E" if c == "É" else c]))
            L = (AGUDO if c == "É" else []) + L
        else:
            L = [molde[l[0]][int(l[1:])] if isinstance(l, str) and l[:1] in "ERO" and l[1:].isdigit() else
                 molde[l[0]][l[2]][:9] + " " * 8 + molde[l[1]][l[2]][17:] if isinstance(l, tuple) else l for l in GOTICAS[c]]
        b = np.zeros((len(L), 24, 4), np.uint8)
        for y, l in enumerate(L):
            for x, t in enumerate(l[:24]):
                if t != " ":
                    b[y, x] = cor[t]
        return b

    def mudar(i, q, crus):
        if i not in PALAVRA:
            return None
        s = PALAVRA[i]
        x = -sum(14 if c == " " else 24 for c in s) // 2
        sai = []
        for c in s:
            if c != " ":
                b = letra(c, i).copy()
                sai.append((x, 12 + b.shape[0] - 24, b))
            x += 14 if c == " " else 24
        return sai
    return refazer(d, mudar)


def selo(d):
    A = _folha(d)
    cont, bege, branco = (57, 154, 255, 255), (165, 231, 255, 255), (255, 255, 255, 255)
    s = "ZERADO"
    n = 8 * len(s) + 1
    m = np.zeros((11, n), bool)
    for k, c in enumerate(s):
        m[2:9, 1 + 8 * k:8 + 8 * k] = [[v == "#" for v in l] for l in SELO[c].split()]
    p = np.pad(m, 1)
    viz = np.zeros_like(m)
    for a in (0, 1, 2):
        for b in (0, 1, 2):
            viz |= p[a:a + 11, b:b + n]
    g = np.zeros((11, n, 4), np.uint8)
    g[viz] = cont
    for x in range(n):
        g[m[:, x], x] = bege if x < 9 or x > n - 10 else branco
    # no original o texto vai da linha 1 a 9 da peca, que comeca em y = 4
    # e termina em x = 21: na ficha do save ele fica colado na borda direita
    return refazer(d, lambda i, q, c: [(21 - n, 4, g)])


def obrigado(d):
    A = _folha(d).copy()
    m1, m2 = slice(1, 113), slice(115, 227)
    T = np.concatenate([A[m1, 1:201], A[m2, 1:201]], 1)
    falta = T[..., :3].min(2) == 255
    preto, verm = np.array([0, 0, 0, 255], np.uint8), np.array([0, 8, 123, 255], np.uint8)
    # refaz o logo atras das letras: liga cada ponto as bordas conhecidas, no sentido em que as duas concordam
    H, W = falta.shape
    acha = [(0, 1), (1, 0), (1, 1), (1, -1), (2, 1), (2, -1), (1, 2), (1, -2)]
    novo = T.copy()
    eh = (T[..., 2] >= 100) & ~falta
    for y, x in zip(*np.nonzero(falta)):
        voto = [0.0, 0.0]
        for dy, dx in acha:
            v = []
            for s in (1, -1):
                k = 1
                while 0 <= y + s * k * dy < H and 0 <= x + s * k * dx < W and falta[y + s * k * dy, x + s * k * dx]:
                    k += 1
                yy, xx = y + s * k * dy, x + s * k * dx
                if 0 <= yy < H and 0 <= xx < W:
                    v.append((bool(eh[yy, xx]), k * (dy * dy + dx * dx) ** .5))
            if len(v) == 2 and v[0][0] == v[1][0]:
                voto[v[0][0]] += (2.2 if v[0][0] else 1) / (v[0][1] + v[1][1]) ** 2
        novo[y, x] = verm if voto[1] > voto[0] else preto
    s = "OBRIGADO POR JOGAR!"
    x = (W - (16 * len(s) - 4)) // 2
    for c in s:
        if c != " ":
            g = np.array([[v == "#" for v in l] for l in L6[c].split()]).repeat(2, 0).repeat(2, 1)
            novo[50:64, x:x + 12][g] = 255
        x += 16
    A[m1, 1:201], A[m2, 1:201] = novo[:, :200], novo[:, 200:]
    w = struct.unpack_from("<14I", d)
    return d[:w[5]] + A.tobytes() + d[w[5] + A.size:]


IMAGENS = {"4af75fe9": creditos, "0bae3817": fim_de_jogo, "be2e9161": selo, "72d1fc21": obrigado}


def montar(arq, destino):
    for n8, f in IMAGENS.items():
        cam = arq(n8)
        novo = f(inti.abrir(open(cam, "rb").read(), "osb"))
        fora = inti.fechar(novo, "osb")
        assert inti.abrir(fora, "osb") == novo
        open(os.path.join(destino, os.path.basename(cam)), "wb").write(fora)
    print(len(IMAGENS), "imagens refeitas")
