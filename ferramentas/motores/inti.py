"""Motor "Ice" da Inti Creates (Bloodstained: Curse of the Moon).

Cifra e chaves documentadas por xttl (forum ZenHax/XeNTaX, 2021). Implementacao propria.
Arquivo no disco = cifra( u32 tamanho + zlib(dados) ), ou cifra(dados) nos tipos sem compressao.
Nome no disco = MD5 do nome original.
"""
import struct
import zlib

M64 = (1 << 64) - 1
# tipo: (senha, comprimido)
TIPOS = {
    "ttb": ("txt20170401", True),   # textos
    "bfb": ("bft90210", True),      # fontes
    "osb": ("obj90210", True),      # sprites
    "scb": ("scroll90210", True),   # cenarios
    "stb": ("set90210", False),     # montagem de fase
    "snd": ("snd90210", False),     # indice de som
}


def chave(senha):
    k = 0xA1B34F58CAD705B2
    for c in senha.encode():
        k = (k + c) * 141 & M64
    return k


def decifrar(dados, k):
    s = bytearray(len(dados))
    for i, c in enumerate(dados):
        s[i] = c ^ (k >> (i & 31) & 255)
        k = (k + c) * 141 & M64
    return bytes(s)


def cifrar(dados, k):
    s = bytearray(len(dados))
    for i, p in enumerate(dados):
        c = p ^ (k >> (i & 31) & 255)
        s[i] = c
        k = (k + c) * 141 & M64
    return bytes(s)


def identificar(bruto):
    """Devolve o tipo comprimido cuja chave revela um cabecalho zlib valido, ou None."""
    for tipo, (senha, comp) in TIPOS.items():
        if comp:
            c = decifrar(bruto[:6], chave(senha))
            if c[4] == 0x78 and (c[4] << 8 | c[5]) % 31 == 0:
                return tipo
    return None


def abrir(bruto, tipo):
    senha, comp = TIPOS[tipo]
    d = decifrar(bruto, chave(senha))
    if not comp:
        return d
    # Alguns arquivos tem preenchimento depois do fluxo zlib: decompressobj ignora a sobra.
    o = zlib.decompressobj()
    r = o.decompress(d[4:]) + o.flush()
    tam = struct.unpack_from("<I", d)[0]
    if len(r) != tam:
        raise ValueError(f"tamanho {len(r)} != cabecalho {tam}")
    return r


def fechar(dados, tipo):
    senha, comp = TIPOS[tipo]
    if comp:
        dados = struct.pack("<I", len(dados)) + zlib.compress(dados, 9)
    return cifrar(dados, chave(senha))


def ler_ttb(d):
    """TTB = arvore binaria de busca: registros (hash, filho_esq, filho_dir, offset do texto).

    Devolve [(hash, esq, dir, ordem, texto)], onde ordem = posicao do texto no arquivo.
    """
    if struct.unpack_from("<II", d) != (8, 16):
        raise ValueError("cabecalho TTB inesperado")
    regs, p, fim = [], 8, len(d)
    while p < fim:
        r = struct.unpack_from("<4I", d, p)
        fim = min(fim, r[3])
        regs.append(r)
        p += 16
    if p != fim:
        raise ValueError("tabela TTB desalinhada")
    ordem = {o: n for n, o in enumerate(sorted({r[3] for r in regs}))}
    return [(h, e, r, ordem[o], d[o:d.index(0, o)]) for h, e, r, o in regs]


def montar_ttb(regs):
    textos = {}
    for *_, n, t in regs:
        if b"\0" in t:
            raise ValueError("texto com byte zero")
        if textos.setdefault(n, t) != t:
            raise ValueError(f"registros que dividem o texto {n} divergem")
    pos, corpo, off = {}, [], 8 + 16 * len(regs)
    for n in sorted(textos):
        pos[n] = off
        corpo.append(textos[n] + b"\0")
        off += len(textos[n]) + 1
    tab = [struct.pack("<II", 8, 16)]
    tab += [struct.pack("<4I", h, e, r, pos[n]) for h, e, r, n, _ in regs]
    return b"".join(tab + corpo)


# ---------------------------------------------------------------- OSB (sprites)
# 0x00 u32 0x38 | 0x04 bytes da imagem | 0x0C largura | 0x10 altura | 0x14 offset imagem A
# 0x18 tamanho do bloco de quadros | 0x1C offset dos quadros | 0x20 n. animacoes
# 0x24 n. quadros | 0x28 tabela por quadro | 0x34 offset imagem B
# Bloco de quadros: u32 n; n x {24, 0, ptr_vertices, ptr_indices, n_vert, n_ind}
# Ponteiro = posicao do proprio inicio do registro + valor. Vertice = 5 floats: x, y, z, u, v.
def ler_quadros(d):
    """[[(x0, y0, x1, y1, u0, v0, u1, v1)]] em pixels, um retangulo por peca."""
    w = struct.unpack_from("<14I", d)
    W, H, f = w[3], w[4], w[7]
    r = []
    for i in range(struct.unpack_from("<I", d, f)[0]):
        p = f + 4 + 24 * i
        _, _, pv, _, nv, _ = struct.unpack_from("<6I", d, p)
        v = [struct.unpack_from("<5f", d, p + pv + 20 * k) for k in range(nv)]
        # vertices de cada peca: 0 = baixo-esq, 1 = cima-esq, 2 = cima-dir, 3 = baixo-dir (y cresce para cima)
        r.append([(v[k + 1][0], v[k + 1][1], v[k + 3][0], v[k + 3][1],
                   v[k + 1][3] * W, v[k + 1][4] * H, v[k + 3][3] * W, v[k + 3][4] * H)
                  for k in range(0, nv, 4)])
    return r


def imagem(d, qual=0x14):
    """(largura, altura, bytes BGRA)"""
    W, H = struct.unpack_from("<2I", d, 0x0C)
    o = struct.unpack_from("<I", d, qual)[0]
    return W, H, d[o:o + W * H * 4]
