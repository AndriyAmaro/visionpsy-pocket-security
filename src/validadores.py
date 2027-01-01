"""
Validadores determinísticos BR — provam que um span é PII real.
Fonte: garimpo PII (pii-detection 1º/2º) — regex hard-override DEPOIS do modelo,
dígito verificador módulo 11 para CPF/CNPJ.
Recall > precisão aqui: falso positivo de CPF formatado com dígito válido é raro.
"""
import re

def cpf_valido(cpf: str) -> bool:
    """Valida CPF pelo algoritmo do dígito verificador (módulo 11)."""
    cpf = re.sub(r'\D', '', cpf)
    if len(cpf) != 11:
        return False
    if cpf == cpf[0] * 11:  # todos iguais: 111.111.111-11 etc
        return False
    # primeiro dígito
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    d1 = (soma * 10) % 11
    if d1 == 10:
        d1 = 0
    if d1 != int(cpf[9]):
        return False
    # segundo dígito
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    d2 = (soma * 10) % 11
    if d2 == 10:
        d2 = 0
    return d2 == int(cpf[10])


def cnpj_valido(cnpj: str) -> bool:
    """Valida CNPJ pelo dígito verificador (módulo 11, pesos 5..2 / 6..2)."""
    cnpj = re.sub(r'\D', '', cnpj)
    if len(cnpj) != 14:
        return False
    if cnpj == cnpj[0] * 14:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(cnpj[i]) * pesos1[i] for i in range(12))
    d1 = soma % 11
    d1 = 0 if d1 < 2 else 11 - d1
    if d1 != int(cnpj[12]):
        return False
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(int(cnpj[i]) * pesos2[i] for i in range(13))
    d2 = soma % 11
    d2 = 0 if d2 < 2 else 11 - d2
    return d2 == int(cnpj[13])


# Regex BR — a partir do padrão lavrikovav (PII 1º lugar), adaptado para BR
REGEX_PATTERNS = {
    "cpf": re.compile(r'\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b'),
    "cnpj": re.compile(r'\b\d{2}\.?\d{3}\.?\d{3}\/?\d{4}-?\d{2}\b'),
    "cep": re.compile(r'\b\d{5}-?\d{3}\b'),
    "telefone": re.compile(r'(\+?55)?\s?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}\b'),
    "email": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b'),
    "placa_veiculo": re.compile(r'\b[A-Z]{3}-?\d[A-Z0-9]\d{2}\b'),
    "url": re.compile(r'https?://[^\s]+|www\.[^\s]+'),
    "chave_pix": re.compile(r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b'),
    "data": re.compile(r'\b\d{2}/\d{2}/\d{4}\b'),  # nascimento/vencimento
    "conta_bancaria": re.compile(r'\b\d{4,6}-\d\b'),  # conta NNNNN-N
    "agencia": re.compile(r'\bAg[.:]?\s?\d{3,4}\b', re.I),
}


def encontrar_pii_regex(texto: str) -> list[dict]:
    """Encontra PII por regex no texto. CPF/CNPJ só valem se dígito verificador passar."""
    resultados = []
    for m in REGEX_PATTERNS["cpf"].finditer(texto):
        valor = m.group()
        if cpf_valido(valor):
            resultados.append({"tipo": "cpf", "valor": valor, "span": [m.start(), m.end()], "valido": True})
    for m in REGEX_PATTERNS["cnpj"].finditer(texto):
        valor = m.group()
        if cnpj_valido(valor):
            resultados.append({"tipo": "cnpj", "valor": valor, "span": [m.start(), m.end()], "valido": True})
    for tipo in ("cep", "telefone", "email", "placa_veiculo", "url", "chave_pix", "data", "conta_bancaria", "agencia"):
        for m in REGEX_PATTERNS[tipo].finditer(texto):
            resultados.append({"tipo": tipo, "valor": m.group(), "span": [m.start(), m.end()], "valido": True})
    return resultados


def gerar_cpf_valido() -> str:
    """Gera CPF sintético com dígito verificador válido (para dataset)."""
    import random
    base = [random.randint(0, 9) for _ in range(9)]
    if base == [base[0]] * 9:
        base[0] = (base[0] + 1) % 10
    soma = sum(base[i] * (10 - i) for i in range(9))
    d1 = (soma * 10) % 11
    if d1 == 10:
        d1 = 0
    base.append(d1)
    soma = sum(base[i] * (11 - i) for i in range(10))
    d2 = (soma * 10) % 11
    if d2 == 10:
        d2 = 0
    base.append(d2)
    return f"{''.join(map(str, base[:3]))}.{''.join(map(str, base[3:6]))}.{''.join(map(str, base[6:9]))}-{d1}{d2}"


def gerar_cnpj_valido() -> str:
    """Gera CNPJ sintético com dígito verificador válido."""
    import random
    base = [random.randint(0, 9) for _ in range(12)]
    if base == [base[0]] * 12:
        base[0] = (base[0] + 1) % 10
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(base[i] * pesos1[i] for i in range(12))
    d1 = soma % 11
    d1 = 0 if d1 < 2 else 11 - d1
    base.append(d1)
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(base[i] * pesos2[i] for i in range(13))
    d2 = soma % 11
    d2 = 0 if d2 < 2 else 11 - d2
    base.append(d2)
    s = ''.join(map(str, base))
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:14]}"


