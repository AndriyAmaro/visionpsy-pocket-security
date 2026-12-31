# GARIMPO — GUI agents / computer use / screen grounding / abstention
Base: /home/andri-amaro/Dev/data-base-agents (2.369 arquivos, 748 competições, 1.082 writeups)
Data da garimpagem: 2026-12-31 · Método: grep recursivo (osworld|webvoyager|mind2web|webarena|grounding|screenshot|OCR|contour|abstain|reward hack|cascata|conjunto fechado|...) + leitura integral dos hits + mecanismos/

## Achado zero importante
A biblioteca **NÃO contém OSWorld, WebVoyager, Mind2Web, WebArena, ScreenSpot, AndroidControl, SeeClick (modelo), Set-of-Marks** — grep exato retornou 1 hit irrelevante (gemma-4-good-hackathon/solucao-736681.md menciona "VLA embodied" apenas de passagem). O que existe de mais próximo de "agente que lê tela e clica" está em: (a) competições de **agentes locais com harness próprio** (gemma-4-developer-agent, autonomous-agent-prediction-beta, ai-agent-security), (b) **agentes em ambientes observáveis** (halite, maze-crawler, llm-20-questions), (c) **pipelines visão duas-etapas** (detectar→recortar→classificar: kuzushiji, great-barrier-reef, landmark-retrieval), (d) **OCR como avaliador** (drawing-with-llms — incl. OCR attack), e (e) as **páginas de mecanismo** em mecanismos/ que já destilam os truques com número.

## Relatório ranqueado (cada item: fonte arquivo:linha → número/delta → adaptação p/ harness VLM 850M)
(versão completa entregue no chat)
