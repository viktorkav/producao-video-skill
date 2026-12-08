---
name: producao-video
description: "Fluxo completo de pós-produção de vídeo em 4 modos — decupagem de vídeo longo (limpeza de erros/retomadas e bordas por forma de onda), animações lendo o Design System da vault do criador, encaixe de B-roll/animações na timeline e cortes sociais resumidos (Reels/Shorts/TikTok/X) — com entrevista de calibração na 1ª execução e scripts determinísticos."
---

# Produção de Vídeo

Fluxo unificado de pós-produção, **neutro em identidade visual** (sempre lê o Design System e as preferências da vault do próprio criador) e desenhado para rodar bem até em **modelos intermediários** — separando decisões editoriais em passos curtos e deixando medições de áudio, detecção de retomadas, ritmo de cobertura, legenda, timeline e QA visual para scripts determinísticos.

A pasta desta skill mora onde este `SKILL.md` está (`SKILL_DIR`). Os scripts ficam em `$SKILL_DIR/scripts/` (`S`) e todos têm `--help`.

## Comunicação com o criador

- Fale em **português simples e direto**, sem jargão técnico sem explicação. Ao citar termos como `FCPXML`, `EDL`, `LUFS`, `Whisper`, `canal alfa` ou `lista de escuta`, explique em 1 frase curta o que significam na prática.
- Em toda pausa que pede resposta, deixe óbvio o que você acabou de fazer e como responder (ex.: *"Pode responder só `sim` para seguir com as recomendadas, ou diga só o número que quer mudar"*).
- Quando precisar de um vídeo, lembre que ele pode **arrastar o arquivo pro chat** ou informar o caminho da pasta.

## Regras universais (valem nos 4 modos)

1. **Identidade visual vem sempre do criador.** Nunca invente paleta, tipografia ou estilo paralelo: leia o Design System salvo em `perfil.md` (dentro da vault dele). Sem Design System configurado ainda, pergunte antes de criar qualquer visual.
2. **Arquivo original é somente leitura.** Nunca mover, renomear ou sobrescrever mídia de origem. No editor (DaVinci Resolve, Premiere etc.), crie sempre backup/checkpoint antes de qualquer alteração e preserve ajustes manuais em revisões.
3. **Timestamp de transcrição não é borda de corte.** Toda emenda passa pela medição de forma de onda (`bordas.py`, RMS em janelas de `20 ms`) e gera a **lista de escuta** ordenada por risco com timecode.
4. **Aprovar barato antes de renderizar caro.** Em corte social, valide o texto corrido antes de montar. Em animações, valide **1 peça piloto** com voz antes de produzir o lote inteiro. Em vídeo longo, trabalhe por partes.
5. **Revisão ensina a skill.** Todo ajuste pedido pelo criador guarda a versão anterior (`work/v<N>/`), corrige na fonte (JSON/código) e, se for preferência recorrente, pergunta se deve virar regra fixa no `perfil.md`.

## Roteamento (escolha só o guia do modo pedido)

- **Primeira execução (não existe `$SKILL_DIR/perfil.md`):** pare tudo e siga [onboarding.md](references/onboarding.md) antes de mexer em qualquer vídeo.
- **Modo 1 — Decupagem de vídeo longo** *(gravação bruta com erros/retomadas → esqueleto limpo na timeline + lista de escuta)*: leia [decupagem.md](references/decupagem.md).
- **Modo 2 — Animar vídeo longo** *(criar animações/gráficos em Remotion ou similar lendo o Design System da vault, com piloto, ritmo de cobertura e manifesto)*: leia [animar.md](references/animar.md).
- **Modo 3 — B-roll, animações e fechamento na timeline** *(encaixar apoios, overlays e peças fixas do criador na timeline viva + QA visual)*: leia [broll-timeline.md](references/broll-timeline.md).
- **Modo 4 — Cortes sociais / resumos** *(transformar vídeo longo ou trecho sem música em Reels, Shorts, TikTok ou X, sem frases abertas e sem destaques irrelevantes)*: leia [cortes-sociais.md](references/cortes-sociais.md).
- **Esquemas de JSON, transcrição e uso dos scripts:** consulte [esquemas-e-scripts.md](references/esquemas-e-scripts.md) quando precisar.
- **Retomada:** leia a 1ª linha de `<projeto>/NOTAS.md` (ou `_estado.md`) e retome do primeiro passo incompleto.
- **Pedido ambíguo** (ex.: mandou um vídeo sem dizer o que quer): pergunte em 1 linha qual modo quer rodar (`1` Decupar gravação bruta · `2` Criar animações · `3` Encaixar B-roll/animações na timeline · `4` Fazer corte resumido social).

## Organização padrão de uma pasta de trabalho

```text
<pasta_trabalho>/<AAAAMMDD>-<slug>/
  NOTAS.md            # estado na 1ª linha, modo, fonte, decisões, exclusões e revisões
  kit/                # link para fonte (somente leitura), audio16k.wav, transcricao.json
  work/               # plano.json, tentativas.json, bordas.json, lista-escuta.md, mapa-cenas.md, qa/, v1/
  entrega/            # MP4, legenda.srt, FCPXML/EDL, manifesto-apoios.json, ENTREGA.md
```

## Revisão (qualquer modo)

1. Registre o comentário literal do criador em `NOTAS.md` (`## Revisão (<data>)`) com causa e mudança.
2. Copie a entrega anterior para `work/v<N>/` antes de gerar a nova.
3. Corrija sempre na fonte (`work/plano.json`, `cenas.json` ou código da peça), re-execute apenas os passos afetados e entregue de volta com o que mudou.
4. Se o ajuste revelar preferência recorrente, pergunte em 1 linha: *"Quer que eu salve isso como regra fixa no seu `perfil.md` para os próximos vídeos?"*
