"""
Gera o vídeo demo (≤2min) com ffmpeg a partir de slides (PIL) + imagens dos outputs.
Estrutura (120s):
  0-15s  hook: problema + restrição (offline, sem nuvem)
  15-50s app1: tarja PII (original vs tarjado lado a lado)
  50-65s caso difícil: borrado → ILLEGIBLE + validador corrige
  65-90s app2: anti-golpe (pix falso → golpe_provável c/ evidência; legítimo → ok)
  90-105s app3: boleto divergente → "não pague"
  105-120s números (RESULTS) + ablação + repo/run.sh + CTA
"""
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SLIDES = os.path.join(BASE, "video_slides")
os.makedirs(SLIDES, exist_ok=True)

W, H = 1280, 720
BG = (15, 15, 25)
FG = (240, 240, 250)
ACCENT = (99, 102, 241)  # indigo
GREEN = (34, 197, 94)
RED = (239, 68, 68)
AMBER = (245, 158, 11)


def fonte(tamanho, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    if os.path.exists(path):
        return ImageFont.truetype(path, tamanho)
    return ImageFont.load_default()


def slide_texto(nome, titulo, linhas, cor_titulo=FG, duracao=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((60, 50), titulo, fill=cor_titulo, font=fonte(48, bold=True))
    y = 150
    for linha, tamanho, cor in linhas:
        d.text((60, y), linha, fill=cor, font=fonte(tamanho))
        y += tamanho + 18
    img.save(os.path.join(SLIDES, f"{nome}.png"))
    return nome


def slide_imagem_lado_a_lado(nome, img_esq, img_dir, label_esq, label_dir):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    esq = Image.open(img_esq).convert("RGB")
    dir_ = Image.open(img_dir).convert("RGB")
    # redimensionar pra caber metade
    nova_h = 480
    esq = esq.resize((int(esq.width * nova_h / esq.height), nova_h))
    dir_ = dir_.resize((int(dir_.width * nova_h / dir_.height), nova_h))
    img.paste(esq, (40, 120))
    img.paste(dir_, (W - 40 - dir_.width, 120))
    d.text((40, 60), label_esq, fill=FG, font=fonte(28, bold=True))
    d.text((W - 40 - dir_.width, 60), label_dir, fill=FG, font=fonte(28, bold=True))
    img.save(os.path.join(SLIDES, f"{nome}.png"))
    return nome


def main():
    slides = []
    # 0-15s hook
    slides.append(("01_hook", 15, slide_texto("01_hook", "Segurança no bolso — sem nuvem", [
        ("Você tira foto do comprovante e manda no WhatsApp.", 30, FG),
        ("Você recebe golpe de PIX falso todo dia.", 30, FG),
        ("", 20, FG),
        ("VisionPsy2-850M roda 100% no seu celular, offline.", 34, ACCENT),
        ("CPF, conta e QR nunca saem do aparelho.", 34, ACCENT),
        ("E antes de clicar ou pagar, o app te para.", 30, FG),
    ])))
    # 15-50s app1 tarja
    slides.append(("02_pii", 20, slide_imagem_lado_a_lado("02_pii",
        os.path.join(BASE, "dataset/docs_pii/limpo_001_comprovante.png"),
        os.path.join(BASE, "outputs/limpo_001_comprovante_tarjado.jpg"),
        "ORIGINAL (CPF, nome, endereço, QR visíveis)", "TARJADO (VisionPsy2 + OCR-guided)")))
    slides.append(("03_pii_texto", 15, slide_texto("03_pii_texto", "App 1 — tarja automática antes de compartilhar", [
        ("VLM lista o PII → Tesseract dá o bbox exato → regex BR valida dígito do CPF", 28, FG),
        ("tarja = retângulo preto sólido (nunca blur) + EXIF/GPS removido", 28, FG),
        ("recall (n=20 cada, +LoRA): limpo 1.00 · borrado 0.87 · confuso 0.90 — geral 0.922±0.215 (n=60)", 26, GREEN),
    ])))
    # 50-65s caso difícil
    slides.append(("04_dificil", 15, slide_texto("04_dificil", "Caso difícil: documento borrado", [
        ("VLM erra o CPF na foto tremida...", 30, AMBER),
        ("...o validador de dígito (módulo 11) corrige e tarja certo.", 30, GREEN),
        ("Campo ilegível → ILLEGIBLE, nunca chutado.", 30, FG),
        ("O app mostra ONDE o modelo erra — não inventa.", 28, FG),
    ], cor_titulo=AMBER)))
    # 65-90s app2 golpe
    slides.append(("05_golpe", 15, slide_imagem_lado_a_lado("05_golpe",
        os.path.join(BASE, "dataset/golpes/pix_000.png"),
        os.path.join(BASE, "dataset/golpes/legitimo_000.png"),
        "GOLPE (banco-do-brasil.xyz — Levenshtein 2)", "LEGÍTIMO")))
    slides.append(("06_golpe_texto", 10, slide_texto("06_golpe_texto", "App 2 — para antes de clicar/pagar", [
        ("nível: golpe_provável · evidência: domínio suspeito + urgência + pedido de código", 26, RED),
        ("4 níveis: ok / suspeito / golpe_provável / não_sei — nunca veredito absoluto", 26, FG),
        ("100% acurácia, FP=0 (n=270, 18 tipos incl. QR falso) — incl. 45/45 golpes ofuscados (zero-width/homóglifo) pegos", 26, GREEN),
    ])))
    # 90-105s app3 boleto
    slides.append(("07_boleto", 15, slide_texto("07_boleto", "App 3 — confere boleto antes de pagar", [
        ("VLM lê beneficiário/CNPJ/valor/vencimento do boleto", 28, FG),
        ("CNPJ validado pelo dígito verificador (módulo 11)", 28, FG),
        ("valor lido R$ 433,27 vs esperado R$ 150,00 → DIVERGENTE — não pague", 28, RED),
        ("a conferência aritmética pega o que o modelo erra", 26, FG),
    ])))
    # 105-120s números + CTA
    slides.append(("08_resultados", 15, slide_texto("08_resultados", "Resultados (results/RESULTS.md)", [
        ("PII: base 0.843 → +LoRA 0.922 ± 0.215 (n=60, seed=42)", 28, FG),
        ("  borrado 0.6375 → 0.8675 (LoRA, PASSOU) · golpe 1.00 FP=0 (n=270) · boleto 1.00 (n=45, DV FEBRABAN)", 26, GREEN),
        ("Ablação: completo+LoRA 0.922 → sem VLM 0.336 (modelo faz +0.59!)", 28, AMBER),
        ("LoRA treinado na Vast (custo $2.74, máq. destruída) — docs/TREINO_VAST.md", 26, FG),
        ("1 comando: ./run.sh — local, offline, sem chave · eu usaria hoje.", 30, ACCENT),
    ])))

    # montar vídeo com ffmpeg: cada slide com duração, concatena
    inputs = []
    concat = []
    for nome, dur, _ in slides:
        inputs += ["-loop", "1", "-t", str(dur), "-i", os.path.join(SLIDES, f"{nome}.png")]
        concat.append(f"[{len(concat)}:v]scale={W}:{H},setsar=1[v{len(concat)}]")
    n = len(slides)
    filter_complex = ",".join(concat) + f";{'{:.0f}'.format(0)}"  # placeholder
    # monta o filter direito
    parts = []
    for i in range(n):
        parts.append(f"[{i}:v]scale={W}:{H},setsar=1,format=yuv420p[v{i}]")
    join = "".join(f"[v{i}]" for i in range(n))
    filter_complex = ";".join(parts) + f";{join}concat=n={n}:v=1:a=0[vout]"
    cmd = ["ffmpeg", "-y"] + inputs + ["-filter_complex", filter_complex, "-map", "[vout]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", os.path.join(BASE, "demo_video.mp4")]
    print(" ".join(cmd[:10]), "...")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERRO ffmpeg:", r.stderr[-2000:])
    else:
        print(f"Vídeo gerado: {os.path.join(BASE, 'demo_video.mp4')}")
        dur = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(BASE, "demo_video.mp4")], capture_output=True, text=True)
        print(f"Duração: {dur.stdout.strip()}s")


if __name__ == "__main__":
    main()
