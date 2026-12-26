"""Decifra a pasta Data. Uso: extrair_inti.py PASTA_DATA PASTA_SAIDA"""
import collections, json, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motores import inti


def um(a):
    ent, sai, nome = a
    b = open(os.path.join(ent, nome), "rb").read()
    t = inti.identificar(b)
    if not t:
        return nome, "?", len(b), None
    try:
        d = inti.abrir(b, t)
    except Exception as e:
        return nome, "?", len(b), f"{t}: {e}"
    open(os.path.join(sai, f"{nome}.{t}"), "wb").write(d)
    return nome, t, len(d), None


if __name__ == "__main__":
    ent, sai = sys.argv[1:3]
    os.makedirs(sai, exist_ok=True)
    with ProcessPoolExecutor(12) as ex:
        r = list(ex.map(um, [(ent, sai, n) for n in sorted(os.listdir(ent))]))
    json.dump(r, open(os.path.join(sai, "indice.json"), "w"), indent=0)
    print(collections.Counter(x[1] for x in r))
    print([x for x in r if x[3]])
