# PLANO DA JANELA — 11 a 17/01/2027 (submissão VisionPsy / DoraHacks)

Janela abre 11/01/2027 09:00 -03 e fecha **17/01/2027 13:00 -03**. Julgamento 18–19/01.
Prêmios: 1º 1.250 / 2º 750 / 3º 500 USDT + 250 Community Reach.
Login na DoraHacks **somente via GitHub @andriamaro** (login por e-mail cria conta duplicada vazia — armadilha).
Nada é submetido sem o Andri aprovar. Cron de lembrete: 11/01 09:00 e 14/01 09:00.

## Checklist do que falta (estado em 01/01/2027)

- [ ] Eval golpes n=270 (QR v3) terminando → atualizar RESULTS §2, README, run.sh, SUBMISSAO, WRITEUP (n 240→270)
- [ ] Merge LoRA→GGUF na Vast (docs/MERGE_LORA_VAST.md + src/merge_lora_gguf.py) → release v0.2-lora → re-eval do modelo mergeado (critério pré-registrado) → setup.sh baixa o mergeado → `./run.sh` em clone limpo reproduz 0.922 em 1 comando
- [ ] Vídeo final (filmagem só DENTRO da janela): roteiro docs/ROTEIRO_VIDEO.md, slides src/gerar_video.py com n finais → release v0.3-video
- [ ] Community Reach: Andri posta docs/COMMUNITY_REACH_POST.md (r/golpes, grupos BR) com link do repo → logar nº de testers
- [ ] Submissão DoraHacks: repo + vídeo + 3 perguntas (docs/SUBMISSAO.md) → print da confirmação

## Dia a dia

| Dia | Ação |
|---|---|
| **11/01 09:00** | Submeter CEDO (não deixar pro fim — "Internal Error" existe em DoraHacks). Anexar: repo, release do vídeo, 3 respostas de docs/SUBMISSAO.md. Tirar print da confirmação. |
| 11/01 | Post Community Reach (Andri posta pessoalmente) → commencer a logar testers (issues/Discussions do repo). |
| 11–13/01 | Filmar o vídeo final dentro da janela (integração LoRA = melhoria declarada da semana: 0.64→0.87). Publicar release v0.3-video e atualizar README/links. |
| 14/01 09:00 | Conferir que a submissão está confirmada; se nova melhoria medida, atualizar números e re-submeter/atualizar. |
| 15–16/01 | Margem: clone limpo + `./setup.sh && ./run.sh demo` testado; CI verde; nada de mudança em pilar medido sem critério pré-registrado. |
| **17/01 antes de 13:00 -03** | Confirmar submissão final no ar; print; pare. |

## Regras da casa (inalteráveis)

1. Critério pré-registrado ANTES de medir qualquer mudança; n sempre declarado; antes/depois lado a lado no RESULTS.md.
2. Morte com número não reverte silenciosamente; número que não separa não entra; nenhum pilar medido muda sem re-eval.
3. Treino pesado só na Vast.ai (GPU local é compartilhada e morre); custo reportado, máquinas destruídas, teto US$ 0,60/h.
4. Vídeo final só dentro da janela 11–17/01. Fora da janela é só ensaio.
5. Dataset 100% sintético (seed=42); sem PII real; sem nuvem no produto final; sem chaves.
6. Tudo salvo em arquivo no repo e commitado/pushado — qualquer agente herda se a quota acabar.
