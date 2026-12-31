# Roteiro vídeo demo ≤2min — "Segurança no bolso sem nuvem"

## 0–15s: usuário nomeável + restrição dura
- Fala: "Todo dia o feirante tira foto do comprovante e manda no WhatsApp. E todo dia recebe golpe de PIX falso. E nada disso precisa sair do celular."
- Tela: logo do projeto + modelo rodando local (llama-server, sem internet, GPU local)

## 15–60s: tarefa ao vivo — tarja automática
- Foto de comprovante com CPF/CNPJ/nome/endereço/QR visível
- App roda: pré-process → VLM lista PII → OCR acha bbox → tarja preta
- Mostra lado a lado: original vs tarjado (CPF, nome, endereço, QR cobertos; valor e banco ainda legíveis)
- Fala: "O VisionPsy2 vê o documento, o harness tarja cirúrgico, e o EXIF com GPS é removido antes de compartilhar."

## 60–90s: caso difícil real
- Mesmo comprovante BORRADO/degradado (blur + baixo contraste)
- Mostra: campo ilegível → ILLEGIBLE, nunca chutado; VLM erra num campo, regex com dígito verificador corrige
- Fala: "Aqui o modelo erra — e o app mostra onde erra em vez de inventar."

## 60–90s (cont): anti-golpe — para antes de clicar
- Screenshot de WhatsApp com golpe de PIX (banco-do-brasil.xyz, "URGENTE 24h")
- App roda: nível = golpe_provável, evidências destacadas (domínio Levenshtein 2, urgencia, pedido de código)
- Fala: "Antes de clicar, o agente para e mostra a evidência. Nunca um veredito absoluto — se não sabe, diz 'não sei'."

## 90–120s: número-veredito + ablação + repo
- Tela do RESULTS.md: recall PII 0.922±0.215 com LoRA (n=60; borrado 0.64→0.87) vs 0.843 base; detector 100% FP=0 com n=195
- Tabela ablação: completo+LoRA 0.922 vs sem VLM 0.336 (n=60) — prova os 25 pontos de contribuição do VisionPsy2
- Fala: "Tudo roda local, offline, um comando. O código tá no repo público."
- Fecha: modelo + comando ./run.sh na tela
