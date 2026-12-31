# GARIMPO — O que juízes de hackathon valoram no vídeo/demo/pitch
## Base: /home/andri-amaro/Dev/data-base-agents (2.373 arquivos, 747 competições) + web para lacunas
## Alvo: vídeo de 2min do VisionPsy (segurança no bolso, PII + anti-golpe, produto PT-BR, submissão EN)

FONTES LOCAIS usan arquivo:linha. FONTES WEB marcadas [web].

---

## 1) O QUE JUÍZES REALMENTE VALORAM (ranqueado por peso na rubric)

| # | Achado | Fonte | Peso | Adaptação VisionPsy |
|---|--------|-------|------|---------------------|
| 1 | **Impact real > demo bonita.** "Many of the strongest projects focused on solving real world friction. Instead of just making cool demos" | competicoes/gemini-3/solucao-684102.md:10 | **Impact 40%** | Abrir com o golpe real que o brasileiro cai (pix errado, SMS falso) e o custo (R$ perdidos). Não vender "tecnologia", vender "dinheiro salvo" |
| 2 | **Vídeo é a lente primária; writeup+código são verificação.** "judged primarily on your video demo... video should tell a story, demonstrate real-world impact, leave judges inspired" | gemma-4-good-hackathon/README.md:14; google-gemma-3n-hackathon/README.md:14; gemini-3/README.md:14 ("Show, don't just tell... wow factor") | Video pitch/storytelling 30% (gemma-4-good [web]) | O 2min é o produto. Writeup EN só prova que não é fake |
| 3 | **Rubric Gemini 3 (4.097 submissões, 50 prêmios):** Impact 40% / Technical Depth & Execution 30% / Creativity 20% / Presentation Quality 10% | gemini-3/solucao-684102.md:10 | 40/30/20/10 | Espelhar os 4 blocos no roteiro: problema+impacto (0-50s), técnica anti-golpe+PII local (50-90s), criativo (voz PT-BR? demo do bloqueio), apresentação limpa (90-120s) |
| 4 | **Rubric Gemma 4 Good:** Impact and Vision 40 / Video Pitch & Storytelling 30 / Technical Depth 30 | [web] sound.fan/internshala (espelho da página Kaggle; local truncado em INDICE.json:8700) | 40/30/30 | "Vision" = por que agora: explosão de golpes Pix/WhatsApp no BR em 2025-26 |
| 5 | **Baseline filter mata antes da rubric:** uso obrigatório da API do modelo + presença de vídeo + **live, publicly accessible demo URL** — "functional projects that actually worked" | gemini-3/solucao-684102.md:10 | gate binário | Ter URL pública viva (HF Space/Vercel) testada por terceiro antes de submeter; vídeo embeda o link |
| 6 | **Juizes replicam o que você afirma.** "making every effort to validate and replicate the reported results and to access all linked artifacts"; BigQuery: "ran every winning submission... implementing as per the instructions... too many glaring holes → passed" | gemini-3/solucao-684102.md:10; bigquery-ai-hackathon/solucao-612730.md:10 | verificação | README com passo-a-passo de 5 min; prints de log mostrando PII sendo mascarada; nada de "confia" |
| 7 | **Artefatos públicos são eligibility yes/no.** "Open: notebook and all underlying data sources were made public [yes/no]" | data-assistants-with-gemma/README.md:14 | gate binário | Repo GitHub público, dados sintéticos (nunca reais), LICENSE, demo link no README |
| 8 | **Demo técnica sem produto perde.** frontmatter: `o_que_nao_funcionou: demo tecnica sem produto` | gemini-long-context/README.md (frontmatter, linhas 2-13) | — | Mostrar o app no bolso do usuário (celular), não só arquitetura |
| 9 | **Notebook/writeup quality conta pontos diretos.** Tunix: Notebook quality 35 pts; winners elogiados por "well-written write-up", "high quality video" | google-tunix-hackathon/README.md:14 + solucao-691572.md:10 | 35 pts | Writeup EN enxuto: problema, dados sintéticos, métricas do detector, limitações |
| 10 | **Rubric 0-10 por componente com âncoras.** BigQuery: código 0% não rodou / 10% rodou lento-confuso / 20% rodou limpo (de 20%); NFL BDB: 5 componentes 0-10, notebook público obrigatório | bigquery-ai-hackathon/README.md:14; nfl-big-data-bowl-2021/README.md:14 | âncoras | Testar `git clone && run` numa máquina limpa; print de acurácia/precisão do classificador de golpe |
| 11 | **Rubric "humana" de analytics:** Useful / Informative / Interesting / Documented / Efficient / Novel (0-10 cada, 50 pts) | gemini-long-context/README.md:14 | 50 pts | "Useful" = salva dinheiro do usuário; "Novel" = PII on-device (offline) anti-golpe em PT |
| 12 | **Pacote de submissão único e limitado:** vídeo ≤3 min + writeup ≤3 páginas (med-gemma) | med-gemma-impact-challenge/README.md:14 | limite | VisionPsy: vídeo 2 min está dentro; writeup 2-3 páginas EN |
| 13 | **Múltiplas rodadas de review humano; multi-juiz por submissão; filtro de spam e de responsible-AI** | gemma-4-good-hackathon/solucao-736681.md:10; bigquery-ai-hackathon/solucao-612730.md:10 | processo | Tema PII/privacidade alinha com "responsible AI" — ponto positivo, não risco, se não houver dados reais |
| 14 | **Painel diverso e sênior julga** (~30 Googlers de eng/produto/devrel/marketing/design/research, 3 meses) | gemini-3/solucao-684102.md:10 | processo | Marketing/design no painel → presentation quality importa; sensores de "história" |

