---
name: producao-video
description: "Fluxo completo de pós-produção de vídeo em 4 modos — decupagem de vídeo longo (limpeza de erros/retomadas e bordas por forma de onda), animações lendo o Design System da vault do criador, encaixe de B-roll/animações sobre a timeline viva e cortes sociais resumidos (Reels/Shorts/TikTok/X) — com calibração guiada na 1ª execução e scripts determinísticos."
---

# Produção de Vídeo

Fluxo unificado de pós-produção, **neutro em identidade visual** (lê o Design System da vault do criador quando existe) e estruturado para rodar com precisão até em **modelos intermediários**: separa decisões editoriais em passos curtos com critério `Pronto:` e delega medições de áudio, detecção de retomadas, projeção sobre timeline viva, ritmo de cobertura, legenda, exportação e QA visual para scripts determinísticos.

- **Pasta da skill (`SKILL_DIR`):** onde este `SKILL.md` está; scripts em `$SKILL_DIR/scripts/` (`S`), todos com `--help`.
- **Perfil persistente (`PERFIL`):** `~/.config/producao-video/perfil.md` *(Windows: `%USERPROFILE%\.config\producao-video\perfil.md`)*. Fica fora da pasta da skill para sobreviver a atualizações e ser compartilhado entre Claude Code, Codex, Antigravity e outros agentes. Se o criador preferir guardar o perfil na vault, `~/.config/producao-video/perfil.md` guarda apenas `perfil_vault: <caminho>`.

## Comunicação com o criador

- Fale em **português simples e direto**, traduzindo termos técnicos em 1 frase curta (`FCPXML`, `EDL`, `LUFS`, `canal alfa`, `lista de escuta`).
- Em toda pausa que pede resposta, informe o que terminou e como responder (ex.: *"Pode responder só `sim` para aceitar as recomendadas, ou diga só o número que quer mudar"*).
- Quando precisar de um vídeo, lembre que ele pode **arrastar o arquivo pro chat** ou informar o caminho.

## Regras universais (valem nos 4 modos)

1. **Identidade visual vem do criador:** leia o Design System apontado em `PERFIL`. Sem Design System configurado ainda, pergunte antes de criar qualquer peça visual.
2. **Original somente leitura e backup antes de mutar:** mantenha a mídia de origem intacta; em projetos de editor, exporte backup antes de alterar e preserve ajustes manuais em revisões.
3. **Bordas medidas na forma de onda:** passe toda emenda por `bordas.py --perfil "$PERFIL"` (RMS em janelas de `20 ms`, com limite de extensão para evitar puxar a palavra seguinte) e entregue a `lista-escuta.md`.
4. **Aprovar barato antes de renderizar caro:** em cortes sociais, valide o texto corrido antes de montar; em animações, valide **1 peça piloto** com voz antes do lote; em vídeos longos, trabalhe por partes.
5. **Estado gravado para retomada:** ao fechar cada passo, atualize a **1ª linha** de `<projeto>/NOTAS.md` com `estado: modo-<M>-passo-<P>`.

## Roteamento (leia apenas o guia do modo ativo)

- **Sem `$PERFIL` (1ª execução):** siga [onboarding.md](references/onboarding.md) (rápido de 1 rodada se o usuário já mandou uma tarefa específica, ou completo em 3 rodadas).
- **Modo 1 — Decupagem de vídeo longo:** leia [decupagem.md](references/decupagem.md).
- **Modo 2 — Animar vídeo longo:** leia [animar.md](references/animar.md).
- **Modo 3 — B-roll, animações e fechamento na timeline viva:** leia [broll-timeline.md](references/broll-timeline.md).
- **Modo 4 — Cortes sociais / resumos:** leia [cortes-sociais.md](references/cortes-sociais.md).
- **Esquemas JSON, transcrição, padrões de ritmo e protocolo Resolve:** fonte única em [esquemas-e-scripts.md](references/esquemas-e-scripts.md).
- **Retomada:** leia a 1ª linha de `<projeto>/NOTAS.md` (`estado: ...`) e retome do passo seguinte.
- **Pedido sem modo explícito:** pergunte em 1 linha (`1` Decupar gravação · `2` Criar animações · `3` Encaixar B-roll/animações na timeline · `4` Fazer corte resumido social).

## Pasta de trabalho padrão

```text
<pasta_trabalho>/<AAAAMMDD>-<slug>/
  NOTAS.md            # 1a linha: "estado: modo-X-passo-Y"; fonte, decisoes, exclusoes, revisoes
  kit/                # link para fonte (somente leitura), audio16k.wav, transcricao.json
  work/               # plano.json, tentativas.json, bordas.json, lista-escuta.md, cenas.json, qa/, v1/
  entrega/            # MP4, legenda.srt, FCPXML/EDL, manifesto-apoios.json, ENTREGA.md
```

## Revisão (qualquer modo)

1. Registre o comentário literal do criador em `NOTAS.md` (`## Revisão (<data>)`) com causa e mudança.
2. Copie a entrega anterior para `work/v<N>/` antes de gerar a nova.
3. Corrija na fonte (`work/plano.json`, `cenas.json` ou código da peça), rode somente os passos afetados e re-entregue.
4. Se o ajuste revelar preferência recorrente, pergunte em 1 linha: *"Quer salvar isso como regra fixa no seu `perfil.md` para os próximos vídeos?"*
