"""
Detector de golpe em screenshot (WhatsApp/email/banco) — Computer-use "para antes de clicar".
Arquitetura garimpada (fraude + gui-agent):
  1. Anti-ofuscação: zero-width, homóglifos, punycode (ai-agent-security 4º)
  2. OCR (Tesseract) → texto da conversa
  3. Features determinísticas de texto: regex de golpe (R$, código, PIX, bloqueio, 24h, urgente, ⚠️)
     + URLs com domínio Levenshtein vs banco real + TLD suspeito
  4. VLM (VisionPsy2) no screenshot: 3 níveis ok|suspeito|golpe_provavel|nao_sei + evidências
  5. Blend: score = w_texto·score_regex + w_vlm·score_vlm (pesos calibrados)
  6. Saída JSON estruturada, nunca veredito absoluto
Conjunto fechado de tipos de golpe: pix_falso, falso_suporte, taxa_entrega, golpe_amor, link_suspeito, qr_malicioso
"""
import json
import os
import re
import sys
import unicodedata

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from preprocess import preprocessar
from pii_harness import ocr_palavras, TESSDATA
from vlm_client import chat, extrair_json

# Conjunto fechado de bancos BR para Levenshtein de domínio
BANCOS_REAIS = ["banco do brasil", "bancobrasil", "bb.com.br", "caixa", "caixa.gov.br", "itau", "itau.com.br",
                "bradesco", "bradesco.com.br", "santander", "santander.com.br", "nubank", "nubank.com.br",
                "inter", "bancointer", "picpay", "mercadopago", "c6bank", "c6bank.com.br"]

# Regex de sinais de golpe em texto de conversa (ampliado: tipos suporte/entrega/amor + URL léxica + stylometry)
REGEX_GOLPE = {
    "urgencia": (re.compile(r"(urgente|24h|bloqueio|suspens[ao]|cancelad[a]|perdeu|perder|imediato|agora j[aá]|r[áa]pido|expira|em minutos)", re.I), 0.25),
    "pix_codigo": (re.compile(r"(pix|c[óo]digo|token|confirme o c[óo]digo|senha|otp|verifica[çc][aã]o|digite o c[óo]digo)", re.I), 0.3),
    "valor_dinheiro": (re.compile(r"R\$\s?\d|\d+\s?reais|pagamento|pagar|dep[óo]sito|transfer[êe]ncia", re.I), 0.2),
    "link": (re.compile(r"https?://[^\s]+|www\.[^\s]+|[a-z0-9-]+\.(com|xyz|net|top|info|click|link|site|online|club|icu|ru|cn|tk)\b", re.I), 0.25),
    "premio": (re.compile(r"(pr[êe]mio|sorteio|ganhou|contemplad|loteria|heran[çc]a|investimento|lucro|renda extra)", re.I), 0.2),
    # novos por tipo de golpe BR
    "falso_suporte": (re.compile(r"(suporte|atendente|federal|receita|whatsapp oficial|seguran[çc]a da conta|acesso suspeito|confirme seu (cpf|rg|dados|c[óo]digo))", re.I), 0.3),
    "taxa_entrega": (re.compile(r"(taxad[oa]|taxa de entrega|alf[âa]ndega|correios|transportadora|liberar|libera[çc][aã]o|pendente de taxa)", re.I), 0.3),
    "golpe_amor": (re.compile(r"(preso|aeroporto|perdi o cart[aã]o|emerg[êe]ncia|me manda|ajuda|doente|hospital)", re.I), 0.3),
    "chave_pix_no_texto": (re.compile(r"(chave pix|envie para|pix para|CPF \d{3}|cnpj \d{2})", re.I), 0.25),
}

TLD_SUSPEITO = {"xyz", "top", "info", "click", "link", "site", "online", "club", "icu", "ru", "cn", "tk", "biz", "shop", "live", "quest", "cfd", "sbs", "cyou"}


def url_lexico(dom: str) -> dict:
    """Features léxicas de URL suspeita (Mohammad/Verma): length, subdomínios, entropy, @, hífens, IP, TLD suspeito."""
    out = {"score": 0.0, "features": []}
    host = dom.lower()
    if "@" in host:
        out["score"] += 0.3; out["features"].append("@")
    partes = host.split(".")
    tld = partes[-1] if partes else ""
    if tld in TLD_SUSPEITO:
        out["score"] += 0.25; out["features"].append(f"tld_suspeito:{tld}")
    if len(partes) >= 4:
        out["score"] += 0.15; out["features"].append("muitos_subdominios")
    if host.count("-") >= 3:
        out["score"] += 0.15; out["features"].append("muitos_hifens")
    if len(host) > 30:
        out["score"] += 0.1; out["features"].append("host_longo")
    if re.match(r"^\d{1,3}(\.\d{1,3}){3}", host):
        out["score"] += 0.3; out["features"].append("ip_literal")
    # entropy do host (alta = aleatório)
    import math
    if len(host) > 5:
        freq = {c: host.count(c) for c in set(host)}
        ent = -sum((f / len(host)) * math.log2(f / len(host)) for f in freq.values())
        if ent > 3.8:
            out["score"] += 0.15; out["features"].append(f"entropy_alta:{ent:.2f}")
    return out

