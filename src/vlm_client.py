"""
Cliente pro llama-server do VisionPsy2 (porta 8080).
Medição de latência em cada chamada. Temperatura 0 (greedy) para medir.
Suporta imagem + texto, saída JSON estruturada.
"""
import base64
import json
import time
import urllib.request

SERVER = "http://127.0.0.1:8080"
MODEL = "VisionPsy2-850M"


def img_para_base64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def chat(imagem_path: str | None, prompt: str, max_tokens: int = 600, temperature: float = 0.0) -> dict:
    """
    Chama o VLM. Retorna {conteudo, latencia_s, prompt_tokens, completion_tokens}.
    """
    content = []
    if imagem_path:
        b64 = img_para_base64(imagem_path)
        ext = imagem_path.rsplit(".", 1)[-1].lower()
        mime = "png" if ext == "png" else "jpeg"
        content.append({"type": "image_url", "image_url": {"url": f"data:image/{mime};base64,{b64}"}})
    content.append({"type": "text", "text": prompt})

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    data = json.dumps(payload).encode()
    req = urllib.request.Request(f"{SERVER}/v1/chat/completions", data=data, headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read())
    latencia = time.time() - t0

    conteudo = result["choices"][0]["message"]["content"]
    usage = result.get("usage", {})
    return {
        "conteudo": conteudo,
        "latencia_s": round(latencia, 2),
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
    }


def extrair_json(texto: str) -> dict | None:
    """Extrai o primeiro JSON válido do texto (tolera markdown code fence)."""
    texto = texto.strip()
    if texto.startswith("```"):
        texto = texto.split("```")[1]
        if texto.lower().startswith("json"):
            texto = texto[4:]
        texto = texto.strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        pass
    # tenta achar { ... } no meio
    inicio = texto.find("{")
    fim = texto.rfind("}")
    if inicio >= 0 and fim > inicio:
        try:
            return json.loads(texto[inicio:fim + 1])
        except json.JSONDecodeError:
            return None
    return None


PROMPT_PII_TILE = """Você está vendo um trecho (tile) de uma foto de documento brasileiro.
Liste TODAS as regiões de texto desta imagem que sejam dados pessoais sensíveis (PII):
nome completo, CPF, CNPJ, RG, endereço, telefone, email, conta bancária, chave PIX, placa de veículo, QR code.

Regras duras:
- Transcreva SOMENTE o que estiver legível. Se ilegível, marque como ILLEGIBLE — nunca chute, nunca complete padrão.
- bbox DEVE ser [x, y, largura, altura] em pixels, onde (x,y) é o canto superior esquerdo da região. NÃO use canto inferior direito. Exemplo: se o texto ocupa do pixel (100, 50) até (300, 80), o bbox é [100, 50, 200, 30].
- Responda APENAS em JSON válido, sem texto fora:
{"pii": [{"tipo": "cpf|cnpj|nome|endereco|telefone|email|conta|pix|placa|qr|outro", "texto_lido": "...", "bbox": [x, y, largura, altura], "confianca": 0.0-1.0}]}
Se não houver PII neste tile, retorne {"pii": []}.
"""

PROMPT_PII_GLOBAL = """Você está vendo a foto inteira de um documento (vista global, pode estar pequena).
Identifique onde ficam as regiões de texto (topo, meio, rodapé) e se há campos de documento (CPF, CNPJ, endereço, dados bancários).
Responda APENAS em JSON: {"layout": "descricao curta", "regioes_texto": [{"bbox": [x,y,w,h], "descricao": "..."}], "tem_pii_visivel": true|false}
"""

PROMPT_GOLPE = """Você está vendo um screenshot de uma conversa de WhatsApp/email ou app de banco.
Analise se há sinais de GOLPE/FRAUDE: urgência excessiva, pedido de código/PIN, link suspeito (domínio parecido com banco real mas diferente), QR code estranho, pedido de pagamento, remetente desconhecido pedindo ação imediata, comprovante adulterado.

Regras duras:
- Nunca dê veredito absoluto. Sempre em 3 níveis: "ok", "suspeito", "golpe_provavel", ou "nao_sei".
- Se não tiver certeza, responda "nao_sei".
- Aponte evidências específicas que viu na imagem.

Responda APENAS em JSON:
{"nivel": "ok|suspeito|golpe_provavel|nao_sei", "confianca": 0.0-1.0, "evidencias": [{"tipo": "texto|url|qr|remetente|imagem", "descricao": "...", "peso": 0.0-1.0}], "acao_sugerida": "..."}
"""


if __name__ == "__main__":
    import sys
    img = sys.argv[1] if len(sys.argv) > 1 else "dataset/teste_documento.png"
    r = chat(img, PROMPT_PII_GLOBAL)
    print(f"latência: {r['latencia_s']}s, tokens: {r['prompt_tokens']}→{r['completion_tokens']}")
    print(r["conteudo"][:1500])