if __name__ == "__main__":
    # teste rápido
    cpf = gerar_cpf_valido()
    cnpj = gerar_cnpj_valido()
    print(f"CPF sintético válido: {cpf} -> cpf_valido = {cpf_valido(cpf)}")
    print(f"CNPJ sintético válido: {cnpj} -> cnpj_valido = {cnpj_valido(cnpj)}")
    texto = f"Nome: Teste CPF {cpf} CNPJ {cnpj} tel (11) 99999-0000 email teste@email.com CEP 01310-100"
    for r in encontrar_pii_regex(texto):
        print(f"  {r['tipo']}: {r['valor']}")


def _dv_mod11(campo: str) -> int:
    """DV módulo 11 FEBRABAN: pesos 2..9 da direita pra esquerda; resto 0/1/10 → DV=1."""
    soma = 0
    peso = 2
    for dig in reversed(campo):
        soma += int(dig) * peso
        peso = peso + 1 if peso < 9 else 2
    resto = soma % 11
    return 1 if resto in (0, 1, 10) else 11 - resto


def gerar_linha_digitavel(valor_centavos: int, banco: str = "23793") -> str:
    """Gera linha digitável de 47 dígitos com os 4 DVs válidos (dataset sintético).
    Estrutura: c1(9)+dv1+c2(10)+dv2+c3(10)+dv3+dg(1)+c5(14) = 47."""
    import random
    c1 = banco[:3] + "9" + "".join(str(random.randint(0, 9)) for _ in range(5))  # 3 banco + 1 moeda(9=real) + 5 livres = 9
    c2 = "".join(str(random.randint(0, 9)) for _ in range(10))                # 10 dígitos
    c3 = "".join(str(random.randint(0, 9)) for _ in range(10))                # 10 dígitos
    c5 = f"{valor_centavos:014d}"                                              # valor 14 dígitos
    d1, d2, d3 = _dv_mod11(c1), _dv_mod11(c2), _dv_mod11(c3)
    dg = _dv_mod11(c1 + str(d1) + c2 + str(d2) + c3 + str(d3) + c5)            # DV geral sobre os 43 dígitos
    return c1 + str(d1) + c2 + str(d2) + c3 + str(d3) + str(dg) + c5


def linha_digitavel_valida(linha: str) -> bool:
    """Valida os 4 DVs da linha digitável de 47 dígitos. True = autêntica."""
    d = re.sub(r"\D", "", linha or "")
    if len(d) != 47:
        return False
    c1, dv1 = d[0:9], d[9]
    c2, dv2 = d[10:20], d[20]
    c3, dv3 = d[21:31], d[31]
    dg = d[32]
    c5 = d[33:47]
    if _dv_mod11(c1) != int(dv1): return False
    if _dv_mod11(c2) != int(dv2): return False
    if _dv_mod11(c3) != int(dv3): return False
    if _dv_mod11(d[0:32] + d[33:47]) != int(dg): return False  # DV geral sobre os 43 dígitos
    return True

