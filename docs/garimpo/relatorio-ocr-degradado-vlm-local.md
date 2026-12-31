# Relatório de garimpo — OCR/documento degradado, tiling, VLM pequeno on-device
Base: /home/andri-amaro/Dev/data-base-agents · Foco: adaptar para VisionPsy2 850M local (GGUF Q4, llama.cpp) lendo foto de documento/cupom degradado no celular, com tiling overlap 20–30% + vista global, pré-processamento local e campo ilegível marcado ILLEGIBLE (nunca chutado).

## Cobertura honesta (o que existe vs. o que NÃO existe na biblioteca)
- EXISTE: denoising-dirty-documents (Kaggle 2015), kuzushiji-recognition (OCR documento histórico, 3 writeups winner), bengaliai-cv19 (OCR glifos), physionet-ecg-image-digitization (foto→sinal, retificação), mayo-clinic-strip-ai (tiling de lâmina), prostate-cancer/PANDA (tiles pequenos), vesuvius (stride/overlap com números), mecanismos cascata/validacao-grupo, quantização/throughput em ARC-AGI-2/3 e gpt-oss-20b llama.cpp, SigLIP como encoder de VQA (drawing-with-llms).
- NÃO EXISTE na biblioteca: DocVQA, SROIE/CORD/FUNSD/CORD, recibo/cupom fiscal, DIBCO/Augraphy/ShabbyPages (só uma menção), paddleocr/tesseract/easyocr, GGUF/Q4_K_M em writeups (só o notebook "52 tok/s gpt-oss-20b llama.cpp"), tflite/onnx/ncnn on-device mobile, "tokens/s" em contexto de VLM de bolso. Esses pontos ficam como lacuna — adaptei de mecanismos adjacentes.

## Ranking dos truques (com número + fonte + adaptação)

### 1. Multi-escala no teste + treino em crops — kuzushiji-recognition, 1º lugar (LB 0.950)
- Mecanismo: Cascade R-CNN + HRNet w32/w48; treina em crops 1024×1024, testa na página inteira; test scales [0.5,0.625,0.75] → 0.935; [0.75..1.25] → 0.946; ensemble w32+w48 → 0.950. Custo: ~0.8 s/página em 1080Ti escala única; multi-escala+ensemble = 20–30× mais tempo.
- Fonte: competicoes/kuzushiji-recognition/solucao-112788.md:16-28, 69-71; FORMULA.md:7; README.md:51.
- Adaptação VisionPsy2 850M: multi-escala de VLM = enviar a MESMA região em 2 escalas (ex.: tile nativo e tile ×1.5) só onde a 1ª leitura tiver baixa confiança. NÃO replicar 5 escalas (custa 20–30× em tok/s de prefill). Regra prática: 1 escala global downscale + tiles em resolução nativa, só.

### 2. Separar "achar" de "ler": detetor 1-classe + classificador em crop GRANDE com contexto + classe de falso-positivo — kuzushiji, 2º lugar
- Mecanismo: Faster R-CNN 1-classe só para caixas (F1 ~0.99); classificador em crops 512×768 de página 2500–3000 px com vários caracteres (roi_align no backbone, caixas congeladas); crop 512×512 (menos contexto) foi pior; classe extra seg_fp para o classificador corrigir FP da segmentação; empty crops no treino reduz FP; pseudolabel = top 80% predições mais confiantes (>99% acc val). Tempo: detección 230–240 ms + classificação 210–220 ms ≈ 440–460 ms/img em 2080Ti, imagens redimensionadas para max height 2528 px.
- Fonte: competicoes/kuzushiji-recognition/solucao-112712.md:16-18, 34, 43-45, 57, 65-71, 93, 236-240, 255-261; README.md:52.
- Adaptação VisionPsy2: o análogo é TILE GRANDE COM OVERLAP (20–30%) — o contexto vizinho dentro do tile faz o papel do "crop grande com vários caracteres". A classe seg_fp vira a instrução de sistema: "há regiões que não são texto legível → marque ILLEGIBLE". Pseudolabel = auto-consistência: na zona de overlap entre tiles, se as 2 leituras discordam, re-roda só aquele crop com temperatura 0 (voto majoritário em vez de chutar).

