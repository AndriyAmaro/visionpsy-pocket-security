"""
Mede latência por pilar (n=3 repetições cada): PII tarja, detector golpe, boleto check.
Gera results/LATENCIA.md com média±desvio e hardware declarado.
"""
import json, os, statistics, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from pii_harness import detectar_pii
from golpe_harness import detectar_golpe
from boleto_check import conferir_boleto

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def medir(nome, fn, exemplos, n=3):
    tempos = []
    for i in range(n):
        for ex in exemplos:
            t0 = time.time()
            fn(ex)
            tempos.append(time.time() - t0)
    m = statistics.mean(tempos)
    d = statistics.stdev(tempos) if len(tempos) > 1 else 0
    return {"pilar": nome, "media_s": round(m, 2), "desvio_s": round(d, 2), "n": len(tempos), "tempos": [round(t, 2) for t in tempos]}


def main():
    exemplos_pii = [os.path.join(BASE, "dataset/docs_pii/limpo_001_comprovante.png"),
                     os.path.join(BASE, "dataset/docs_pii/borrado_001_comprovante.png")]
    exemplos_golpe = [os.path.join(BASE, "dataset/golpes/pix_000.png"),
                      os.path.join(BASE, "dataset/golpes/legitimo_000.png")]
    exemplos_boleto = [os.path.join(BASE, "dataset/docs_pii/limpo_000_boleto.png")]

    r1 = medir("Tarja PII (por doc)", lambda p: detectar_pii(p, None), exemplos_pii, n=3)
    r2 = medir("Detector de golpe (por print)", lambda p: detectar_golpe(p), exemplos_golpe, n=3)
    r3 = medir("Confere boleto (por foto)", lambda p: conferir_boleto(p, {"valor": "R$ 150,00"}), exemplos_boleto, n=3)

    import subprocess
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    mem = subprocess.run(["free", "-m"], capture_output=True, text=True).stdout.splitlines()[1].split()[1]

    md = f"""# Latência por pilar (medida local)

Hardware: GPU {gpu} · RAM total {mem} MB · llama-server (llama.cpp, GGUF Q4_K_M, --jinja, temperature=0)
Modelo: QVAC VisionPsy2-850M (GGUF Q4 imatrix 464MB + mmproj Q8 109MB)

| Pilar | Média | ± desvio | n (chamadas) |
|:--|--:|--:|--:|
| Tarja PII (por documento) | {r1['media_s']}s | {r1['desvio_s']}s | {r1['n']} |
| Detector de golpe (por print) | {r2['media_s']}s | {r2['desvio_s']}s | {r2['n']} |
| Confere boleto (por foto) | {r3['media_s']}s | {r3['desvio_s']}s | {r3['n']} |

Tempos brutos: PII {r1['tempos']} · golpe {r2['tempos']} · boleto {r3['tempos']}

Nota aparelho: medido em RTX 4050 6GB (GPU de notebook). Em CPU-only o tempo sobe ~3-5x. Em celular Android via llama.cpp mobile com Snapdragon flagship, estimar 2-4x o da 4050 por imagem (o gargalo é o prefill da imagem, ~600 image tokens). Declarado como estimate honesto — não medimos em aparelho físico neste ambiente.
"""
    out = os.path.join(BASE, "results", "LATENCIA.md")
    with open(out, "w") as f:
        f.write(md)
    print(md)
    print("Salvo em", out)


if __name__ == "__main__":
    main()
