"""
Harness PII v2 — OCR-guided (Tesseract) + VLM (VisionPsy2).

Por que mudou: o bbox do VLM 850M é grosseiro demais para tarja cirúrgica.
Agora: VLM lê e lista os TEXTOS PII (sem bbox) → Tesseract (OCR) acha cada texto
na imagem com bbox preciso → regex BR valida → tarja nos bboxes do OCR.

Pipeline (truques garimpados):
  1. Pré-process: perspective crop → CLAHE → bg removal
  2. VLM na vista global + tiles: "liste os textos PII" (só texto, sem coord)
  3. Tesseract image_to_data: todas palavras + bboxes
  4. Casar PII do VLM/regex com palavras do OCR (match por texto normalizado)
  5. Propagação: mesma string em outro lugar do doc = mesmo PII
  6. Tarja retângulo preto sólido nos bboxes
  7. Re-encode sem EXIF
"""
import json
import os
import re
import subprocess
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from preprocess import preprocessar, tiling, vista_global
from validadores import encontrar_pii_regex
from vlm_client import chat, extrair_json

TESSDATA = os.path.expanduser("~/.local/share/tessdata_full")


def ocr_palavras(img: np.ndarray) -> list[dict]:
    """Tesseract image_to_data: retorna lista de {texto, x, y, w, h, conf}."""
    if len(img.shape) == 3:
        img_g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        img_g = img
    # salva temporário
    tmp = "/tmp/ocr_input.png"
    cv2.imwrite(tmp, img_g)
    env = dict(os.environ, TESSDATA_PREFIX=TESSDATA)
    r = subprocess.run(
        ["tesseract", tmp, "stdout", "-l", "por+eng", "--psm", "6", "tsv"],
        capture_output=True, text=True, env=env,
    )
    palavras = []
    for linha in r.stdout.splitlines()[1:]:
        partes = linha.split("\t")
        if len(partes) < 12:
            continue
        conf = float(partes[10])
        texto = partes[11].strip()
        if texto and conf > 30:
            palavras.append({
                "texto": texto,
                "x": int(partes[6]), "y": int(partes[7]),
                "w": int(partes[8]), "h": int(partes[9]),
                "conf": conf,
            })
    return palavras


