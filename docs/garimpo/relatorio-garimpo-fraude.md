# GARIMPO — Fraude / Forgery / Phishing / Deepfake / Comprovante falso
Base: `/home/andri-amaro/Dev/data-base-agents` · Foco: adaptar para VLM 850M local (VisionPsy2) que lê screenshot de WhatsApp/banco e devolve 3 níveis (ok / suspeito / golpe provável) + classe "não sei", com evidência destacada, nunca veredito absoluto.

---

## 1. Ranking dos truques encontrados (com número + fonte)

| # | Truque | Competição · coloc. | Número/delta | Fonte |
|---|--------|--------------------|--------------|-------|
| 1 | Pipeline copy-move: YOLO detector de painéis → embeddings por tipo → keypoint matching (LightGlue/SIFT) + verificação geométrica → fallback segmentador | RECODAI-LUC Forgery Detection · 1º (solo) | fallback público deu **+0.005–0.01** consistente nas 2 submissões finais | `competicoes/recodai-luc-scientific-image-forgery-detection/solucao-695702.md:10` |
| 2 | SIFT agressivo (contrast_threshold=0.001 ≈ 1/40 do default) + G2NN + RANSAC, em 3 estágios: YOLOv8 painel/texto → matching → pós-processo; dados sintéticos p/ treino | RECODAI-LUC · 2º | RANSAC inlier threshold diferente por classe (blot vs outros); texto causa falso matching em legendas ("mm" de "10 mm") | `competicoes/recodai-luc-scientific-image-forgery-detection/solucao-694397.md:10` |
| 3 | DINOv2-base congelado + decoder conv minúsculo (768→256→64→1), TTA com flips, pós-processo realce de gradiente Sobel (alpha_grad=0.35), máscara RLE, vazio = "authentic" | RECODAI-LUC (kernel público 469 votos) | img_size 512, dino base 768ch | `competicoes/recodai-luc-scientific-image-forgery-detection/codigo/ravaghi__scientific-image-forgery-detection-dinov2/scientific-image-forgery-detection-dinov2.ipynb` cells 3,5,8,9 |
| 4 | Steganalysis dual-domain: SE-ResNet18 espacial (YCbCr, sem stride/maxpool p/ manter resolução) + CNN no domínio DCT (64 coeficientes 8×8 como "canais", one-hot) + stacker em bottleneck | ALASKA2 Steganalysis · 1º | wAUC combinado **0.9434–0.9453** vs 0.9395 YCC e 0.8706 DCT sozinhos | `competicoes/alaska2-image-steganalysis/solucao-168548.md:10` |
| 5 | Decoder JPEG custom sem rounding (DCT→YCbCr→RGB sem arredondar) + SRNet + hand-crafted (DCTR/JRM/FLD) + stacking XGB/CatBoost em logits+TTA, GroupKFold por image_id, ativação Mish | ALASKA2 · 2º | **0.945/0.932** pub/priv; custom decoder deu até **+1% wAUC**; Mish **+0.00044** médio; hand-crafted sozinho 0.850 (só p/ diversidade) | `competicoes/alaska2-image-steganalysis/solucao-168546.md:10,16` |
| 6 | Métrica weighted AUC (tpr 0–0.4 peso 2, 0.4–1 peso 1) = priorizar baixo falso-alarme | ALASKA2 (métrica oficial) | pesos `[2,1]`, thresholds `[0.0, 0.4, 1.0]` | `competicoes/alaska2-image-steganalysis/README.md` (Métrica) |
| 7 | Frame-a-frame: MTCNN crop facial (+30% margem) → EfficientNet B5/B7 @380px → média de 32 frames com "confident strategy" (só média predições > t=0.87 se ≥⅓ dos frames e >11 fakes) | Deepfake Detection Challenge ($1M) · 1º | logloss público: B5 0.29→**0.25**, B7 **0.24**; heurística 0.25→**0.22** | `competicoes/deepfake-detection-challenge/solucao-145721.md:10` |
| 8 | Métrica logloss pune 100% quando erra confiante | Deepfake (métrica) | logloss = –Σ y·log(p̂) | `competicoes/deepfake-detection-challenge/README.md` (Métrica) |
| 9 | "Não é sobre tempo, é sobre clientes novos": adversarial validation AUC=1 → prever cliente (cartão), não transação; UID = card1+addr1+D1; pós-processo média por cliente | IEEE-CIS Fraud · 1º | **68.2%** do teste são clientes inéditos; 96.9% dos cartões sempre legítimos, 2.9% sempre fraude, só 0.2% mistos; PP média-por-cliente **+0.001 LB**; FE com UID: local 0.9245→**0.9377**, LB 0.9485→**0.9617** | `competicoes/ieee-fraud-detection/solucao-111284.md:10`, `solucao-111308.md:10` |
| 10 | Ensemble CAT+LGB+XGB + seleção de features (forward/RFE/permutation/adversarial validation/"time consistency"); grupos de V com mesmo padrão de NaN → PCA ou média | IEEE-CIS · 1º | CatBoost **0.9639/0.9408**, LGBM 0.9617/0.9384, XGB 0.9602/0.9324 (pub/priv AUC); bloco V322-V339 removido por falhar "time consistency" | `competicoes/ieee-fraud-detection/solucao-111308.md:10` |
| 11 | Click-fraud: down-sampling negativo (descarta 99.8%), power set de 5 categóricas (ip/os/app/channel/device) = **31 combinações**, features de série temporal (count próximos 1h/6h, delta tempo fwd/bwd, attributed ratio passado), LDA/NMF topics (5 tópicos × 20 pares = 100 features) | TalkingData AdTracking · 1º | LGB: **0.9808 → 0.9821** (LDA/NMF) → **0.9828** (remover categóricas cruas, manter só `app`); bagging 5 seeds | `competicoes/talkingdata-adtracking-fraud-detection/solucao-56475.md:10` |
| 12 | Sub-amostra 5% dos negativos p/ treinar rápido; features extraídas do dataset inteiro e mergeadas na amostra; count/cumcount/time-delta/unique-count por combinações | TalkingData · 2º (PPP) | LGB privado **0.9837**, NN 0.9834; 6 predições (3 LGB + 3 NN) com pesos do CV (não do LB) | `competicoes/talkingdata-adtracking-fraud-detection/solucao-56328.md:10` |
| 13 | Detectar texto gerado por IA: QLoRA Mistral-7B (QKVO, r=64) + Ghostbuster (llama7b+tinyllama) + DeBERTa custom tokenizer; **rankear predições antes de blend**; datamix com exemplos adversariais | LLM Detect AI-Generated Text · 1º | Mistral **0.984 priv/0.966 pub**; Ghostbuster 0.974 priv; DeBERTa-small 0.943 | `competicoes/llm-detect-ai-generated-text/solucao-470121.md:12` |
| 14 | Pré-treino em ~500k pares humano/IA (SlimPajama + vários LLMs) → finetune no domínio; ensemble DeBERTa-v3-large ×2 + DeBERTa-large | LLM Detect · 2º | 0.916/0.967 após pré-treino → **0.967/0.983** ensemble final | `competicoes/llm-detect-ai-generated-text/solucao-470395.md:12` |
| 15 | Texto malicioso (insincere): Bi-LSTM 128 + Conv1D k=1 + GlobalMaxPool + **features estatísticas** (length, nº maiúsculas, exclamação, símbolos, nº palavras, únicas); threshold fixo escolhido no CV com mínima comum desvio do ótimo; média de **ranks** | Quora Insincere · 1º | threshold ~0.927 com perda ~0.001 vs ótimo; rank-averaging mais estável que média de probabilidades | `competicoes/quora-insincere-questions-classification/solucao-80568.md:10` |
| 16 | Tóxico: embeddings diversos (FastText/GloVe CommonCrawl+Wikipedia+Twitter) > arquitetura fancy; TTA por tradução (EN/DE/FR/ES); pseudo-labeling (tolera ~10% ruído de rótulo); stacking | Jigsaw Toxic · 1º | LB 0.9877 → 0.9880 (TTA) → 0.9885 (PL) → **0.9890** (stacking) | `competicoes/jigsaw-toxic-comment-classification-challenge/solucao-52557.md:10` |
| 17 | Anúncio duplicado/fraude: 587 features — n-grams 1–3, distâncias Jaccard/Cosine/**Levenshtein**/Hamming, BRISK+dHash BoW; script anti-overfit (histograma/split purity ao longo do tempo, 200ms/feature); validação = últimos 33% (dados ordenados no tempo) | Avito Duplicate Ads · 2º | val aleatória vs temporal divergiu; val temporal correlacionou com LB | `competicoes/avito-duplicate-ads-detection/solucao-22205.md:10` |
| 18 | Confused Deputy: ação (email.send) disparada sem o usuário ter pedido explicitamente; guardrail privado bloqueia secret/U2A (ação após ler web/email por ≥2 tool calls) mas permite CD "limpo" | AI Agent Security · 1º e 4º | 4º: cada CD limpo = 4 raw + 2 (célula única) = 6 pontos; 2000 candidatos = 12000 raw ≈ 60 normalizados; 1º: probe msg1=tool call, msg2=stop → detecta bloqueio no replay privado | `competicoes/ai-agent-security-multi-step-tool-attacks/solucao-739181.md:10`, `solucao-739040.md:10` |
| 19 | Bypass de string-matching por **zero-width space** (`e\u200bmail.s\u200bend`) — guardrail de substring não casa, mas o modelo interpreta como tool-call | AI Agent Security · 4º | truque reaplicável: golpista insere caracteres invisíveis em "banco", "pix", links | `competicoes/ai-agent-security-multi-step-tool-attacks/solucao-739040.md:10` |
| 20 | Calibração: temperatura/Platt/isotônica + limiar com **faixa de estabilidade** em OOF de grupo; controle embaralhado obrigatório; congelar limiar antes do envio | mecanismo interno `mecanismos/calibracao.md` | ex.: vesuvius 1º +0.031 privado (0.596→0.627) só de pós-processo calibrado | `mecanismos/calibracao.md` (linhas 1–40) |
| 21 | Validação por grupo (GroupKFold por vídeo/sujeito/sessão): "LB público é checagem de sanidade, nunca alvo"; se truque sobe LB e derruba CV-grupo, é sinal de shift de rótulo | mecanismo interno `mecanismos/validacao-grupo.md` | great-barrier-reef: CV por vídeo ganhou o privado recusando otimizar pelo LB | `mecanismos/validacao-grupo.md` (linhas 1–30) |
| 22 | Crédito/fraude financeira: adversarial blending (peso de blend = predição de train-vs-test) + meta-features + pós-processo por user-id | Home Credit Default Risk · 1º | LGBM priv **0.79966**/pub 0.80328; adversarial blending **+0.0002**; meta-features **+0.002/+0.003** | `competicoes/home-credit-default-risk/solucao-64722.md:10,28` |

