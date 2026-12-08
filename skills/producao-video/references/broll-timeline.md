# Modo 3 — B-roll, animações e fechamento na timeline viva

Encaixa animações (do Modo 2) e B-rolls sobre a **timeline atual ajustada pelo criador**, projetando cada peça pela `fala_ancora` e **preservando todos os cortes, lacunas (`<gap>`), overlays manuais, áudio, cor e timecodes de câmera** já feitos no editor.

*(Use `$PY` com o comando Python salvo em `$PERFIL`: `python3`, `py` ou `python`.)*

---

## Passo 1 — Escolher a rota conforme o editor do criador

- **Rota A — FCPXML vivo (DaVinci Resolve / Final Cut Pro — recomendado):** o criador exporta a timeline atual do editor em `.fcpxml`; usamos esse arquivo + `kit/transcricao.json` para projetar os apoios e devolvemos uma **cópia atualizada do próprio FCPXML** com os novos apoios em faixas livres acima das edições dele.
- **Rota B — Somente `.srt` da timeline viva (Premiere Pro / CapCut / sem FCPXML):** o criador exporta o `.srt` da timeline atual; geramos `work/plano-apoios.json` + uma **tabela pronta de marcação** (`entrega/tabela-apoios.md`) com timecode exato, faixa e arquivo de cada apoio. *(O Premiere Pro não importa `.fcpxml` nativamente sem conversão via DaVinci Resolve ou XtoCC.)*

Em projeto aberto do DaVinci Resolve, exporte backup `.drp` antes de qualquer alteração ([protocolo](esquemas-e-scripts.md#protocolo-davinci-resolve)).

**Pronto:** rota escolhida (A ou B), snapshot da timeline viva e `manifesto-apoios.json` (ou lista de B-rolls) confirmados. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-3-passo-2`.

---

## Passo 2 — Projetar apoios pela fala real e validar ritmo

1. Rode `projetar_apoios.py` conforme a rota:
   ```bash
   # Rota A (FCPXML vivo — converte automaticamente timecode de câmera do asset!):
   "$PY" "$S/projetar_apoios.py" --manifesto entrega/manifesto-apoios.json \
     --fcpxml "<timeline-do-editor.fcpxml>" --transcricao kit/transcricao.json \
     --saida work/plano-apoios.json --tabela entrega/tabela-apoios.md

   # Rota B (somente .srt da timeline viva):
   "$PY" "$S/projetar_apoios.py" --manifesto entrega/manifesto-apoios.json \
     --srt "<timeline-viva.srt>" --saida work/plano-apoios.json \
     --tabela entrega/tabela-apoios.md
   ```
   - **Se sair com código `1` (`suspeita_divergencia_tc_ou_fonte`):** pare e confira se o FCPXML e a transcrição pertencem à mesma gravação/fonte (em timelines multi-fonte, passe `--midia-ref "<nome-do-arquivo-principal>"`). Use `--permitir-nao-encontradas` somente após confirmar que o criador realmente deletou a maioria das falas.
2. Revise a saída:
   - **`nao_encontradas` (isoladas):** falas removidas pelo criador na edição manual — mantenha esses apoios fora da montagem e liste na entrega.
   - **`baixa_confianca` (score < 0.70):** compare `texto_achado` com `fala_ancora` e ajuste `inicio`/`fim` em `work/plano-apoios.json` se for a ocorrência certa.
3. Valide ritmo e cobertura com os parâmetros de `$PERFIL`:
   ```bash
   "$PY" "$S/checar_cobertura.py" work/plano-apoios.json --duracao <duracao_viva_s> \
     --perfil "$PERFIL" --saida work/cobertura-final.json
   ```
   - **Vão curto de rosto:** proponha estender uma cobertura para emendar colada ou cobrir o vão com B-roll curto.
   - **B-roll curto para a fala:** diferença até ~20% pode desacelerar suavemente; diferença maior pede corte para outro plano ou retorno natural ao rosto (evite congelar frame).

**Pronto:** `work/plano-apoios.json` validado (`baixa_confianca` resolvida e `checar_cobertura.py` limpo). Grave na 1ª linha de `NOTAS.md`: `proximo: modo-3-passo-3`.

---

## Passo 3 — Conferir transparência e gerar entrega de timeline

1. **Verifique todo overlay antes de encaixar:**
   ```bash
   "$PY" "$S/qa_quadros.py" "<arquivo_overlay>" --saida "work/qa/<id>" --exigir-alfa
   ```
   Se reprovar (sem canal alfa ou 100% opaco), devolva ao Modo 2 para re-exportar em ProRes 4444 ou WebM VP9 alpha.
2. **Entregue conforme a rota:**
   - **Rota A (patch não-destrutivo sobre o FCPXML do editor):**
     ```bash
     "$PY" "$S/exportar_edl.py" --fcpxml-base "<timeline-do-editor.fcpxml>" \
       --apoios work/plano-apoios.json --saida entrega
     ```
     Gera `entrega/<nome>-com-apoios.fcpxml` preservando duração total, `<gap>`s, overlays manuais, áudio, cor e timecodes de câmera, conectando os novos apoios em faixas livres acima das existentes (em ordem FCPXML 1.9 válida). Falha com `exit 1` se algum arquivo listado em `plano-apoios.json` não existir no disco.
   - **Rota B (SRT / Premiere / CapCut):** entregue `entrega/tabela-apoios.md` + `work/plano-apoios.json` com timecode exato, faixa e caminho de cada apoio (ou peça o `.fcpxml` se o criador migrar pelo DaVinci Resolve).
   - **Peças fixas do canal:** adicione CTA, tela final, trilha ou clique somente se o criador cadastrou seus próprios arquivos em `$PERFIL`.

**Pronto:** todos os overlays aprovados em `--exigir-alfa`, zero arquivo ausente e FCPXML atualizado (Rota A) ou tabela de marcação (Rota B) gerados. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-3-passo-4`.

---

## Passo 4 — QA visual e checklist de entrega

1. Se houver um render prévio da timeline montada, rode `qa_quadros.py <mp4> --saida work/qa` e abra `work/qa/folha-qa.png` para confirmar zero quadro preto, zero Media Offline e rosto livre sob overlays.
2. Escreva `entrega/ENTREGA.md` e entregue no chat:
   - duração da timeline viva preservada, `%` de cobertura visual e resumo de `gaps` / overlays manuais mantidos;
   - tabela de apoios conectados (faixa, timecode de entrada, duração e score da `fala_ancora`);
   - apoios não utilizados (com motivo) e eventuais vãos curtos pendentes;
   - caminho do `<nome>-com-apoios.fcpxml` (Rota A) ou `tabela-apoios.md` (Rota B).

**Pronto:** checklist entregue sem arquivo ausente nem overlay opaco, e 1ª linha de `NOTAS.md` marcada como `proximo: concluido (modo-3)`.
