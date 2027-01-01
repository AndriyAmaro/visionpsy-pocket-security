"""
Conferir boleto antes de pagar — anti-boleto-falso.
Foto do boleto → VLM lê beneficiário/CNPJ/valor/vencimento/código de barras →
compara com o esperado (informado pelo usuário ou extraído de doc de referência).
Divergência acende campo em vermelho. Prova visual de que o app corrige o modelo.

Uso: boleto_check.py <foto_boleto> [--esperado-cnpj X] [--esperado-valor Y] [--esperado-venc Z] [--esperado-beneficiario W]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from vlm_client import chat, extrair_json
from validadores import cnpj_valido, linha_digitavel_valida

PROMPT_BOLETO = """Você está vendo uma foto de um boleto bancário brasileiro. Extraia TODOS os campos legíveis:
- beneficiário (nome/razão social)
- CNPJ do beneficiário
- banco emissor
- valor (R$)
- vencimento (dd/mm/aaaa)
- código de barras (linha digitável)
- pagador (se houver)

Regras duras:
- Transcreva SOMENTE o legível. Se ilegível, escreva ILLEGIBLE — nunca chute.
- Responda APENAS em JSON:
{"beneficiario": "...", "cnpj": "...", "banco": "...", "valor": "R$ X,XX", "vencimento": "dd/mm/aaaa", "codigo_barras": "...", "campos_illegiveis": ["..."]}
"""


def normalizar_valor(v: str) -> float | None:
    if not v or "ILLEGIBLE" in v.upper():
        return None
    m = re.sub(r"[^\d,.]", "", v)
    m = m.replace(".", "").replace(",", ".")
    try:
        return float(m)
    except ValueError:
        return None


def conferir_boleto(foto_path: str, esperado: dict = None) -> dict:
    """
    Extrai campos do boleto e confere com esperado.
    esperado: {cnpj, valor, vencimento, beneficiario}
    """
    r = chat(foto_path, PROMPT_BOLETO, max_tokens=600)
    js = extrair_json(r["conteudo"]) or {}
    campos = {
        "beneficiario": js.get("beneficiario", ""),
        "cnpj": js.get("cnpj", ""),
        "banco": js.get("banco", ""),
        "valor": js.get("valor", ""),
        "vencimento": js.get("vencimento", ""),
        "codigo_barras": js.get("codigo_barras", ""),
        "campos_illegiveis": js.get("campos_illegiveis", []),
    }
    checks = []
    # CNPJ: valida dígito + compara com esperado
    if campos["cnpj"] and "ILLEGIBLE" not in campos["cnpj"].upper():
        campos["cnpj_valido"] = cnpj_valido(campos["cnpj"])
        checks.append({"campo": "cnpj", "lido": campos["cnpj"], "valido": campos["cnpj_valido"],
                       "esperado": (esperado or {}).get("cnpj"), "ok": campos["cnpj_valido"] and (not esperado or not esperado.get("cnpj") or campos["cnpj"] == esperado.get("cnpj"))})
    # código de barras / linha digitável: valida os 4 DVs (FEBRABAN módulo 11)
    cb = re.sub(r"\D", "", campos.get("codigo_barras") or "")
    if len(cb) == 47:
        ok_cb = linha_digitavel_valida(cb)
        checks.append({"campo": "codigo_barras", "lido": cb, "dv_valido": ok_cb,
                       "ok": ok_cb, "nota": "linha digitável 47 dígitos, DV módulo 11 inválido = adulterado"})
    # valor
    v_lido = normalizar_valor(campos["valor"])
    if v_lido is not None:
        v_esp = normalizar_valor(str((esperado or {}).get("valor", ""))) if (esperado or {}).get("valor") else None
        checks.append({"campo": "valor", "lido": campos["valor"], "valor_num": v_lido,
                       "esperado": v_esp, "ok": v_esp is None or abs(v_lido - v_esp) < 0.01})
    # vencimento
    if campos["vencimento"] and re.match(r"\d{2}/\d{2}/\d{4}", campos["vencimento"]):
        ok = (not (esperado or {}).get("vencimento")) or campos["vencimento"] == esperado.get("vencimento")
        checks.append({"campo": "vencimento", "lido": campos["vencimento"], "esperado": (esperado or {}).get("vencimento"), "ok": ok})
    # beneficiário (match parcial por tokens)
    if campos["beneficiario"] and (esperado or {}).get("beneficiario"):
        a = set(campos["beneficiario"].lower().split())
        b = set(str(esperado["beneficiario"]).lower().split())
        jacc = len(a & b) / max(len(a | b), 1)
        checks.append({"campo": "beneficiario", "lido": campos["beneficiario"], "esperado": esperado.get("beneficiario"), "jaccard": round(jacc, 2), "ok": jacc >= 0.5})

    divergencias = [c for c in checks if not c["ok"]]
    veredito = "DIVERGENTE — não pague, confirme no app do banco" if divergencias else ("OK — confere" if checks else "CAMPOS ILEGÍVEIS — tire outra foto")
    return {
        "campos": campos,
        "checks": checks,
        "divergencias": divergencias,
        "veredito": veredito,
        "latencia_s": r["latencia_s"],
    }


if __name__ == "__main__":
    foto = sys.argv[1]
    esperado = {}
    args = sys.argv[2:]
    for flag, key in [("--esperado-cnpj", "cnpj"), ("--esperado-valor", "valor"), ("--esperado-venc", "vencimento"), ("--esperado-beneficiario", "beneficiario")]:
        if flag in args:
            esperado[key] = args[args.index(flag) + 1]
    r = conferir_boleto(foto, esperado)
    print(json.dumps(r, indent=2, ensure_ascii=False, default=str))