## 2) PROCESSO DE JUDGING (o que acontece de verdade)

- Filtro de baseline por requisitos essential (API do sponsor, vídeo presente, demo URL público e vivo) → depois expert review com rubric → deliberação final. [gemini-3/solucao-684102.md:10]
- Cada submissão é lida por humano, às vezes múltiplas vezes e por mais de um juiz; rodadas múltiplas para réduire viés. [bigquery-ai-hackathon/solucao-612730.md:10]
- Vencedores são **replicados** pelo painel; buracos gritantes ("glaring holes") eliminam. [bigquery-ai-hackathon/solucao-612730.md:10]
- Volume importa: 4.097 submissões em 1 semana → juízes leem pouco código, valorizam writeup+vídeo. [gemini-3/solucao-662567.md:10: "Forget the Code section... presentation quality"]
- Contas criadas no dia da submissão levantam suspeita de bot. [gemini-3/solucao-684102.md (comentário de participante)]

## 3) O QUE MOSTRAR NOS PRIMEIROS 15s E TIMING DO VÍDEO DE 2min

Fontes: [web] Devpost "6 tips for making a hackathon demo video" + help.devpost video best practices + dev.to "What judges actually score":
- Primeiros 15-30s = hook declarativo: "This is a tool that does X for Y" — problema + solução + pra quem, sem intro longa.
- Produto na tela em ≤10s; se não aparecer, cortam. Vídeo sem screen recording do produto funcionando pode desclassificar em alguns regulamentos.
- Alinhar cada cena ao item da rubric (impact / technical / creativity / presentation).

**Roteiro sugerido pro VisionPsy (2:00, produto PT-BR, submissão EN):**
- 0:00-0:15 — Hook: print real de golpe de Pix/WhatsApp (dados fictícios/anonimizados) + "R$ X mil perdidos por golpe no Brasil em 2025" + "VisionPsy: segurança no seu bolso" (texto EN na tela se a narração for EN; se PT-BR, legendas EN).
- 0:15-0:45 — Problema real + por que agora (origin story em 1 frase: "golpes explodiram pós-Pix; apps de banco não avisam antes da transferência").
- 0:45-1:30 — Produto funcionando no celular: tela de análise de mensagem suspeita → alerta vermelho → bloqueio; PII mascarada on-device (mostrar que CPF/telefone não sai do aparelho — highlight "offline / on-device").
- 1:30-1:50 — Prova técnica rápida: arquitetura 1 slide (modelo local, sem enviar dados pra nuvem) + métrica (precisão X% em dataset sintético PT-BR).
- 1:50-2:00 — Impacto + CTA: demo URL público (QR code na tela), repo GitHub, "teste agora".

