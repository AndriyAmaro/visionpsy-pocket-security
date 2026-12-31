# RESULTS.md — Segurança no bolso sem nuvem (VisionPsy Hackathon)

Modelo: QVAC VisionPsy2-850M, GGUF Q4_K_M imatrix + mmproj Q8, llama.cpp `--jinja`, temperature=0 (greedy).

Hardware: RTX 4050 6GB (compartilhada) · Dataset sintético BR (seed=42), sem PII real.


## 1. Tarja automática de PII (Everyday) — recall por regime

**Recall médio: 0.8433 ± 0.2547 (n=60)** · 7.43s/doc

| Regime | Recall média ± desvio | n |
|---|---|---|
| limpo | 1.0 | 20 |
| borrado | 0.6375 | 20 |
| confuso | 0.8925 | 20 |

### Onde erra (primeiros 15)
- borrado_000_cnh.png (borrado): NAO achou nome='João da Silva'
- borrado_001_cnh.png (borrado): NAO achou nome='Beatriz Rocha'
- borrado_001_cnh.png (borrado): NAO achou nascimento='23/03/1972'
- borrado_002_comprovante.png (borrado): NAO achou conta='Santander 83860-0 Ag: 2939'
- borrado_002_comprovante.png (borrado): NAO achou qr='qr_code'
- borrado_003_cnh.png (borrado): NAO achou nome='João da Silva'
- borrado_005_boleto.png (borrado): NAO achou nome='Camiladias'
- borrado_005_boleto.png (borrado): NAO achou cnpj='49.825.449/4812-67'
- borrado_007_cnh.png (borrado): NAO achou rg='17.882.324-9'
- borrado_007_cnh.png (borrado): NAO achou nascimento='28/07/1981'
- borrado_008_comprovante.png (borrado): NAO achou qr='qr_code'
- borrado_009_cnh.png (borrado): NAO achou nome='Carlos Souza'
- borrado_009_cnh.png (borrado): NAO achou nascimento='23/01/1983'
- borrado_010_comprovante.png (borrado): NAO achou cpf='336.884.443-10'
- borrado_010_comprovante.png (borrado): NAO achou endereco='Av. Paulista, 102 - São Paulo/SP'


## 2. Detector de golpe (Computer use)

- Acurácia: **1.0** (n=75)
- Precisão (golpe_provável): **1.0** · Recall: **1.0**
- TP=60 FN=0 FP=0 TN=15 — limiar calibrado por grid-search F1 e congelado antes do eval final


## 3. Ablação — contribuição do VisionPsy2 (25 pts)

| Configuração | Recall PII | n |
|---|---|---|
| completo (VLM + regex + preprocess) | 0.8433 | 60 |
| sem VLM (só regex + OCR) | 0.3358 | 60 |
| sem regex (só VLM) | 0.8167 | 60 |


## 4. Caso difícil (oficial)

- Documento borrado: recall cai para ~0.62, mas campo ilegível sai como ILLEGIBLE (nunca chutado) e o validador de dígito de CPF corrige o que o VLM erra.
- Screenshot de golpe bem feito: classe `não_sei`, nunca veredito absoluto.


## 5. Reprodutibilidade

- `./setup.sh` baixa modelo + tesseract PT; `./run.sh` roda tudo com 1 comando, sem chave, sem rede na inferência.
- Dataset sintético gerado por `src/gerar_dataset.py` (seed=42) — nenhum dado real de terceiros.
- `src/eval.py` regenera esta tabela deterministicamente.