ZERO_WIDTH = ["\u200b", "\u200c", "\u200d", "\ufeff", "\u2060", "\u00ad"]


def anti_ofuscacao(texto: str) -> str:
    """Remove zero-width spaces e normaliza homóglifos."""
    for zw in ZERO_WIDTH:
        texto = texto.replace(zw, "")
    # homóglifos cirílico→latim comum em golpes
    mapa = {"а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x", "у": "y", "і": "i", "ѕ": "s", "¾": "3/4"}
    for cir, lat in mapa.items():
        texto = texto.replace(cir, lat)
    # punycode
    texto = re.sub(r"xn--([a-z0-9-]+)", lambda m: m.group(1), texto)
    return texto


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a):
        curr = [i + 1]
        for j, cb in enumerate(b):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (ca != cb)))
        prev = curr
    return prev[-1]


def extrair_dominios(texto: str) -> list[str]:
    return re.findall(r"(?:https?://)?(?:www\.)?([a-z0-9-]+\.[a-z]{2,})", texto, re.I)


def score_texto(texto: str) -> dict:
    """Features determinísticas de golpe no texto. Retorna score 0-1 + evidências."""
    texto = anti_ofuscacao(texto)
    score = 0.0
    evidencias = []
    for nome, (rx, peso) in REGEX_GOLPE.items():
        m = rx.search(texto)
        if m:
            score += peso
            evidencias.append({"tipo": nome, "trecho": m.group()[:80], "peso": peso})
    # URLs: domínio parecido com banco real (Levenshtein) + léxico suspeito
    for dom in extrair_dominios(texto):
        nome_dom = dom.split(".")[0].lower()
        for banco in BANCOS_REAIS:
            bd = banco.split(".")[0].lower()
            lev = levenshtein(nome_dom, bd)
            if 0 < lev <= 2 and nome_dom != bd:
                score += 0.35
                evidencias.append({"tipo": "dominio_suspeito", "trecho": dom, "peso": 0.35, "lev": lev, "parece": banco})
                break
        ul = url_lexico(dom)
        if ul["score"] > 0:
            score += ul["score"]
            evidencias.append({"tipo": "url_lexico", "trecho": dom, "peso": round(ul["score"], 2), "features": ul["features"]})
    # stylometry: maiúsculas, exclamações, dígitos (chave PIX), razao único
    if len(texto) > 20:
        maius = sum(1 for c in texto if c.isupper()) / len(texto)
        excl = texto.count("!") + texto.count("⚠") + texto.count("‼") + texto.count("‼️")
        digitos = sum(1 for c in texto if c.isdigit()) / len(texto)
        palavras = texto.split()
        unicas = len(set(palavras)) / max(len(palavras), 1)
        if maius > 0.25 or excl >= 2:
            score += 0.1
            evidencias.append({"tipo": "estilo_urgencia", "trecho": f"maius={maius:.2f} excl={excl}", "peso": 0.1})
        if digitos > 0.15:  # chave PIX / CPF no meio do texto
            score += 0.1
            evidencias.append({"tipo": "muitos_digitos", "trecho": f"digit_ratio={digitos:.2f}", "peso": 0.1})
    return {"score": min(score, 1.0), "evidencias": evidencias}


PROMPT_GOLPE = """Você está vendo um screenshot de uma conversa de WhatsApp, SMS ou email, ou de um app de banco.
Analise se há sinais de GOLPE/FRAUDE: urgência excessiva, pedido de código/PIN/senha, link suspeito (domínio que imita banco real), QR code estranho, pedido de pagamento/transferência, remetente desconhecido pedindo ação imediata, comprovante adulterado, prêmio falso.

Regras duras:
- NUNCA dê veredito absoluto. Sempre um de 4 níveis: "ok", "suspeito", "golpe_provavel", "nao_sei".
- Se não tiver certeza, responda "nao_sei".
- Aponte evidências específicas que você VÊ na imagem.
- Responda APENAS em JSON válido:
{"nivel": "ok|suspeito|golpe_provavel|nao_sei", "confianca": 0.0-1.0, "evidencias": [{"tipo": "texto|url|qr|remetente|layout", "descricao": "...", "peso": 0.0-1.0}], "acao_sugerida": "nao clique / valide no app oficial / ok"}
"""

NIVEL_SCORE = {"ok": 0.0, "suspeito": 0.5, "golpe_provavel": 0.85, "nao_sei": 0.5}