## 4) ERROS QUE DESCLASSIFICAM (ranqueado por severidade)

| # | Erro | Fonte | Adaptação VisionPsy |
|---|------|-------|---------------------|
| 1 | **Sem vídeo ou sem demo funcionando / sem screen recording** → desclassificação direta em vários regulamentos | [web] Devpost video best practices | Vídeo obrigatório; gravar tela real, não mockup |
| 2 | **Demo quebrada/crash no judging; link morto; não público** → juízes pulam ou eliminam; "could not publicly access → filtered" | [web] Devpost; bigquery-ai-hackathon/solucao-612730.md:10; gemini-3 baseline "live, publicly accessible demo URL" | Testar URL público 24h antes; monitorar uptime; fallback (vídeo) se cair |
| 3 | **Demo live que juízes não acessam = 0 trářego de inferência** (relato real: HF Space sem nenhum acesso durante judging) | gemma-4-good-hackathon/solucao-736681.md:16 | Não depender só de live demo: vídeo mostra o funcionando; live é extra |
| 4 | **Artefatos não públicos (repo privado, dados fechados)** = eligibility "Open: no" | data-assistants-with-gemma/README.md:14; nfl-big-data-bowl-2021/README.md:14 (notebook público obrigatório) | Repo público + dados sintéticos; jamais dados reais |
| 5 | **Dados reais de pessoas / PII sem consentimento** → desclassificação por violação de privacidade/responsible-AI (regra explícita em BuildAthon, USAII, AI-DLC; filtro de "responsible use of AI policies" no BigQuery) | [web] techvora.drmgrdu.ac.in/buildathon.php; usaii.org terms; bigquery-ai-hackathon/solucao-612730.md:10 | VisionPsy VIRA ESSA OBJEÇÃO: mostrar mascaramento de CPF/telefone/email no próprio vídeo; dataset 100% sintético; LGPD mentioned no writeup |
| 6 | **Burlar regra explícita** → DQ imediato ("Teams found sharing flags will be disqualified") | ai-village-capture-the-flag-defcon31/README.md:14 | Usar só dados públicos/sintéticos; cite fontes |
| 7 | **Erro de submissão na plataforma ("Internal Error") no deadline** → precisa appeal; risco de exclusão | google-gemma-3n-hackathon/solucao-597689.md:1,10 | Submeter com 48h de folga; print da confirmação; pacote completo (GitHub app+server, APK, demo, writeup) |
| 8 | **Prometer demais / "glaring holes" entre o que o vídeo promete e o que o código entrega** → eliminado na replicação | bigquery-ai-hackathon/solucao-612730.md:10 | Cada claim do vídeo deve ter print/log no repo |
| 9 | **Intro longa sem produto na tela (>10-15s)** → juízes param de ver | [web] Devpost/dev.to | Hook no 0-15s (ver §3) |
| 10 | **Ignorar a rubric** → nota baixa mesmo com bom produto | [web] Devpost | Mapear cenas → critérios (Impact/Tech/Creativity/Presentation) |
| 11 | **Spam / submissão vazia** → filtrado | bigquery-ai-hackathon/solucao-612730.md:10 | Submissão completa e testada |

## 5) COMMUNITY REACH / VIRAL / TESTERS (prêmio 250 USDT)

**Lacuna local:** grep por community reach/viral/bounty/USDT/testers/waitlist em todos os 2.373 arquivos = 0 hits. A base é Kaggle puro. Fontes web:

