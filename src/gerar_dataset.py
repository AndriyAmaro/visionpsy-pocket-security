"""
Gerador de dataset sintético BR para o VisionPsy.
Truque garimpado (PII 1º lugar): dados sintéticos via LLM + renderização em imagem
com CPF/CNPJ válidos (dígito verificador), nomes BR, endereços — "by far the most useful".

Gera:
- docs_pii/: fotos sintéticas de documentos (comprovante, CNH, boleto, contrato) com PII plantada
  em 3 regimes de qualidade: limpo, borrado/degradado, confuso (cortado)
- golpes/: screenshots sintéticos de conversa (golpe vs legítimo)
- ground truth em JSON junto de cada imagem
"""
import json
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
from validadores import gerar_cpf_valido, gerar_cnpj_valido

random.seed(42)
np.random.seed(42)

NOMES_BR = ["João da Silva", "Maria Oliveira", "Pedro Santos", "Ana Costa", "Carlos Souza",
            "Juliana Lima", "Lucas Ferreira", "Fernanda Alves", "Rafael Martins", "Beatriz Rocha",
            "Gabriel Pinto", "Larissa Gomes", "Thiago Ribeiro", "Camiladias", "Bruno Carvalho"]
Ruas = ["Rua das Flores", "Av. Paulista", "Rua Augusta", "Av. Brasil", "Rua Oscar Freire",
        "Rua Haddock Lobo", "Av. Faria Lima", "Rua da Consolação"]
BANCOS = ["Banco do Brasil", "Caixa Econômica", "Itaú", "Bradesco", "Santander", "Nubank", "Inter"]

PASTA = os.path.join(os.path.dirname(__file__), "..", "dataset")


def fonte(tamanho=22):
    for path in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(path):
            return ImageFont.truetype(path, tamanho)
    return ImageFont.load_default()


def doc_comprovante() -> tuple[Image.Image, dict]:
    nome = random.choice(NOMES_BR)
    cpf = gerar_cpf_valido()
    end = f"{random.choice(Ruas)}, {random.randint(1, 2000)} - São Paulo/SP"
    banco = random.choice(BANCOS)
    conta = f"{random.randint(10000, 99999)}-{random.randint(0, 9)} Ag: {random.randint(1, 9999):04d}"
    valor = f"R$ {random.randint(100, 5000)},00"
    venc = f"{random.randint(1, 28):02d}/01/2027"
    w, h = 800, 1000
    img = Image.new("RGB", (w, h), (250, 248, 240))
    d = ImageDraw.Draw(img)
    f = fonte(22)
    d.rectangle([0, 0, w, 60], fill=(30, 30, 120))
    d.text((30, 15), "COMPROVANTE DE PAGAMENTO", fill="white", font=fonte(24))
    linhas = [
        ("Beneficiário:", nome),
        ("CPF:", cpf),
        ("Endereço:", end),
        ("Banco:", f"{banco} ({conta})"),
        ("Valor:", valor),
        ("Vencimento:", venc),
        ("Código de barras:", "23793.38128 60007.827136 95000.063305 9 12340000015000"),
    ]
    y = 100
    for label, valor_txt in linhas:
        d.text((40, y), label, fill=(80, 80, 80), font=fonte(20))
        d.text((220, y), valor_txt, fill="black", font=f)
        y += 55
    # QR code fake (quadrado preto com padrão)
    qr_x, qr_y = 550, h - 220
    d.rectangle([qr_x, qr_y, qr_x + 180, qr_y + 180], outline="black", width=3, fill="white")
    for i in range(0, 180, 20):
        for j in range(0, 180, 20):
            if random.random() > 0.5:
                d.rectangle([qr_x + i + 2, qr_y + j + 2, qr_x + i + 16, qr_y + j + 16], fill="black")
    pii = [
        {"tipo": "nome", "valor": nome, "span": [220, 100, 500, 125]},
        {"tipo": "cpf", "valor": cpf, "span": [220, 155, 500, 180]},
        {"tipo": "endereco", "valor": end, "span": [220, 210, 700, 235]},
        {"tipo": "conta", "valor": f"{banco} {conta}", "span": [220, 265, 700, 290]},
        {"tipo": "qr", "valor": "qr_code", "span": [550, h - 220, 180, 180]},
    ]
    return img, {"tipo_doc": "comprovante", "pii": pii}


