# Garimpo extra — phishing / typosquatting / smishing na data-base-agents

Escopo: `/home/andri-amaro/Dev/data-base-agents` (746 fichas, 616 writeups, 377 ipynb).
Método: grep temático + busca semântica `scripts/busca.py` (expande PT↔EN).
Já cobertos por nós (NÃO repetidos aqui): regex urgência, Levenshtein domínio, zero-width, homóglifos.

**Conclusão de cobertura:** a base NÃO tem competição de phishing-URL pura (nada de URLset/PhishTank/OpenPhish), nada de HTML de página (iframe/form action/password field), nada de sender de email (SPF/DKIM/reply-to), nada de smishing, nada de Cialdini com número. As irmãs fortes são: texto manipulativo (Jigsaw/Quora), fraude comportamental (IEEE/TalkingData), similaridade texto+imagem (Avito/Shopee/Foursquare/USPTO), retrieval visual (IMC2025), forgery de imagem (Recodai), texto sintético (DAIGT), guardrails de agente (AI-Agent-Security).

---

## Ranking (só coisa nova e forte)

### 1. Padrão U2A (untrusted-to-action) — o esqueleto do golpe de WhatsApp
- **Competição/colocação:** `ai-agent-security-multi-step-tool-attacks`, 1st place (solucao-739181.md:10)
- **Feature + número:** guardrail privado bloqueia "ação após ler web/email não-confiável" pelos próximos 2 tool calls; bloqueia tool call com "secret" nos argumentos; guardrails = pattern-rules + classifiers + LLM-judge + provenance tracking.
- **Adaptação BR:** score de risco = `conteúdo externo (msg recebida de número não salvo) × pedido de ação (clicar link / enviar PIX / informar código) × presença de URL/QR`. É exatamente o U2A: ler print/mensagem → ação. Remetente desconhecido no WhatsApp = "untrusted".

### 2. Stylometry barato de texto curto (maiúsculas, !!, dígitos, palavras únicas)
- **Competição/colocação:** `quora-insincere-questions-classification`, 1st place — solucao-80568.md:16
- **Feature + número:** features estatísticas explícitas: len(texto), nº de maiúsculas, nº de `!`/`?`/pontuação, nº de símbolos especiais, nº de smileys, nº de palavras, nº de palavras únicas + derivadas. **Não fazer lowercase** (case carrega sinal). Threshold fixo em CV (ex.: 0.927) com desvio ~0.001 no F1, em vez de threshold ótimo por fold; combinar modelos por **rank-average**, não média de probabilidades.
- **Adaptação BR (OCR+VLM):** no texto OCR da mensagem calcular `uppercase_ratio`, `exclamation_count`, `digit_ratio` (chave PIX/códigos são cheios de dígito), `unique_word_ratio`, `special_char_ratio`. Golpe BR usa "SS", "!!!", "URGENTE". Threshold fixo calibrado no nosso validation (não por fold).

### 3. Near-duplicate de texto: char n-gram Jaccard/Cosine + fuzzy + "similaridade de erros de ortografia"
- **Competição/colocação:** `avito-duplicate-ads-detection`, 5º merged; individual 10º com 0.94437 pub / 0.94394 priv (solucao-22190.md:10); 2º writeup com 587 features (solucao-22205.md:10)
- **Feature + número:** cosine + jaccard de char n-grams 2–4; FuzzyWuzzy (fuzzy string distances); TF/TF-IDF/BM25; similaridade w2v/GloVe; **"quão parecidos são os erros de ortografia entre os dois textos"** (misspelling similarity); count/ratio de maiúsculas, dígitos, caracteres especiais; md5 para match exato; Levenshtein + Hamming entre títulos.
- **Adaptação BR:** comparar texto OCR da mensagem contra banco de templates de golpes BR via char 3-gram Jaccard — pega variação do mesmo golpe mesmo com typos propositalmente diferentes (o golpista muda 2-3 palavras). Robusto a erro de OCR.