- Hackathons cripto (ex.: Pi Network "Pi Next", pool em USDT): track **Community Engagement Awards** judged por **juízes + real user engagement + retention + community traction** — não basta signup, vale uso real e contínuo; Judges' Picks separados (25k/15k/10k USDT). [web] crypto.news, kucoin.com/news, minepi.com/pi-next. (A cifra de 250 USDT que você citou é ordem de track individual nesse tipo de evento.)
- Como conseguir testers antes do deadline [web angelhack.com, taikai.network, reddit r/GrowthHacking, r/SaaS]:
  1. Discord/Telegram do tema (fintech/segurança BR) — postar updates, early access, Q&A.
  2. Reddit/X: buscar gente reclamando do golpe exato que você resolve → DM direto ("vi seu post sobre X, fizemos uma solução, testa?").
  3. Hashtags + tag em influencers dev/fintech BR no X.
  4. Incentivo ao tester: acesso early + reconhecimento; valor pra ele, não só pra você.
  5. Métricas que juízes olham: submissão rate, uso real, retenção, menções — printar isso no writeup ("150 testers, 40% voltaram no dia seguinte").
  6. Canal próprio (Discord/Telegram/WhatsApp community) com updates — silêncio pós-signup mata tração.
- Viralidade orgânica documentada na própria base: participante ganhou ~87 subscribers no YouTube postando vídeo do projeto do hackathon [gemini-long-context/solucao-552419.md:149] — vídeo do projeto vira ativo de marketing.

**Adaptação VisionPsy:** comunidade natural = grupos de "golpe no Pix/WhatsApp" no WhatsApp/Telegram/Facebook BR + r/golpes no Reddit; pedir teste com print anonimizando dados; logar nº de testers e retenança no writeup EN (prova de tração pro Community Reach).

## 6) NARRATIVA VENCEDORA (origin story, problema real, por que agora)

- Texto oficial do sponsor já dá o arco: "build for the places that need it most... a community where **privacy is non-negotiable**" [gemma-4-good-hackathon/README.md:10 overview] → pro VisionPsy: "o brasileiro comum, sem plano pago, sem antivírus caro — privacy non-negotiable porque o dado é CPF/telefone dele".
- Juízes premiam "real world friction" e "compelling vision for a complete product" [gemini-3/solucao-684102.md:10; gemini-long-context/solucao-552419.md:10 "I would definitely use this"] → frase de fechamento do vídeo: "eu usaria isso hoje".
- Writeup com "very clear impact" ganha elogio explícito dos juízes [bigquery-ai-hackathon/solucao-612730.md:10] → seção "Impact" com número (ex.: % de golpes detectados em dataset sintético; R$ médio por golpe no BR segundo fontes públicas citadas).
- Estrutura: problema real (com print anônimo) → origin (por que agora: alta dos golpes pós-Pix) → produto → prova → CTA. [web] reskilll/masaischool guides de pitch 2-3 min.

## 7) CHECKLIST DE SUBMISSÃO — VisionPsy

- [ ] Vídeo 2:00 EN (ou PT-BR + legendas EN), hook ≤15s, produto na tela ≤10s, cenas mapeadas na rubric (Impact/Tech/Creativity/Presentation)
- [ ] Demo URL público e vivo, testado por terceiro 24h antes; vídeo não depende do live
- [ ] Repo GitHub público: README com clone→run em 5 min, LICENSE, dados 100% sintéticos, print de mascaramento de PII
- [ ] Writeup EN 2-3 páginas: problema, por que agora, arquitetura on-device, métricas, limitações, links (demo, repo, vídeo)
- [ ] Submeter com ≥48h de folga; salvar confirmação (print) — "Internal Error" existe [gemma-3n solucao-597689]
- [ ] Sem dados reais de pessoas em lugar nenhum (regra de DQ) [web BuildAthon/USAII + bigquery responsible-AI filter]
- [ ] Métricas de comunidade (testers, retenção) no writeup se houver track Community Reach (~250 USDT em hackathons cripto) [web Pi Next]
- [ ] Conta da equipe com histórico (não criada no dia) [gemini-3 solucao-684102]

## 8) LACUNAS DA BIBLIOTECA LOCAL (registrado)
- Rubricas truncadas em 600 chars no campo `metrica` do INDICE.json (ex.: gemma-4-good INDICE.json:8700 corta em "following crit") — completar via página pública.
- PLANO-MELHORIAS.md:86 admite: "Skill 08 (writeup de júri) adiada: fichas julgadas sem writeup vencedor nem rubric" — a própria base reconhece o buraco; skills-Hackthons-ganhador/README.md tem skill 08 só na fila.
- Zero cobertura de hackathons cripto/community-reach/USDT local.