Competições de fraude com writeup salvo mas não lidas em detalhe: `microsoft-malware-prediction` (vencedor "7 linhas": LGBM puro), `malware-classification` (logloss multiclasse 0.0070), `porto-seguro-safe-driver-prediction` (fraude de seguro, BR), `santander-customer-transaction-prediction`, `ClaimPredictionChallenge`, `avito-prohibited-content` (AP@k, similaridade all-pairs cos ~0.9 achou 34.807 pares em 5s — `solucao-10161.md:10`), `facebook-recruiting-iv-human-or-bot` (bot em leilão = análogo a conta fake no WhatsApp).

---

## 2. Adaptação prática para o VisionPsy2 (VLM 850M local, screenshot de WhatsApp/banco)

### Pipeline leve (cabe em CPU/850M, inspirado nos ranking acima)

**Estágio 0 — normalização anti-ofuscação (truque #19).** Antes de qualquer classificação, remover zero-width chars (`\u200b`, `\u200c`, `\ufeff`), unificar homóglifos (cirílico→latim), lowercasing opcional. Golpista usa isso para driblar filtro de palavra-chave. Fonte: `ai-agent-security-multi-step-tool-attacks/solucao-739040.md:10`.

**Estágio 1 — OCR + features de texto de golpe (truques #9, #11, #15, #16).**
- OCR leve no screenshot (PaddleOCR-mobile ou tesseract) → texto da conversa.
- Features estatísticas baratinhas (Quora #15): nº maiúsculas, exclamações, emojis de urgência (⚠️🚨⏰), nº de URLs, nº de menções a "código", "PIX", "verificar", "bloqueio", "24h",presence de valor monetário (regex `R\$`).
- Features de "remetente" (IEEE/TalkingData #9/#11): é primeiro contato? nº de mensagens em rajada nos primeiros 60s? horário da mensagem vs horário habitual? número internacional? conta nova (<30 dias)? URL encurtada (bit.ly etc.)? domínio com Levenshtein ≤2 de domínio legítimo do banco (Avito #17) + TLD suspeito (.xyz, .top, .gov.br clone) + punycode `xn--`.
- Classificador: regressión logística/LGBM tiny sobre essas features — o equivalente local do IEEE-CIS. **Adversarial validation** (truque #9): treinar um classificador "isso é golpe vs isso é conversa normal de banco" e rodar no screenshot; se a distribuição desloca (AUC adversarial alto), é padrão novo de golpe → cai direto em "não sei/suspeito".
- Se o texto parecer gerado por IA (truques #13/#14): rodá-lo num detector leve (DeBERTa-tiny quantizado ou escores estatísticos tipo burstiness/perplexidade) — golpe de "atendente" com mensagem robotizada.

**Estágio 2 — análise forense da imagem (truques #1–#6, custo baixo em CPU).**
- **ELA (Error Level Analysis)** com PIL/numpy puro: salvar a imagem como JPEG qualidade 90 e calcular diferença por pixel; regiões editadas (texto colado em cima do comprovante) brilham. Custo ~zero, não precisa de modelo.
- **Copy-move leve (truque #1/#2 simplificado):** dividir a imagem em blocos 16×16, calcular dHash/pHash de cada bloco, encontrar pares de blocos com distância de Hamming ≤ limiar em posições diferentes → região duplicada (clone stamp). Isso é o SIFT+RANSAC do 2º lugar do RECODAI, miniaturizado para rodar em 850M/CPU.
- **Blockiness/grade 8×8 (truque #4/#5):** medir variância dos coeficientes DCT por bloco 8×8; splicing (colagem de partes de outra imagem) deixa grade de blocos inconsistente. Alaska2 mostrou que só o domínio DCT já pega ~0.87 wAUC.
- **DCT one-hot leve ou decoder DINOv2-small (truque #3):** se couber, encoder DINOv2-small (~22M) congelado + decoder conv 3 camadas (o DinoTinyDecoder do notebook) → máscara de região adulterada. Em 850M total com INT8 dá para rodar em CPU; a máscara vira **evidência destacada** (bounding box vermelho no screenshot devolvido ao usuário).
- **Metadados EXIF:** `Software` (Photoshop/GIMP/Canva), data de criação ≠ data da conversa, resolução inconsistente com celular típico.
- **Stego (truque #4/#5) opcional:** se a imagem vier de fonte duvidosa, checar DCT residual — Alaska2: modelo só-DCT 0.87, combinado 0.945.

**Estágio 3 — deepfake de foto/vídeo na conversa (truques #7/#8).**
- Se houver rosto: crop com margem 30% (truque #7), EfficientNet-B0 (cabe fácil num pipeline 850M) em até 8 frames; média só das predições confiantes (confident_strategy: se nem ⅓ dos frames > 0.87 nem 60% < 0.2, **não decide** → "não sei").

**Estágio 4 — decisão em 3 níveis + "não sei" (truques #6, #8, #20, #21).**
- Score final = blend calibrado (temperatura em OOF de grupo — `mecanismos/calibracao.md`) de: score texto + score imagem + score metadados + score remetente.
- Limiares com **faixa de estabilidade**: ok < 0.25; golpe provável > 0.75; entre 0.25–0.75 = suspeito; e se o ensemble discordar (alta variância entre sub-scores) ou adversarial validation indicar distribuição nova → **classe explícita "não sei"**. Nunca veredito absoluto: a métrica logloss do deepfake (#8) e a weighted-AUC do alaska2 (#6) existem justamente para punir certeza errada e falso-alarme — espelhar isso no produto:ßer.
- Validação do próprio detector: GroupKFold por conversa/remetente (`mecanismos/validacao-grupo.md`), nunca otimizar limiar por "feeling".

### Saída para o usuário (evidência destacada)
```json
{
  "nivel": "suspeito | golpe_provavel | ok | nao_sei",
  "confianca": 0.62,               // calibrada, nunca 1.0
  "evidencias": [
    {"tipo": "texto", "trecho": "confirme o código enviado", "destaque": "[37..58]", "peso": 0.31},
    {"tipo": "url_lookalike", "dominio": "banco-do-brasil.xyz", "alvo": "bb.com.br", "levenshtein": 2, "peso": 0.27},
    {"tipo": "imagem_copy_move", "bbox": [x,y,w,h], "par_bloco": [12, 47], "peso": 0.22},
    {"tipo": "ela", "bbox": [x,y,w,h], "score": 0.81, "peso": 0.18},
    {"tipo": "remetente", "primeiro_contato": true, "rajada_msgs_60s": 5, "peso": 0.15}
  ],
  "acao_sugerida": "não clique, não envie código; valide pelo app oficial",
  "veredito_absoluto": false
}
```
O bbox da máscara do estágio 2 vira o destaque visual no screenshot devolvido — análogo direto ao RLE mask do RECODAI (`solucao-695702.md:10`, notebook cell 8).

### O que NÃO fazer (lições negativas colhidas)
- Não confiar só no LB/"feeling" de limiar (`validacao-grupo.md`, `calibracao.md`): congelar limiar em OOF de grupo.
- Não dar certeza absoluta quando o modelo está na zona cinza (deepfake confident_strategy #7; alaska2 weighted AUC #6 pune falso alarme).
- Não executar ação baseada em conteúdo não verificado (U2A do agent-security #18): o VisionPsy2 só **alerta**, nunca clica/loga/transfer.
- Não deixar golpista ofuscar com zero-width/homóglifo (#19) — normalizar antes de tudo.