def normalizar(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _tokens(s: str) -> set:
    return {t for t in re.split(r"[^a-z0-9]+", s.lower()) if len(t) >= 2}


def achar_bbox_ocr(palavras: list[dict], texto_pii: str) -> list[list] | None:
    """Procura o texto PII nas palavras do OCR. Retorna bboxes [x,y,w,h].
    Match por substring OU por Jaccard de tokens >= 0.5 na mesma linha."""
    alvo = normalizar(texto_pii)
    if not alvo or len(alvo) < 3:
        return None
    alvo_tokens = _tokens(texto_pii)
    n = len(palavras)
    for i in range(n):
        acumulado = ""
        j = i
        while j < n and len(acumulado) < len(alvo) + 15:
            acumulado += normalizar(palavras[j]["texto"])
            # match exato por substring
            if alvo in acumulado:
                x0, y0 = palavras[i]["x"], palavras[i]["y"]
                x1 = palavras[j]["x"] + palavras[j]["w"]
                y1 = palavras[j]["y"] + palavras[j]["h"]
                return [[x0, y0, x1 - x0, y1 - y0]]
            # match por tokens (Jaccard) — VLM juntou, OCR separou
            if alvo_tokens:
                janela_tokens = _tokens(" ".join(p["texto"] for p in palavras[i:j + 1]))
                inter = len(alvo_tokens & janela_tokens)
                union = len(alvo_tokens | janela_tokens)
                if union > 0 and inter / union >= 0.5 and inter >= 2:
                    x0, y0 = palavras[i]["x"], palavras[i]["y"]
                    x1 = palavras[j]["x"] + palavras[j]["w"]
                    y1 = palavras[j]["y"] + palavras[j]["h"]
                    return [[x0, y0, x1 - x0, y1 - y0]]
            j += 1
            if j < n and abs(palavras[j]["y"] - palavras[i]["y"]) > 20:
                break
    return None


PROMPT_PII_TEXTO = """Você está vendo uma foto de documento brasileiro. Liste TODOS os dados pessoais sensíveis (PII) que conseguir ler:
nome completo, CPF, CNPJ, RG, endereço, telefone, email, conta bancária, chave PIX, placa, número de documento, data de nascimento.

Exemplos do que é PII:
- CPF: 123.456.789-09 → {"tipo":"cpf","texto":"123.456.789-09"}
- Nome: João da Silva → {"tipo":"nome","texto":"João da Silva"}
- Endereço: Av. Paulista, 1000 - São Paulo/SP → {"tipo":"endereco","texto":"Av. Paulista, 1000 - São Paulo/SP"}

Regras duras:
- Transcreva SOMENTE o legível. Se ilegível, escreva ILLEGIBLE — nunca chute, nunca complete padrão.
- NÃO invente coordenadas. Só o texto.
- Responda APENAS em JSON válido, sem texto fora:
{"pii": [{"tipo": "cpf|cnpj|nome|endereco|telefone|email|conta|pix|placa|rg|data|outro", "texto": "texto exato lido"}]}
Se não houver, {"pii": []}.
"""


def vlm_voto_majoritario(img_path: str, prompt: str, n_samples: int = 3, max_tokens: int = 600) -> tuple[list, list]:
    """
    Self-consistency: n samples com temperatura 0.3, voto majoritário por texto normalizado.
    Early stopping: se os primeiros 3 já concordam 3/3, para.
    Retorna (lista_consenso, todas_respostas).
    """
    respostas = []
    for i in range(n_samples):
        r = chat(img_path, prompt, max_tokens=max_tokens, temperature=0.3 if i > 0 else 0.0)
        js = extrair_json(r["conteudo"])
        if js and "pii" in js:
            for p in js["pii"]:
                if p.get("texto") and p["texto"] != "ILLEGIBLE":
                    respostas.append({"tipo": p.get("tipo", "outro"), "texto": p["texto"], "origem": "vlm"})
        # early stopping: 3 primeiros concordam todos
        if i >= 2:
            textos = [normalizar(x["texto"]) for x in respostas]
            from collections import Counter
            if textos and Counter(textos).most_common(1)[0][1] >= 3 and len(set(textos)) <= 2:
                break
    # voto: mantém os que apareceram em >= 2 samples (ou todos se só 1 sample)
    from collections import Counter
    cnt = Counter(normalizar(x["texto"]) for x in respostas)
    min_votos = 2 if len(respostas) >= 3 else 1
    consenso = []
    for x in respostas:
        if cnt[normalizar(x["texto"])] >= min_votos and x not in consenso:
            consenso.append(x)
    return consenso, respostas


def detectar_pii(foto_path: str, pasta_saida: str = None, usar_vlm: bool = True) -> dict:
    t0 = time.time()
    logs = []

    # 1. pré-process
    proc_path = "/tmp/pii_proc.png"
    img_proc = preprocessar(foto_path, proc_path)
    h, w = img_proc.shape[:2]
    logs.append(f"pré-process: {w}x{h}")

    textos_pii: list[dict] = []  # {tipo, texto, origem}

    # 2. VLM: vista global com voto majoritário (self-consistency) + TTA de pré-processamento
    if usar_vlm:
        global_path = "/tmp/pii_global.png"
        vg = vista_global(img_proc, max_lado=1024)
        cv2.imwrite(global_path, vg if len(vg.shape) == 3 else cv2.cvtColor(vg, cv2.COLOR_GRAY2BGR))
        consenso, todas = vlm_voto_majoritario(global_path, PROMPT_PII_TEXTO, n_samples=3)
        textos_pii.extend(consenso)
        logs.append(f"VLM global (voto n=5): {len(todas)} raw → {len(consenso)} consenso")

        # TTA: mesma imagem com pré-processamento alternativo (binarização) votando
        gray = cv2.cvtColor(img_proc, cv2.COLOR_BGR2GRAY) if len(img_proc.shape) == 3 else img_proc
        _, bin_img = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        bin_path = "/tmp/pii_bin.png"
        cv2.imwrite(bin_path, bin_img)
        consenso_bin, _ = vlm_voto_majoritario(bin_path, PROMPT_PII_TEXTO, n_samples=3)
        textos_pii.extend(consenso_bin)
        logs.append(f"VLM TTA binarizado: {len(consenso_bin)}")

        if max(w, h) > 1024:
            tiles = tiling(img_proc, tile_size=640, overlap=0.25)
            for idx, (tx, ty, tw, th) in enumerate(tiles):
                tile = img_proc[ty:ty + th, tx:tx + tw]
                tp = f"/tmp/pii_tile{idx}.png"
                cv2.imwrite(tp, tile if len(tile.shape) == 3 else cv2.cvtColor(tile, cv2.COLOR_GRAY2BGR))
                r = chat(tp, PROMPT_PII_TEXTO, max_tokens=600)
                js = extrair_json(r["conteudo"])
                if js and "pii" in js:
                    for p in js["pii"]:
                        if p.get("texto") and p["texto"] != "ILLEGIBLE":
                            textos_pii.append({"tipo": p.get("tipo", "outro"), "texto": p["texto"], "origem": "vlm_tile"})
                logs.append(f"tile {idx}: {r['latencia_s']}s")
    else:
        logs.append("VLM DESLIGADO (ablation sem_vlm)")

    # 3. OCR Tesseract na imagem pré-processada
    palavras = ocr_palavras(img_proc)
    texto_ocr = " ".join(p["texto"] for p in palavras)
    logs.append(f"OCR: {len(palavras)} palavras")

    # 4. regex BR no texto OCR + texto do VLM
    texto_tudo = texto_ocr + " " + " ".join(t["texto"] for t in textos_pii)
    for pr in encontrar_pii_regex(texto_tudo):
        textos_pii.append({"tipo": pr["tipo"], "texto": pr["valor"], "origem": "regex"})

    # 4c. FILTRO DE VALIDAÇÃO POR TIPO v2 (anti-over-redaction, fail-closed):
    # tipo é normalizado (lower, sem acento, espaço→_) e só tipos do vocabulário fechado passam;
    # valor passa por validação determinística por tipo + blacklist global de alucinação.
    from validadores import cpf_valido, cnpj_valido, REGEX_PATTERNS
    import unicodedata as _ud
    def _norm_tipo(t: str) -> str:
        t = _ud.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
        return re.sub(r"[^a-z0-9]+", "_", t).strip("_")
    TIPOS_VALIDOS = {"cpf", "cnpj", "rg", "conta", "conta_bancaria", "contas", "agencia",
                     "telefone", "email", "cep", "placa", "placa_veiculo", "chave_pix", "pix",
                     "data", "nascimento", "qr", "nome", "endereco"}
    BLACKLIST_VALOR = {"illegible", "iligible", "non_legible", "non legible", "nenhum dado disponivel",
                       "n a", "nome", "name", "categoria", "sem dados", "nao informado"}
    BANCOS_NORM = {"banco do brasil", "caixa economica", "caixa", "itau", "bradesco", "santander",
                   "nubank", "inter", "banco inter", "mercado pago", "picpay", "c6", "c6 bank"}
    def pii_valido(t: dict) -> bool:
        tipo = _norm_tipo(t.get("tipo", "outro"))
        txt = (t.get("texto") or "").strip()
        if not txt or len(txt) < 3:
            return False
        ntxt = _ud.normalize("NFKD", txt.lower()).encode("ascii", "ignore").decode()
        if ntxt in BLACKLIST_VALOR or "illegible" in ntxt or "iligible" in ntxt:
            return False
        if tipo not in TIPOS_VALIDOS:
            return False  # fail-closed: tipo fora do vocabulário é alucinação
        if tipo == "cpf":
            return cpf_valido(txt)
        if tipo == "cnpj":
            return cnpj_valido(txt)
        if tipo == "rg":
            return bool(re.match(r"^\d{1,2}\.?\d{3}\.?\d{3}-?\d$", txt)) and not re.match(r"^\d{2}/\d{2}/\d{4}$", txt)
        if tipo in ("conta", "conta_bancaria", "contas", "agencia"):
            return bool(re.search(r"\d{3,6}-\d", txt)) or bool(REGEX_PATTERNS["agencia"].search(txt))
        if tipo == "data":
            return bool(re.search(r"nasc", texto_ocr, re.I))  # só nascimento; vencimento não é PII
        if tipo == "nascimento":
            return True
        if tipo == "telefone":
            return bool(REGEX_PATTERNS["telefone"].search(txt))
        if tipo == "email":
            return bool(REGEX_PATTERNS["email"].search(txt))
        if tipo == "cep":
            return bool(REGEX_PATTERNS["cep"].search(txt))
        if tipo in ("placa", "placa_veiculo"):
            return bool(REGEX_PATTERNS["placa_veiculo"].search(txt.upper()))
        if tipo in ("chave_pix", "pix"):
            if REGEX_PATTERNS["chave_pix"].search(txt):
                return True
            # pix por cpf/cnpj/telefone/email no texto → só se válido
            if cpf_valido(txt) or cnpj_valido(txt):
                return True
            return bool(REGEX_PATTERNS["telefone"].search(txt) or REGEX_PATTERNS["email"].search(txt))
        if tipo == "nome":
            if ntxt in BANCOS_NORM or ntxt in BLACKLIST_VALOR:
                return False
            return len(txt.split()) >= 1 and not txt.isdigit()
        if tipo == "endereco":
            if ntxt in BANCOS_NORM:
                return False
            return bool(re.search(r"(rua|av|avenida|alameda|rodovia|estrada|,)", ntxt))
        return True  # qr
    antes = len(textos_pii)
    textos_pii = [t for t in textos_pii if pii_valido(t)]
    logs.append(f"filtro validação por tipo: {antes} → {len(textos_pii)} (rejeitou {antes - len(textos_pii)} over-redaction)")

    # 4b. VLM lê números na imagem binarizada (pega CPF/CNPJ que o OCR errou no borrado)
    if usar_vlm:
        gray2 = cv2.cvtColor(img_proc, cv2.COLOR_BGR2GRAY) if len(img_proc.shape) == 3 else img_proc
        _, bin2 = cv2.threshold(gray2, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        bin2_path = "/tmp/pii_bin2.png"
        cv2.imwrite(bin2_path, bin2)
        r_num = chat(bin2_path, """Liste SOMENTE os números que parecem CPF (11 dígitos, formato 000.000.000-00) ou CNPJ (14 dígitos) nesta imagem. Leia com atenção, dígito por dígito. Se não tiver certeza de algum dígito, escreva ? no lugar. Responda em JSON: {"numeros": [{"tipo":"cpf|cnpj","texto":"..."}]}""", max_tokens=400)
        js_num = extrair_json(r_num["conteudo"])
        if js_num and "numeros" in js_num:
            for p in js_num["numeros"]:
                if isinstance(p, str):
                    p = {"tipo": "cpf", "texto": p}
                t = p.get("texto", "") if isinstance(p, dict) else str(p)
                if not t or "?" not in t:
                    # valida dígito: se válido, é PII confirmado
                    from validadores import cpf_valido, cnpj_valido
                    if p.get("tipo") == "cpf" and cpf_valido(t):
                        textos_pii.append({"tipo": "cpf", "texto": t, "origem": "vlm_digito"})
                    elif p.get("tipo") == "cnpj" and cnpj_valido(t):
                        textos_pii.append({"tipo": "cnpj", "texto": t, "origem": "vlm_digito"})
            logs.append(f"VLM dígitos: {len(js_num.get('numeros', []))} candidatos")

    # dedup por texto normalizado
    vistos = set()
    textos_pii_unicos = []
    for t in textos_pii:
        n = normalizar(t["texto"])
        if n not in vistos and len(n) >= 3:
            vistos.add(n)
            textos_pii_unicos.append(t)
    textos_pii = textos_pii_unicos

    # 5. casar cada PII com bbox do OCR
    bboxes = []
    for t in textos_pii:
        bb = achar_bbox_ocr(palavras, t["texto"])
        if bb:
            bboxes.extend(bb)
            t["bbox"] = bb[0]
        else:
            t["bbox"] = None
    logs.append(f"PII com bbox: {sum(1 for t in textos_pii if t['bbox'])}/{len(textos_pii)}")

    # 5b. QR code: detectar quadrado preto por contorno (regra determinística, não depende de VLM)
    gray = cv2.cvtColor(img_proc, cv2.COLOR_BGR2GRAY) if len(img_proc.shape) == 3 else img_proc
    _, thresh = cv2.threshold(gray, 60, 255, cv2.THRESH_BINARY_INV)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        x, y, cw, ch = cv2.boundingRect(c)
        area = cw * ch
        if area > 3000 and 0.7 < cw / max(ch, 1) < 1.4:  # aproximadamente quadrado e grande
            # verifica se tem padrão interno (QR tem blocos) — área do contorno vs bbox
            fill = cv2.contourArea(c) / area
            if fill > 0.3:  # QR tem muito preto dentro
                bboxes.append([x, y, cw, ch])
                textos_pii.append({"tipo": "qr", "texto": "qr_code", "origem": "contorno", "bbox": [x, y, cw, ch]})
    logs.append(f"QR detectado por contorno: +{sum(1 for t in textos_pii if t['origem']=='contorno')}")

    # merge bboxes sobrepostos
    from pii_harness import merge_bboxes
    bboxes = merge_bboxes(bboxes, iou_thresh=0.3)

    # 6. tarjar na imagem ORIGINAL
    img_orig = cv2.imread(foto_path)
    if len(img_orig.shape) == 2:
        img_orig = cv2.cvtColor(img_orig, cv2.COLOR_GRAY2BGR)
    ex = img_orig.shape[1] / w
    ey = img_orig.shape[0] / h
    bboxes_orig = [[int(b[0] * ex), int(b[1] * ey), int(b[2] * ex), int(b[3] * ey)] for b in bboxes]
    tarjada = img_orig.copy()
    for x, y, bw, bh in bboxes_orig:
        cv2.rectangle(tarjada, (max(0, x - 4), max(0, y - 4)), (min(tarjada.shape[1], x + bw + 4), min(tarjada.shape[0], y + bh + 4)), (0, 0, 0), -1)

    out_path = None
    if pasta_saida:
        os.makedirs(pasta_saida, exist_ok=True)
        base = os.path.basename(foto_path).rsplit(".", 1)[0]
        out_path = os.path.join(pasta_saida, f"{base}_tarjado.jpg")
        cv2.imwrite(out_path, tarjada, [cv2.IMWRITE_JPEG_QUALITY, 95])  # re-encode = sem EXIF

    return {
        "pii": textos_pii,
        "n_pii": len(textos_pii),
        "n_com_bbox": sum(1 for t in textos_pii if t["bbox"]),
        "n_bboxes": len(bboxes_orig),
        "imagem_tarjada": out_path,
        "latencia_total_s": round(time.time() - t0, 2),
        "logs": logs,
    }


def merge_bboxes(bboxes: list[list], iou_thresh: float = 0.5) -> list[list]:
    if not bboxes:
        return []
    boxes = [list(map(float, b)) for b in bboxes]
    merged = True
    while merged:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                x1 = max(boxes[i][0], boxes[j][0])
                y1 = max(boxes[i][1], boxes[j][1])
                x2 = min(boxes[i][0] + boxes[i][2], boxes[j][0] + boxes[j][2])
                y2 = min(boxes[i][1] + boxes[i][3], boxes[j][1] + boxes[j][3])
                inter = max(0, x2 - x1) * max(0, y2 - y1)
                if inter <= 0:
                    continue
                ai = boxes[i][2] * boxes[i][3]
                aj = boxes[j][2] * boxes[j][3]
                if inter / (ai + aj - inter) >= iou_thresh:
                    nx = min(boxes[i][0], boxes[j][0])
                    ny = min(boxes[i][1], boxes[j][1])
                    nx2 = max(boxes[i][0] + boxes[i][2], boxes[j][0] + boxes[j][2])
                    ny2 = max(boxes[i][1] + boxes[i][3], boxes[j][1] + boxes[j][3])
                    boxes[i] = [nx, ny, nx2 - nx, ny2 - ny]
                    boxes.pop(j)
                    merged = True
                    break
            if merged:
                break
    return [[int(v) for v in b] for b in boxes]


if __name__ == "__main__":
    foto = sys.argv[1] if len(sys.argv) > 1 else "dataset/docs_pii/limpo_001_comprovante.png"
    saida = sys.argv[2] if len(sys.argv) > 2 else "outputs"
    r = detectar_pii(foto, saida)
    print(json.dumps({k: v for k, v in r.items() if k != "pii"}, indent=2, default=str))
    print("\nPII:")
    for p in r["pii"]:
        print(f"  [{p['origem']}] {p['tipo']}: '{p['texto'][:60]}' bbox={p['bbox']}")