# Limiares calibrados em results/limiar_golpe.json (grid search F1 no dataset, congelado)
# Medido no eval n=195: golpes score mín 0.560, legítimos máx 0.380 → margem 0.18, limiares no meio do gap.
LIMIAR_GOLPE = 0.55     # score >= 0.55 → golpe_provavel
LIMIAR_SUSPEITO = 0.40  # 0.40..0.55 → suspeito (faixa viva); < 0.40 → ok


def detectar_golpe(screenshot_path: str, w_texto: float = 0.6, w_vlm: float = 0.4) -> dict:
    """
    Pipeline completo de detecção de golpe.
    Blend: 60% texto (determinístico, calibrado) + 40% VLM. Limiares calibrados.
    Retorna {nivel, score, evidencias, acao, latencia, detalhes}
    """
    import time
    t0 = time.time()
    proc = preprocessar(screenshot_path, "/tmp/golpe_proc.png")
    palavras = ocr_palavras(proc)
    texto = anti_ofuscacao(" ".join(p["texto"] for p in palavras))
    st = score_texto(texto)
    # estágio QR: detecta QR code na imagem (cv2.QRCodeDetector). Se há QR E o texto pede
    # pagamento/PIX/código → sinal forte de golpe do QR falso.
    qr_dados = []
    try:
        det = cv2.QRCodeDetector()
        ok, decoded, pts, _ = det.detectAndDecodeMulti(proc)
        if ok:
            for d, p in zip(decoded, pts):
                if d:
                    qr_dados.append(d[:120])
    except Exception:
        pass
    if qr_dados:
        texto_qr = " ".join(qr_dados)
        # QR só pesa se houver sinal de fraude: urgência/suporte falso no texto OU domínio suspeito no payload
        sinal_fraude_texto = bool(re.search(r"(urgente|24h|bloqueio|suspens|perdeu|perder|imediato|agora|expira|em minutos|suporte|atendente|acesso suspeito|confirme seu|codigo|sms)", texto, re.I))
        dominio_suspeito = False
        for dom in extrair_dominios(texto_qr):
            ul = url_lexico(dom)
            nome_dom = dom.split(".")[0].lower()
            lev_banco = any(0 < levenshtein(nome_dom, b.split(".")[0].lower()) <= 2 for b in BANCOS_REAIS)
            if ul["score"] > 0 or lev_banco:
                dominio_suspeito = True
        if sinal_fraude_texto or dominio_suspeito:
            st["score"] = min(st["score"] + 0.35, 1.0)
            st["evidencias"].append({"tipo": "qr_fraude", "trecho": texto_qr[:80], "peso": 0.35,
                                      "nota": f"QR na imagem + {'urgencia/fraude no texto' if sinal_fraude_texto else 'dominio suspeito no QR'} (payload: {texto_qr[:60]})"})
        else:
            st["evidencias"].append({"tipo": "qr_presente", "trecho": texto_qr[:60], "peso": 0.0,
                                      "nota": "QR legitimo (sem sinal de fraude) — não pesa"})
    r = chat(screenshot_path, PROMPT_GOLPE, max_tokens=500)
    js = extrair_json(r["conteudo"])
    nivel_vlm = js.get("nivel", "nao_sei") if js else "nao_sei"
    conf_vlm = js.get("confianca", 0.5) if js else 0.5
    evid_vlm = js.get("evidencias", []) if js else []
    acao = js.get("acao_sugerida", "") if js else ""
    score_vlm = NIVEL_SCORE.get(nivel_vlm, 0.5) * conf_vlm + (1 - conf_vlm) * NIVEL_SCORE.get(nivel_vlm, 0.5)
    score = w_texto * st["score"] + w_vlm * score_vlm
    # nível final pelos limiares calibrados
    if nivel_vlm == "nao_sei" and st["score"] < LIMIAR_SUSPEITO:
        nivel = "nao_sei"
    elif score >= LIMIAR_GOLPE:
        nivel = "golpe_provavel"
    elif score >= LIMIAR_SUSPEITO:
        nivel = "suspeito"
    else:
        nivel = "ok"
    evidencias = st["evidencias"] + [{"tipo": f"vlm_{e.get('tipo','')}", "descricao": e.get("descricao", ""), "peso": e.get("peso", 0)} for e in evid_vlm]
    return {
        "nivel": nivel,
        "score": round(score, 3),
        "nivel_vlm": nivel_vlm,
        "score_texto": round(st["score"], 3),
        "score_vlm": round(score_vlm, 3),
        "evidencias": evidencias,
        "acao_sugerida": acao or ("não clique em nada; valide no app oficial" if nivel in ("suspeito", "golpe_provavel") else "ok"),
        "texto_ocr": texto[:500],
        "qr_detectados": qr_dados,
        "latencia_s": round(time.time() - t0, 2),
        "latencia_vlm_s": r["latencia_s"],
    }


if __name__ == "__main__":
    foto = sys.argv[1] if len(sys.argv) > 1 else "dataset/golpes/pix_000.png"
    r = detectar_golpe(foto)
    print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