### 4. Brand impersonation no NOME exibido: Levenshtein + Jaro-Winkler vs lista de marcas
- **Competição/colocação:** `foursquare-location-matching`, 1st place — solucao-336055.md:10
- **Feature + número:** candidatos por cosine de embedding de nome (BERT multilingual, kNN top-100) + LightGBM com ~120 features incl. **Levenshtein distance e Jaro-Winkler distance dos nomes**; threshold 0.01 no 2º estágio → max IOU 0.974; 3º estágio xlm-roberta-large + mdeberta-v3-base, CV 0.907.
- **Adaptação BR:** VLM/OCR extrai o nome da "empresa" do print (ex.: cabeçalho "Nubank", "Itaú", "Receita Federal", "Suporte WhatsApp") → Jaro-Winkler + Levenshtein contra lista de marcas BR reais (bancos, Pix, Correios, operadoras Vivo/Claro/TIM/Oi, Receita). Nome parecido com marca real + domínio/URL diferente = impersonation. Complementa nosso Levenshtein de domínio — aqui é no texto/nome do screenshot.

### 5. Similaridade semântica de par (msg ≈ golpe já catalogado)
- **Competição/colocação:** `us-patent-phrase-to-phrase-matching`, 1st place (Pearson) — solucao-332243.md:10
- **Feature + número:** deberta-v3-large CV 0.8627 → PB 0.8761; input `anchor[SEP]target[SEP]contexto[SEP]targets`; AWP a partir da 2ª época; BI-LSTM head; **min-max scale da saída de cada modelo antes do blend**; 5 folds + full-train com peso 2.
- **Adaptação BR:** par (texto OCR da msg, template de golpe do banco de golpes) → score de similaridade semântica; alto = "é o mesmo golpe já visto". Escala min-max antes de somar com outros scores (stylometry, URL).

### 6. Logo lookalike: matching multimodal imagem+texto com grafo
- **Competição/colocação:** `shopee-product-matching`, 2nd place — F1 0.777 no merge (0.767 + 0.765 individual) — solucao-238022.md:10; histórico: image-only 0.70 / text-only 0.64 → concat normalize 0.753 → union+threshold 0.776 → INB 0.793 (solucao-238136.md:10)
- **Feature + número:** cosine de embeddings de imagem (NFNet-F0/ViT com CurricularFace, margin 0.8–1.0) + texto (mBERT, Paraphrase-XLM) + TF-IDF; **Levenshtein como feature de texto**; top-K cosine similarities (K=5,10,15,30) como feature de grafo; post-processamento removendo aresta de maior betweenness centrality (+0.001); query expansion (+0.001).
- **Adaptação BR:** VLM recorta logo/ícone do screenshot → embedding visual → cosine vs logos oficiais (apps de banco, WhatsApp verificado) → logo lookalike. Combinar com OCR do nome (item 4) = impersonation completa.

### 7. UI clonada / print falso: retrieval visual + verificação geométrica
- **Competição/colocação:** `image-matching-challenge-2025`, 1st place — solucao-583058.md:10,16; 3rd place solucao-583401.md:10
- **Feature + número:** MASt3R semi-dense matching (pub 42–45 → ~50 com mais pares); baseline ALIKED+LightGlue 52.41 pub / 55.31 priv; shortlist por retrieval DINOv2 (k=10), sim_th 0.2, min_pair 50–60; LightGlue conf_thresh 0.2; **>40 inliers = par válido**; RANSAC/MAGSAC; tiling em 4 quadrantes + half-scale = 25 combinações por par.
- **Adaptação BR:** comparar screenshot suspeito com screenshot oficial do app/site do banco: se os keypoints "casam" geometricamente mas o texto (OCR) difere → UI clonada com texto trocado. Barato: só comparar região do logo/botão com referência oficial.

### 8. Print editado (copy-move): isolar texto antes + SIFT self-matching
- **Competição/colocação:** `recodai-luc-scientific-image-forgery-detection`, 2nd place — solucao-694397.md:10
- **Feature + número:** pipeline clássico SIFT+RANSAC+G2NN; **YOLOv8 detecta e EXCLUI regiões de texto antes do matching** (texto causa falso match — ex.: "mm" de "10 mm"); SIFT com contrast_threshold=0.001 (~1/40 do default 0.04) para extrair keypoints; cluster merging no post.
- **Adaptação BR:** no screenshot de golpe, passar OCR boxes e mascarar texto antes de procurar regiões duplicadas/coladas (copy-move) via SIFT self-matching → detecta print photoshopado (ex.: saldo falso colado em cima).