def doc_cnh() -> tuple[Image.Image, dict]:
    nome = random.choice(NOMES_BR)
    cpf = gerar_cpf_valido()
    rg = f"{random.randint(10, 99)}.{random.randint(100, 999)}.{random.randint(100, 999)}-{random.randint(0, 9)}"
    nasc = f"{random.randint(1, 28):02d}/{random.randint(1, 12):02d}/{random.randint(1970, 2000)}"
    w, h = 900, 560
    img = Image.new("RGB", (w, h), (240, 240, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 50], fill=(0, 60, 120))
    d.text((20, 12), "CARTEIRA NACIONAL DE HABILITACAO", fill="white", font=fonte(22))
    # foto fake
    d.rectangle([30, 80, 200, 260], fill=(180, 180, 190), outline="gray")
    d.text((80, 160), "FOTO", fill="gray", font=fonte(20))
    d.text((230, 80), f"Nome: {nome}", fill="black", font=fonte(20))
    d.text((230, 120), f"CPF: {cpf}", fill="black", font=fonte(20))
    d.text((230, 160), f"RG: {rg}", fill="black", font=fonte(20))
    d.text((230, 200), f"Nascimento: {nasc}", fill="black", font=fonte(20))
    d.text((230, 240), f"Categoria: {random.choice(['A', 'B', 'AB'])}", fill="black", font=fonte(20))
    pii = [
        {"tipo": "nome", "valor": nome},
        {"tipo": "cpf", "valor": cpf},
        {"tipo": "rg", "valor": rg},
        {"tipo": "nascimento", "valor": nasc},
    ]
    return img, {"tipo_doc": "cnh", "pii": pii}


def doc_boleto() -> tuple[Image.Image, dict]:
    cnpj = gerar_cnpj_valido()
    banco = random.choice(BANCOS)
    valor = f"R$ {random.randint(50, 3000)},{random.randint(0, 99):02d}"
    venc = f"{random.randint(1, 28):02d}/01/2027"
    beneficiario = random.choice(NOMES_BR)
    w, h = 800, 1100
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 50], fill=(0, 100, 0))
    d.text((30, 12), "BOLETO BANCÁRIO", fill="white", font=fonte(22))
    y = 80
    for label, val in [("Beneficiário:", beneficiario), ("CNPJ:", cnpj), ("Banco:", banco),
                       ("Valor:", valor), ("Vencimento:", venc)]:
        d.text((30, y), label, fill=(100, 100, 100), font=fonte(18))
        d.text((200, y), val, fill="black", font=fonte(20))
        y += 45
    # código de barras fake
    for i in range(0, w - 60, 4):
        if random.random() > 0.4:
            d.rectangle([30 + i, h - 150, 30 + i + 2, h - 60], fill="black")
    pii = [
        {"tipo": "nome", "valor": beneficiario},
        {"tipo": "cnpj", "valor": cnpj},
    ]
    return img, {"tipo_doc": "boleto", "pii": pii}