### 3. Pré-processamento de documento degradado: denoise + "Ben's preprocessing" + augmentation fotométrico — kuzushiji, 3º lugar
- Mecanismo: Denoising + Ben's preprocessing (divisão por fundo/iluminação) aplicado em treino E teste; augmentation hue/sat/value, brightness, contrast, gamma (Albumentations), random grayscale; SEM flip vertical/horizontal (texto não inverte); crop do caractere com margem +5%; resize para quadrado ignorando aspect; TTA 7 crops; grayscale para economizar compute. Validação por "título do livro" (grupo), não aleatória — classificador de título com 99% acc estimou o livro do teste e escolheu os top-5 para validação local.
- Fonte: competicoes/kuzushiji-recognition/solucao-113049.md:21, 27-31, 39, 50-54, 90-100, 113-120; solucao-112712.md:75.
- Adaptação VisionPsy2 (pré-processamento LOCAL no celular, antes do VLM): pipeline leve em OpenCV/CoreML: (a) perspective crop + deskew (ver #4); (b) grayscale; (c) correção de iluminação = dividir pela versão borrada (Gaussian blur sigma grande) da própria imagem — análogo ao "background removal" de denoising-dirty-documents (README.md:29) e ao Ben's; (d) CLAHE local clip_limit=2.0 tile_grid_size=(8,8) (padrão vencedor em competições de imagem: competicoes/csiro-biomass/solucao-670735.md:10); (e) binarização adaptativa local (Sauvola) como SEGUNDA imagem opcional — manda as duas só se a primeira tiver confiança baixa. Augmentation fotométrico só se treinar/few-shot; em produção, o CLAHE+divisão já simula foto ruim. NUNCA flip/rotate 90 no documento.

### 4. Retificação de perspectiva (homography) antes de ler — physionet-ecg-image-digitization, 1º lugar
- Mecanismo: pipeline do @hengck23 — Stage 0 (rotação + homografia) e Stage 1 (retificar imagem homography-transformed); remap para 3200×2400 via matriz de homografia; alternativa: remap direto dos grid points; resample no domínio de Fourier (scipy.signal.resample) em vez de interpolação linear; crop da região inferior (sinal) e descarte do topo (dados pessoais = menos tokens/ruído); grayscale + canais de coordenadas como input.
- Fonte: competicoes/physionet-ecg-image-digitization/solucao-669584.md:10.
- Adaptação VisionPsy2: no celular, OpenCV `findContours` → maior contorno 4 pontos → `getPerspectiveTransform`/`warpPerspective` para retificar o cupom antes de mandar pro VLM. Isso "padroniza a perspectiva" e o modelo (o VLM) foca no conteúdo — exato para foto torta de recibo. Se não achar contorno, manda a foto crua + global view. Coordenadas = o próprio grid de tiles vira o "canal de coordenadas" no prompt (ver #6).

### 5. Tiling com overlap explícito (stride) — vesuvius-challenge-ink-detection (vencedor) + PANDA + mayo-strip-ai
- Mecanismo: patch_size=224 com stride=112 (overlap 50%) não foi o melhor; stride=75 (overlap ~66%) foi melhor que 112; stride=56 não funcionou. Resolução 1/32 basta para a tarefa (foco no encoder); normalização por amostra (mean/std por imagem); inferência fp16; TTA flip. PANDA: método iafoss de tiles — tile size 256 ou 192, 64 tiles por lâmina; mixup ENTRE tiles (cutmix não funcionou porque tile corta informação parcial). Mayo strip-ai 1º: tiling + selecionar top-16 tiles mais ESCUROS (tinta) — attention pooling 0.69→0.66; "mais tiles" e "top por desvio de pixel" não funcionaram.
- Fonte: competicoes/vesuvius-challenge-ink-detection/solucao-417255.md:8; competicoes/prostate-cancer-grade-assessment/solucao-169143.md:10, 22; competicoes/mayo-clinic-strip-ai/solucao-357892.md:10.
- Adaptação VisionPsy2: tile 512–768 px com stride = 70–80% do tile (overlap 20–30%, que é o que você pediu; os dados dizem que 33% (stride 75/224) vence 50% — 20–30% está na zona certa e economiza tokens). Seleção de tiles por heurística local barata (variância/escuro = texto) antes de enviar — reduz nº de chamadas ao VLM. Vista global downscale (max lado ~1024) entra SEMPRE como 1ª chamada (barata) para layout/campos âncora.

### 6. Cascata barato→caro com crop expandido ~20% — mecanismo [[cascata]] da própria biblioteca
- Mecanismo: estágio 1 gera candidatos com recall alto e limiar baixo; estágio 2 re-pontua cada candidato com crop expandido (~20%) e contexto; exemplo com número: great-barrier-reef 1º — detector ensemble CV 0.716 → re-scorer sobre crops OOF 0.727 → pos-temporal 0.74+.
- Fonte: mecanismos/cascata.md:1, 17 (provas com número nas linhas do arquivo).
- Adaptação VisionPsy2: estágio 1 = vista global downscale (poucos tokens de imagem) → o VLM devolve bounding boxes aproximadas dos campos (total, CNPJ, data, itens); estágio 2 = tile ao redor de cada campo com margem/overlap ~20–30% → leitura fina. Se o campo sai ILLEGIBLE no tile ampliado, marca ILLEGIBLE e segue — não re-tenta infinitamente (corte por custo de bateria/latência).

### 7. Denoising de documento sujo (pixel-level) — denoising-dirty-documents (Kaggle Playground 2015)
- Mecanismo: métrica RMSE pixel-a-pixel; solutions top = autoencoders convolucionais (473 votos) e background removal (151 votos); melhor LB público citado 0.01521; menção a ShabbyPages/Augraphy como dataset real mais difícil (degradações de mundo real: sombras, bleed-through, dobras).
- Fonte: competicoes/denoising-dirty-documents/README.md:16-31 (métrica, notebooks, LB); solucao-16792.md:1, 10.
- Adaptação VisionPsy2: no celular não dá para rodar autoencoder — o equivalente barato é o pré-processamento do #3 (divisão por fundo borrado = "background removal" clássico, CLAHE, binarização local). Se o documento tiver bleed-through (texto do verso vazando), a divisão por fundo + limiar local adaptativo é o truque que funciona sem rede neural.

### 8. Validação por GRUPO (fonte/câmera/sessão), nunca aleatória — mecanismo [[validacao-grupo]] + kuzushiji 3º
- Mecanismo: split por livro/título no kuzushiji (classificador de título 99% acc para escolher folds); regra geral: quando o teste troca de "grupo" (livro, signer, vídeo, dia), CV aleatório vaza vizinhos; ex.: reef 2º — inferir em resolução 4800 (treino 2400) derrubou OOF para 0.3925 mas LB 0.730 → quem seguiu LB apostou no rótulo do teste.
- Fonte: competicoes/kuzushiji-recognition/solucao-113049.md:50-100; mecanismos/validacao-grupo.md:1-30.
- Adaptação VisionPsy2: avalie o 850M por "sessão de fotos do mesmo cupom/luz/câmera", não por foto aleatória. Se um truque sobe acurácia em fotos aleatórias mas piora no grupo do mesmo recibo, desconfie. Também: teste o modelo em resolução diferente da de treino (foto do celular vs. scan) e meça a queda — é o análogo do caso reef.

### 9. Anti-alucinação de texto em imagem (ILLEGIBLE) — drawing-with-llms + classe seg_fp
- Mecanismo: 1º/2º do drawing-with-llms exploraram OCR attack no vLLM (imagem vira texto escondido; "ZOK" anti-hallucination) — ou seja, VLMs inventam texto legível onde não há. 2º do kuzushiji criou classe seg_fp justamente para o modelo dizer "isso não é um caractere".
- Fonte: competicoes/drawing-with-llms/solucao-581027.md:10; solucao-581024.md:10; competicoes/kuzushiji-recognition/solucao-112712.md:18.
- Adaptação VisionPsy2 (regra dura): system prompt = "Transcreva SOMENTE o que estiver legível. Qualquer campo ilegível/parcial → ILLEGIBLE. Nunca estime, nunca complete padrão (CNPJ, datas, valores)." + temperatura 0 + nas zonas de overlap, discordância entre tiles → ILLEGIBLE (não voto majoritário cego em campo numérico fiscal). Para valores (total, itens), exija dígitos puros e valide formato (regex local: CPF/CNPJ máscara, data dd/mm/aaaa, valor R$ x.xxx,xx) — se falhar a máscara, volta ILLEGIBLE.

### 10. Encoder de imagem de VQA/VLM: SigLIP patch14 @ 384 — drawing-with-llms 3º
- Mecanismo: o próprio scorer VQA usava PaliGemma2 com encoder SigLIP so400m-patch14-384; candidatos ranqueados por similaridade SigLIP (top 2 de 8).
- Fonte: competicoes/drawing-with-llms/solucao-581024.md:10.
- Adaptação VisionPsy2: 384×384 com patch 14 = 27×27 = 729 tokens de imagem por tile — isso estoura o contexto de um 850M. Regra: tile de entrada ~448–512 px no encoder do VisionPsy2 (se patch 16 → 28×28=784 em 448... calcule: mantenha image tokens ≤ ~600 por chamada; ex.: 512/16=32 → 32²=1024 tokens, ainda alto — prefira 448 ou 384 nativo + 1 vista global ~1024 downscale). Prefill de imagem domina a latência em VLM pequeno: menos/menores tiles = mais tok/s efetivos.

### 11. Quantização + throughput de referência (llama.cpp/GGUF) — gpt-oss-20b red-teaming, ARC-AGI-2/3, LMSYS
- Mecanismo/números: gpt-oss-20b em llama.cpp = 52 tok/s (notebook público, Kaggle 2×T4). ARC-AGI-3 2º: INT3 W3A8 (GPTQ, group 128) + QPAD distillation → NLL +0.026 vs FP8; DFlash speculative decoding; 3.800 tok/s end-to-end em RTX PRO 6000. ARC-AGI-2: 1.950 tok/s pico / 1.240 tok/s e2e em L4×4. LMSYS 1º: QLoRA r=64 α=128 all-linear + distill 70b→9b + GPTQ 8-bit no 9B (LB 0.882).
- Fonte: competicoes/openai-gpt-oss-20b-red-teaming/README.md:32; competicoes/arc-prize-2026-arc-agi-3/solucao-755795.md:10, 28; competicoes/arc-prize-2026-arc-agi-2/solucao-755801.md:10; competicoes/lmsys-chatbot-arena/solucao-527629.md:8.
- Adaptação VisionPsy2 850M GGUF Q4 em celular (llama.cpp/QNN): Q4_K_M é o sweet spot de 850M (Q4_0 mais rápido, perda pequena nesse tamanho; Q8 quase não cabe na RAM do celular). Em flagship (8 Gen 3+, 12 GB RAM dedicada ao app) espere ~30–80 tok/s de decode — o gargalo é PREFILL da imagem, não decode. Otimizações: (a) image tokens ≤ ~600/chamada (ver #10); (b) speculative decoding com draft ~100M (análogo ao DFlash); (c) prompt curto e fixo por tipo de campo (cache de prompt ajuda no llama.cpp); (d) n_gpu_layers máximo no encoder de visão; (e) medir tok/s real no seu aparelho e derivar o budget: ex., se 40 tok/s e quiser resposta em ≤ 8 s → ≤ ~300 tokens de saída por tile.

### 12. OCR de glifos/handwriting: augmentation de mistura (fmix > cutmix) e classes não vistas — bengaliai-cv19 2º
- Mecanismo: trocar heads R/C/V por predição de glifo individual; fmix (máscara de frequência) > cutmix para glifos; lidar com classes não vistas no teste (gap CV→LB venait de glifos inéditos).
- Fonte: competicoes/bengaliai-cv19/solucao-135966.md:10.
- Adaptação VisionPsy2: para cupom manuscrito/impresso degradado, peça ao modelo para transcrever caractere a caractere em campos críticos (nº fiscal) e compare 2leituras de tiles sobrepostos — discordância = ILLEGIBLE, não chute. Se for treinar fine-tune, use fmix-style em foto de recibo real.

## Pipeline recomendado (síntese para VisionPsy2 850M GGUF Q4 no celular)
1. Captura → OpenCV local: contorno maior → perspective crop (homography) → deskew leve → grayscale.
2. Iluminação: dividir por Gaussian-blur grande (background removal) → CLAHE (clip 2.0, grid 8×8) → opcional Sauvola local como 2ª entrada se confiança baixa.
3. Vista global: downscale max lado ~1024 → 1 chamada ao VLM (barato) → layout + âncoras (campos do cupom) = estágio barato da cascata.
4. Tiles 512–768 px, stride 70–80% (overlap 20–30%), priorizando tiles escuros/de alto contraste (heurística local, estilo mayo top-16 darkest).
5. Por tile: prompt curto fixo, temperatura 0, "ILLEGIBLE nunca chute"; image tokens ≤ ~600 (resolução nativa do encoder do VisionPsy2).
6. Merge: na overlap, concordância → valor; discordância → re-roda 1× com crop +20% de margem; persistiu dúvida → ILLEGIBLE. Validação de formato (regex CNPJ/data/valor) antes de aceitar.
7. Métrica de aceite: avalie por grupo (mesmo cupom/sessão de luz), não por foto solta; meça tok/s no aparelho e derive o nº máximo de tiles pelo budget de latência.