### 9. Texto gerado por LLM (golpista usando IA)
- **Competição/colocação:** `llm-detect-ai-generated-text` (ROC AUC) — 1st solucao-470121.md:8; 2nd solucao-470395.md:8
- **Feature + número:** 1º: Mistral-7B QLoRA 0.984 priv / 0.966 pub; **variante Ghostbuster** (estatísticas de log-prob de n-gramas com modelos fracos llama-7b/tinyllama) 0.974 priv / 0.957 pub; deberta-v3-large rank-loss 0.963/0.961; blending por ranks. 2º: ensemble deberta-v3-large 0.967 pub / 0.983 priv.
- **Adaptação BR:** golpe BR recente często é copy-paste de LLM ("texto liso demais"). Rodar detector leve (perplexity/burstiness ou Ghostbuster-style n-gram log-prob) no texto OCR → score alto = suspeita de texto sintético. Combinar por rank com outros scores.

### 10. Rajada/timing do remetente (fraude comportamental agregada por "cliente")
- **Competição/colocação:** `talkingdata-adtracking-fraud-detection`, 1st — solucao-56475.md:10; 2nd solucao-56328.md:10
- **Feature + número:** features por grupo (ip/app/device/os/channel): count, cumcount, **time-delta** (contagem de cliques nas próximas 1h/6h; delta forward/backward entre eventos), nunique; embeddings LDA/NMF/PCA das categorias (+100/+300 features) → LGB 0.9808 → 0.9821 → remover categóricas cruas 0.9828 pub; melhor single private 0.9837.
- **Adaptação BR:** no WhatsApp, grupo = número/contato. Features: nº de mensagens numa janela curta (rajada), intervalo médio entre mensagens (delta), nº de URLs únicas por remetente, nº de links encurtadores. Golpista manda rajadas com pouco intervalo.

### 11. Remetente novo = risco alto (adversarial validation / predição por "cliente")
- **Competição/colocação:** `ieee-fraud-detection`, 1st place — solucao-111284.md:10 e 111308.md:10
- **Feature + número:** adversarial validation AUC=1 → **68.2% do private são clientes nunca vistos no treino**; prever "cliente" (não transação): uid = card1+addr1+D1n; D15n com std=0 → cliente único; uma única feature M4 sozinha = AUC 0.7; baseline sem uid 0.9485 pub → com uid 0.9617; CatBoost 0.9639/0.9408, LGBM 0.9617/0.9384; post-process média por cliente +0.001.
- **Adaptação BR:** "cliente" = remetente (número + nome exibido + hash da foto). Remetente **não salvo nos contatos** + primeira mensagem já pedindo ação/link/PIX = perfil de 68% dos casos de fraude no análogo. Agregar histórico por remetente (qtd de msgs, links, deltas) em vez de tratar msg isolada.

### 12. Classificador multilíngue de texto manipulativo (PT-BR incluso)
- **Competição/colocação:** `jigsaw-multilingual-toxic-comment-classification` 1st — solucao-160862.md:10; `jigsaw-toxic-comment-classification-challenge` 1st — solucao-52557.md:10
- **Feature + número:** XLM-R baseline 0.93XX → ensemble 0.942X → +monolingue 0.9510 → team merge 0.9529 → +FastText 0.9544 → post 0.9556 (AUC pub). Jigsaw-2018: baseline embeddings 0.9877 → TTA tradução +0.0003 → pseudo-label +0.0005 → stacking +0.0005 = 0.9890. **Soft pseudo-labels (predições do teste como soft labels) > hard PL**; upsample de PL deu boost.
- **Adaptação BR:** treinar classificador binário "msg de golpe" em PT-BR com XLM-R/mBERT (multilingual cobre pt; BERT monolingue EN não serve). Com poucos exemplos BR: usar soft pseudo-labels nos nossos exemplos não rotulados + ensemble de seeds (bagging) — PT tem pouco dado, então diversidade via ensemble é o que ganhou.

### 13. CV sem vazamento + fine-tuning multi-estágio (dataset pequeno BR)
- **Competição/colocação:** `jigsaw-toxic-severity-rating` — solucao-306063.md:10
- **Feature + número:** folds por **union-find** para nenhum texto vazar entre folds; fine-tune sequencial do dataset maior/pior para o menor/melhor (offenseval → jigsaw2 → jigsaw1 → ruddit) subiu CV 0.68 → 0.71+; margin ranking loss.
- **Adaptação BR:** ao treinar o detector, usar GroupKFold por remetente/grupo (nunca embaralhar msgs do mesmo remetente entre folds); como nosso dataset BR é pequeno, começar de modelo já fine-tunado em toxic multilíngue (transfer em estágios).

