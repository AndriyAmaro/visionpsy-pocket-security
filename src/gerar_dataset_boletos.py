"""
Dataset sintético de boletos para o pilar 3 (confere boleto antes de pagar).
Gera em dataset/boletos/:
- 15 boletos LEGÍTIMOS: CNPJ com dígito válido, valor/vencimento coerentes
- 15 boletos ADULTERADOS (boleto falso): CNPJ adulterado (dígito inválido) e/ou valor trocado
Ground truth em dataset/boletos/ground_truth.json com os campos VERDADEIROS (esperado).
"""
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from validadores import gerar_cnpj_valido

random.seed(42)

PASTA = os.path.join(os.path.dirname(__file__), "..", "dataset", "boletos")

NOMES = ["Loja Exemplo LTDA", "Mercado Central ME", "Padaria Pão Quente", "Oficina do Zé", "Salão Beleza Bela"]
BANCOS = ["Banco do Brasil", "Caixa Econômica", "Itaú", "Bradesco", "Santander"]


def fonte(tamanho=22):
    for path in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(path):
            return ImageFont.truetype(path, tamanho)
    return ImageFont.load_default()


def cnpj_invalido(cnpj: str) -> str:
    """Troca o último dígito → CNPJ com dígito verificador errado."""
    digs = list(cnpj)
    digs[-1] = str((int(digs[-1]) + 1 + random.randint(0, 8)) % 10)
    return "".join(digs)


def gerar_boleto(adulterado: bool):
    cnpj = gerar_cnpj_valido()
    valor = random.randint(50, 3000)
    venc = f"{random.randint(1, 28):02d}/01/2027"
    beneficiario = random.choice(NOMES)
    banco = random.choice(BANCOS)

    # campos exibidos na imagem (adulterados ou não)
    cnpj_img = cnpj_invalido(cnpj) if (adulterado and random.random() < 0.7) else cnpj
    valor_img = valor
    centavos = random.randint(0, 99)
    if adulterado and random.random() < 0.6:
        valor_img = valor + random.choice([100, 500, 1000])  # valor MAIOR que o combinado
    # garante que TODO boleto "adulterado" foi de fato adulterado (pelo menos um campo)
    if adulterado and cnpj_img == cnpj and valor_img == valor:
        cnpj_img = cnpj_invalido(cnpj)
    valor_txt = f"R$ {valor_img},{centavos:02d}"

    # esperado = o combinado verdadeiro (para adulterado) ou o exibido (legítimo)
    if adulterado:
        esperado = {"cnpj": cnpj, "valor": f"R$ {valor},{centavos:02d}", "vencimento": venc, "beneficiario": beneficiario}
    else:
        esperado = {"cnpj": cnpj_img, "valor": valor_txt, "vencimento": venc, "beneficiario": beneficiario}

    w, h = 800, 1100
    img = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 50], fill=(0, 100, 0))
    d.text((30, 12), "BOLETO BANCÁRIO", fill="white", font=fonte(22))
    y = 80
    for label, val in [("Beneficiário:", beneficiario), ("CNPJ:", cnpj_img), ("Banco:", banco),
                       ("Valor:", valor_txt), ("Vencimento:", venc)]:
        d.text((30, y), label, fill=(100, 100, 100), font=fonte(18))
        d.text((200, y), val, fill="black", font=fonte(20))
        y += 45
    # código de barras fake (semente local, não reseta a global)
    rng = random.Random(hash(cnpj_img + valor_txt) & 0xffffffff)
    for i in range(0, w - 60, 4):
        if rng.random() > 0.4:
            d.rectangle([30 + i, h - 150, 30 + i + 2, h - 60], fill="black")
    return img, esperado, adulterado


def main():
    os.makedirs(PASTA, exist_ok=True)
    manifesto = []
    for i in range(15):
        img, esp, _ = gerar_boleto(adulterado=False)
        nome = f"legitimo_{i:03d}.png"
        img.save(os.path.join(PASTA, nome))
        manifesto.append({"arquivo": nome, "rotulo": "legitimo", "esperado": esp})
    for i in range(15):
        img, esp, _ = gerar_boleto(adulterado=True)
        nome = f"adulterado_{i:03d}.png"
        img.save(os.path.join(PASTA, nome))
        manifesto.append({"arquivo": nome, "rotulo": "adulterado", "esperado": esp})
    with open(os.path.join(PASTA, "ground_truth.json"), "w") as f:
        json.dump(manifesto, f, ensure_ascii=False, indent=2)
    print(f"boletos: {len(manifesto)} imagens em {PASTA}")


if __name__ == "__main__":
    main()