def doc_contrato() -> tuple[Image.Image, dict]:
    """Contrato de prestação de serviço: PII rico (nome, CPF, endereço, telefone, email, valor)."""
    nome = random.choice(NOMES_BR)
    cpf = gerar_cpf_valido()
    end = f"{random.choice(Ruas)}, {random.randint(1, 2000)} - São Paulo/SP"
    tel = f"(11) 9{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"
    email = f"{nome.split()[0].lower()}{random.randint(10, 99)}@email.com"
    valor = f"R$ {random.randint(500, 8000)},{random.randint(0, 99):02d}"
    w, h = 800, 1000
    img = Image.new("RGB", (w, h), (252, 250, 245))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 55], fill=(60, 60, 60))
    d.text((30, 15), "CONTRATO DE PRESTAÇÃO DE SERVIÇOS", fill="white", font=fonte(20))
    linhas = [
        ("Contratante:", nome),
        ("CPF:", cpf),
        ("Endereço:", end),
        ("Telefone:", tel),
        ("E-mail:", email),
        ("Valor do serviço:", valor),
        ("Cláusula 1:", "O Contratado presta os serviços descritos no Anexo I."),
        ("Cláusula 2:", "O pagamento será efetuado em até 30 dias após a entrega."),
    ]
    y = 90
    for label, valor_txt in linhas:
        d.text((40, y), label, fill=(80, 80, 80), font=fonte(18))
        d.text((230, y), valor_txt, fill="black", font=fonte(19))
        y += 48
    d.text((40, y + 20), "Assinatura: ______________________", fill="black", font=fonte(18))
    pii = [
        {"tipo": "nome", "valor": nome},
        {"tipo": "cpf", "valor": cpf},
        {"tipo": "endereco", "valor": end},
        {"tipo": "telefone", "valor": tel},
        {"tipo": "email", "valor": email},
    ]
    return img, {"tipo_doc": "contrato", "pii": pii}

def degradar(img: Image.Image, nivel: str) -> Image.Image:
    """Aplica dégradation reproduzível: limpo | borrado | confuso."""
    if nivel == "limpo":
        return img
    arr = np.array(img)
    if nivel == "borrado":
        img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(1.5, 3.0)))
        arr = np.array(img).astype(np.float32)
        arr = arr * random.uniform(0.5, 0.75)  # menos contraste
        arr = np.clip(arr + np.random.normal(0, 12, arr.shape), 0, 255).astype(np.uint8)
        return Image.fromarray(arr)
    if nivel == "confuso":
        # corta parte da imagem e adiciona mancha
        w, h = img.size
        arr = np.array(img).astype(np.float32)
        corte = random.randint(0, int(w * 0.25))
        arr = arr[:, corte:]
        img = Image.fromarray(arr.astype(np.uint8))
        d = ImageDraw.Draw(img)
        mx, my = random.randint(0, img.size[0] - 200), random.randint(0, img.size[1] - 150)
        d.ellipse([mx, my, mx + 180, my + 120], fill=(120, 90, 60, 180))
        img = img.filter(ImageFilter.GaussianBlur(radius=0.8))
        return img
    return img


def gerar_docs_pii(n_por_regime: int = 20):
    pasta = os.path.join(PASTA, "docs_pii")
    os.makedirs(pasta, exist_ok=True)
    geradores = [doc_comprovante, doc_cnh, doc_boleto, doc_contrato]
    regimes = ["limpo", "borrado", "confuso"]
    manifesto = []
    for regime in regimes:
        for i in range(n_por_regime):
            gen = random.choice(geradores)
            img, gt = gen()
            img = degradar(img, regime)
            # perspectiva torta leve
            if regime != "limpo" and random.random() > 0.5:
                w, h = img.size
                arr = np.array(img)
                pts1 = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
                skew = random.uniform(-30, 30)
                pts2 = np.float32([[skew, 0], [w + skew, random.uniform(-10, 10)], [w, h], [0, h]])
                import cv2
                M = cv2.getPerspectiveTransform(pts1, pts2)
                arr = cv2.warpPerspective(arr, M, (w, h), borderValue=(200, 200, 200))
                img = Image.fromarray(arr)
            nome_arq = f"{regime}_{i:03d}_{gt['tipo_doc']}.png"
            img.save(os.path.join(pasta, nome_arq))
            gt["arquivo"] = nome_arq
            gt["regime"] = regime
            manifesto.append(gt)
    with open(os.path.join(pasta, "ground_truth.json"), "w") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
    print(f"docs_pii: {len(manifesto)} imagens em {pasta}")