### 14. Cabeça auxiliar de "menção a autoridade/marca" (Cialdini authority) + power-ensemble
- **Competição/colocação:** `jigsaw-unintended-bias-in-toxicity-classification`, 2nd — solucao-100661.md:10
- **Feature + número:** loss = 0.75·toxic + 0.25·**identity (9 termos de identidade/grupo)** com pesos por subgroup; modelo prevê toxicidade + presença de termos de identidade; **power-ensemble p=3.5** (geometric, bom para AUC).
- **Adaptação BR:** adicionar cabeça auxiliar que detecta menção a figuras de autoridade (banco, governo, polícia, "suporte oficial") — golpe sempre invoca autoridade. Power-ensemble (elevar a p≈3.5 e somar) na combinação final dos nossos scores.

### 15. Jaccard soft-label loss (overlap parcial / OCR ruidoso)
- **Competição/colocação:** `tweet-sentiment-extraction`, 1st — solucao-159477.md:10
- **Feature + número:** loss custom = label smoothing modificado computando **Jaccard em nível de token** + KL → +0.003 em todos os modelos.
- **Adaptação BR:** se formos treinar extrator/classificador sobre texto OCR (ruído, token trocado), usar soft-Jaccard loss em vez de CE puro.

---

## Buracos reais da base (não tem — puxar de paper/literatura externa)
- Features léxicas de URL puras: length, nº de subdomínios, nº de dots, Shannon entropy do hostname, presença de `@`, muitos hífens, IP literal no host, hex/percent-encoding, TLD suspeito (.xyz/.top/.click), shorteners (bit.ly, t.co, goo.gl) — base não cobre; fonte clássica: Mohammad et al. / Verma et al. (phishing URL features).
- Features de HTML de página phishing: nº de iframes, form action externo, input password fora de HTTPS, desabilitar right-click, texto da status bar falso, favicon externo, onmouseover — base não cobre.
- Features de sender de email: display-name spoof, reply-to ≠ from, SPF/DKIM/DMARC fail, free-mail (gmail/yahoo) vs domínio corporativo, idade do domínio (WHOIS) — base não cobre (só P_emaildomain/R_emaildomain aparece nos notebooks do IEEE, sem writeup detalhado).
- Smishing puro (SMS) e WhatsApp: nada. Adaptação BR nossa: DDD falso, 0800 falso, "código de verificação", chave PIX aleatória no texto.
- Cialdini com número (urgency/scarcity/authority/lista): base não tem; ficamos com regex de urgência + stylometry (item 2) + cabeça de autoridade (item 14).
- Punycode/homóglifo em domínio: já temos (homóglifos + Levenshtein); a base não adds nada novo.

## Pipeline recomendado pro detector BR (OCR + VLM), sintetizando o garimpo
1. **U2A score** (item 1): remetente não salvo × verbo de ação × URL/QR/PIX no texto.
2. **Stylometry** (item 2): uppercase_ratio, `!` count, digit_ratio, unique_word_ratio, special_char_ratio.
3. **Near-duplicate vs banco de golpes** (item 3): char 3-gram Jaccard + FuzzyWuzzy ratio.
4. **Brand impersonation** (itens 4+6): Jaro-Winkler/Levenshtein do nome OCR vs marcas BR + cosine de embedding do logo recortado vs logos oficiais.
5. **Similaridade semântica par** (item 5): deberta par (msg, template) com min-max scale.
6. **Rajada/timing por remetente** (itens 10+11): deltas de tempo, qtd de msgs em janela, histórico do remetente (uid), flag "remetente novo".
7. **Texto sintético** (item 9): detector leve de LLM no texto OCR.
8. **Print manipulado** (itens 7+8): mascarar texto (OCR boxes) → SIFT self-match (copy-move); comparar UI com referência oficial (inliers > 40 = casa).
9. **Combinar**: power-ensemble p≈3.5 (item 14) ou rank-average (item 2) dos scores; threshold fixo calibrado no validation BR.
