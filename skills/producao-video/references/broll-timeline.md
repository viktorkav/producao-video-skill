# Modo 3 — B-roll, animações e fechamento na timeline viva

Encaixa animações (do Modo 2) e B-rolls sobre a **timeline atual ajustada pelo criador**, projetando cada peça pela `fala_ancora` para respeitar cortes, trims e reordenações manuais feitos no editor.

---

## Passo 1 — Ler a timeline viva do editor

1. Peça ao criador (ou exporte do editor) a fotografia atual da timeline em um destes formatos:
   - **FCPXML exportado do editor** (DaVinci Resolve / Premiere / Final Cut — preserva cada trim e corte manual feito na V1) + `kit/transcricao.json` da gravação original; **ou**
   - **Legenda `.srt`** exportada diretamente da timeline viva.
2. Em projeto aberto do DaVinci Resolve, faça backup `.drp` antes de qualquer alteração ([protocolo](esquemas-e-scripts.md#protocolo-davinci-resolve)).

**Pronto:** snapshot da timeline viva (`.fcpxml` + transcrição, ou `.srt`) e `manifesto-apoios.json` (ou lista de B-rolls) confirmados. Atualize a 1ª linha de `NOTAS.md` para `estado: modo-3-passo-2`.

---

## Passo 2 — Projetar apoios pela fala real e validar ritmo

1. Projete o manifesto sobre a timeline viva usando `projetar_apoios.py`:
   ```bash
   # Via FCPXML da timeline viva (recomendado — também gera plano-vivo.json atualizado!):
   python3 "$S/projetar_apoios.py" --manifesto entrega/manifesto-apoios.json \
     --fcpxml "<timeline-do-editor.fcpxml>" --transcricao kit/transcricao.json \
     --saida work/plano-apoios.json --plano-vivo work/plano-vivo.json

   # Alternativa via .srt exportado da timeline viva:
   python3 "$S/projetar_apoios.py" --manifesto entrega/manifesto-apoios.json \
     --srt "<timeline-viva.srt>" --saida work/plano-apoios.json
   ```
2. Revise a saída do script:
   - **`nao_encontradas`:** falas que o criador cortou na revisão manual — mantenha esses apoios fora da montagem (sem reinserir fala removida) e registre na entrega.
   - **`baixa_confianca` (score < 0.70):** compare `texto_achado` com `fala_ancora` e ajuste `inicio`/`fim` em `work/plano-apoios.json` se for a ocorrência certa.
3. Valide ritmo e cobertura com as regras de `$PERFIL`:
   ```bash
   python3 "$S/checar_cobertura.py" work/plano-apoios.json --duracao <duracao_viva_s> \
     --perfil "$PERFIL" --saida work/cobertura-final.json
   ```
   - **Vão curto de rosto:** proponha estender uma cobertura para emendar colada ou cobrir o vão com B-roll curto.
   - **B-roll curto para a fala:** diferença até ~20% pode desacelerar suavemente; diferença maior pede corte para outro plano ou retorno natural ao rosto (evite congelar frame).

**Pronto:** `work/plano-apoios.json` validado (`baixa_confianca` resolvida e `checar_cobertura.py` limpo). Atualize a 1ª linha de `NOTAS.md` para `estado: modo-3-passo-3`.

---

## Passo 3 — Conferir transparência e exportar timeline multi-faixa

1. **Verifique todo overlay antes de encaixar:**
   ```bash
   python3 "$S/qa_quadros.py" "<arquivo_overlay>" --saida "work/qa/<id>" --exigir-alfa
   ```
   Se reprovar (sem canal alfa ou 100% opaco), devolva ao Modo 2 para re-exportar em ProRes 4444 ou WebM VP9 alpha.
2. **Exporte o FCPXML 1.9 multi-faixa** (preservando os cortes do `plano-vivo.json` na V1 + telas cheias na `lane 2` / V3 + overlays na `lane 3` / V4):
   ```bash
   python3 "$S/exportar_edl.py" work/plano-vivo.json --midia "<fonte>" \
     --apoios work/plano-apoios.json --saida entrega
   ```
   - `exportar_edl.py` falha explicitamente (exit 1) se algum arquivo listado em `plano-apoios.json` não existir no disco, evitando entregas silenciosamente incompletas.
   - **Importação no editor:** o criador importa `entrega/<slug>.fcpxml` no DaVinci Resolve / Premiere / Final Cut (o `.edl` sai junto como referência de cortes e comentários `* APOIO`, mas **o `.fcpxml` é quem carrega as múltiplas faixas e a cadência exata**).
   - **Peças fixas do canal:** adicione CTA, tela final, trilha ou clique somente se o criador cadastrou seus próprios arquivos em `$PERFIL`.

**Pronto:** todos os overlays aprovados em `--exigir-alfa`, zero arquivo ausente e `entrega/<slug>.fcpxml` gerado com código `0`. Atualize a 1ª linha de `NOTAS.md` para `estado: modo-3-passo-4`.

---

## Passo 4 — QA visual e checklist de entrega

1. Se houver um render prévio da timeline montada, rode `qa_quadros.py <mp4> --plano work/plano-vivo.json --saida work/qa` e abra `work/qa/folha-qa.png` para confirmar zero quadro preto, zero Media Offline e rosto livre sob overlays.
2. Escreva `entrega/ENTREGA.md` e entregue no chat:
   - duração da timeline viva e `%` de cobertura visual;
   - tabela de apoios conectados (faixa, timecode de entrada, duração e score da `fala_ancora`);
   - lista de apoios não utilizados (com motivo, ex.: fala removida) e eventuais vãos curtos pendentes;
   - caminho do `.fcpxml` pronto para importar.

**Pronto:** checklist entregue sem arquivo ausente nem overlay opaco, e 1ª linha de `NOTAS.md` marcada como `estado: modo-3-entregue`.