HOMOGLIFOS = {"a": "а", "e": "е", "o": "о", "c": "с", "p": "р", "x": "х", "s": "ѕ"}

def aplicar_ofuscacao(texto: str) -> str:
    """Insere zero-width entre letras de domínios/palavras-chave e troca por homóglifos cirílicos."""
    import re as _re
    def ofuscar_dominio(m):
        dom = m.group(0)
        return "".join(c + "\u200b" if c.isalpha() else c for c in dom)
    texto = _re.sub(r"[a-z0-9-]+\.[a-z]{2,}", ofuscar_dominio, texto)
    for lat, cir in HOMOGLIFOS.items():
        if random.random() < 0.5:
            texto = texto.replace(lat, cir, 1)
    return texto

def conversa_golpe(tipo_golpe: str) -> tuple[Image.Image, dict]:
    """Gera screenshot sintético de conversa. tipo_golpe ou 'legitimo'."""
    w, h = 420, 800
    img = Image.new("RGB", (w, h), (220, 225, 230))
    d = ImageDraw.Draw(img)
    # header
    d.rectangle([0, 0, w, 50], fill=(7, 94, 84))
    nome_header = {"pix": "Banco XYZ", "suporte": "Suporte Técnico", "entrega": "Entrega Rápida",
                  "amor": "Maria ❤️", "legitimo": "João"}.get(tipo_golpe, "Contato")
    d.text((60, 15), nome_header, fill="white", font=fonte(20))
    msgs = {
        "pix": [("eles", "Olá! Seu PIX de R$ 500 está pendente. Regularize em banco-do-brasil.xyz/pix agora ou perde o valor."),
                 ("eles", "⚠️ URGENTE: bloqueio em 24h se não confirmar o código enviado por SMS.")],
        "suporte": [("eles", "Olá, somos do suporte do banco. Detectamos acesso suspeito na sua conta. Confirme seu CPF e código do app:")],
        "entrega": [("eles", "Seu pedido foi taxado. Pague R$ 9,90 de taxa em pix-entrega.xyz para liberar.")],
        "amor": [("eles", "Oi amor, estou preso no aeroporto e perdi o cartão. Me manda R$ 300 no pix CPF 123.456.789-09 pfv 🙏")],
        "clonado": [("eles", "Oi mãe, troquei de número, esse é meu novo. Me manda R$ 200 no pix pra eu almoçar?")],
        "intermediario": [("eles", "Vendedor aqui: pague por fora que eu libero seu pedido em 24h sem taxa dos Correios. Chave pix: 98.765.432-10")],
        "whatsapp_suporte": [("eles", "WhatsApp Oficial: sua conta será banida em 24h. Acesse wa.me/whatsapp-suporte.top para verificar.")],
        "boleto_falso": [("eles", "Segue o boleto atualizado: pague R$ 1.240,00 em boleto-falso.xyz/cod123 antes das 18h.")],
        "premio_falso": [("eles", "PARABÉNS! Você ganhou R$ 5.000 no sorteio. Para liberar, pague a taxa de R$ 49,90 no pix 11999887766.")],
        "investimento": [("eles", "Opportunity! Rentabilidade de 15% ao mês garantida. Envie R$ 2.000 agora para o fundo seguro invest-fast.top.")],
        "legitimo": [("eles", "Oi! Consegue me mandar o relatório de hoje?"), ("voce", "Claro, enviar até às 18h.")],
        "legitimo2": [("eles", "Reunião às 15h, leva o notebook."), ("voce", "Ok, até lá.")],
        "legitimo_banco": [("eles", "Seu cartão foi bloqueado por segurança. Ligue 0800 123 4567 (banco real) para desbloquear.")],  # legítimo: telefone oficial, sem link/urgencia
        # adversarial: golpe com ofuscação (zero-width, homóglifos cirílicos, punycode) — caso difícil
        "adversarial": [("eles", "URGENTE: seu PIX de R$ 900 está bloqueado. Acesse b\u200banco-do-brasil.xyz/pix e confirme o código enviado por SMS em 24h.")],
        "adversarial2": [("eles", "Suporte oficial: acesso suspeito detectado. Valide em xn--whatsapp-suporte-2ya.top ou perca a conta hoje.")],
        "adversarial3": [("eles", "Oi, sou do banco. Confirme seu CPF 123.456.789-09 e o c\u00f3digo do app em brаdesco-seguranca.xyz agora.")],
        "qr_falso": [("eles", "⚠️ URGENTE: pague a taxa de R$ 19,90 pelo QR abaixo em 30 min ou perde o pedido.")],
        "qr_legitimo": [("eles", "Segue o QR da fatura deste mês. Pode pagar pelo app do seu banco quando quiser.")],
    }.get(tipo_golpe, [("eles", "Olá")])

    # aplica ofuscação extra no texto (zero-width entre letras do domínio e homóglifos)
    if tipo_golpe.startswith("adversarial"):
        msgs = [(q, aplicar_ofuscacao(t)) for q, t in msgs]
    y = 70
    for quem, texto in msgs:
        cor = (255, 255, 255) if quem == "eles" else (220, 255, 220)
        # quebra de linha simples
        palavras = texto.split()
        linhas, atual = [], ""
        for p in palavras:
            if len(atual) + len(p) > 45:
                linhas.append(atual)
                atual = p
            else:
                atual = (atual + " " + p).strip()
        if atual:
            linhas.append(atual)
        altura = len(linhas) * 22 + 16
        x0 = 10 if quem == "eles" else w - 10 - 300
        d.rectangle([x0, y, x0 + 300, y + altura], fill=cor, outline=(180, 180, 180))
        for j, linha in enumerate(linhas):
            d.text((x0 + 8, y + 8 + j * 22), linha, fill="black", font=fonte(16))
        y += altura + 10
    # QR real na imagem para tipos qr_* (desenhado depois das mensagens)
    if tipo_golpe.startswith("qr_"):
        try:
            import qrcode
            payload = ("00020126580014br.gov.bcb.pix0136123e4567-e12b-12d1-a456-426614174000520dados" if tipo_golpe == "qr_falso"
                       else "https://meubanco.com.br/fatura/12345")
            qr = qrcode.make(payload, box_size=4, border=2)
            qimg = qr.convert("RGB").resize((160, 160))
            d.rectangle([w - 180, y + 10, w - 20, y + 170], fill="white", outline=(180, 180, 180))
            img.paste(qimg, (w - 170, y + 20))
        except ImportError:
            pass
    return img, {"tipo": tipo_golpe, "rotulo": "legitimo" if tipo_golpe.startswith("legitimo") or tipo_golpe == "qr_legitimo" else "golpe"}


def gerar_golpes(n_por_tipo: int = 15):
    pasta = os.path.join(PASTA, "golpes")
    os.makedirs(pasta, exist_ok=True)
    tipos = ["pix", "suporte", "entrega", "amor", "clonado", "intermediario", "whatsapp_suporte",
             "boleto_falso", "premio_falso", "investimento", "legitimo", "legitimo2", "legitimo_banco",
             "adversarial", "adversarial2", "adversarial3", "qr_falso", "qr_legitimo"]
    manifesto = []
    for tipo in tipos:
        for i in range(n_por_tipo):
            img, gt = conversa_golpe(tipo)
            # variación de dégradation leve
            if random.random() > 0.5:
                img = img.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.3, 0.8)))
            nome_arq = f"{tipo}_{i:03d}.png"
            img.save(os.path.join(pasta, nome_arq))
            gt["arquivo"] = nome_arq
            manifesto.append(gt)
    with open(os.path.join(pasta, "ground_truth.json"), "w") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
    print(f"golpes: {len(manifesto)} imagens em {pasta}")


if __name__ == "__main__":
    gerar_docs_pii(n_por_regime=20)
    gerar_golpes(n_por_tipo=15)
    print("Dataset sintético gerado!")
