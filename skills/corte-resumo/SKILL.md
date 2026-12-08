---
name: corte-resumo
description: "Transforma um vídeo longo (ou trecho sem música) em um corte resumido autônomo para Reels, Shorts, TikTok ou X, com calibração por entrevista na primeira execução, seleção editorial por partes, portão anti-frase-aberta, bordas medidas por forma de onda, lista de escuta, montagem (MP4/.srt ou timeline EDL/FCPXML/Resolve) e QA visual."
---

# Corte Resumo

Transforma gravações longas em cortes fechados e naturais, feitos para rodar redondo mesmo em modelos intermediários — separando julgamento editorial em etapas curtas e deixando bordas, áudio, legendas, exportação de timeline e QA para scripts determinísticos.

A pasta da skill mora onde este `SKILL.md` está (`SKILL_DIR`). Os scripts ficam em `$SKILL_DIR/scripts/` (`S`) e todos têm `--help`.

## Comunicação com o usuário

- Fale em **português simples e direto**, sem jargão técnico sem explicação. Quando mencionar um termo técnico (`FCPXML`, `EDL`, `LUFS`, `Whisper`, `lista de escuta`), explique em poucas palavras o que ele faz na prática.
- Em toda pausa que exigir resposta, diga claramente o que você acabou de fazer e como o usuário pode responder (ex.: *"Pode responder só `sim` para seguir com as recomendadas, ou me diga só o número que quer mudar"*).
- Quando precisar do arquivo de vídeo, lembre que ele pode simplesmente **arrastar o vídeo para o chat** ou informar o caminho/pasta do arquivo.

## Princípios de ouro (nunca violar)

1. **Nunca resumir um vídeo grande inteiro de uma vez.** Vídeo acima de ~5 min sempre passa primeiro pelo mapa de blocos temáticos (por partes) e escolhe **um único eixo/tese** fechado — nunca tenta enfiar todos os assuntos num corte só.
2. **Nunca cortar vídeo antes de aprovar o texto corrido.** Toda frase precisa fechar pensamento e gramática. Se uma emenda deixa frase aberta, referente solto ("isso aí", "aquele negócio") ou muda o sentido original, reprova no portão editorial antes de tocar no `ffmpeg` ou no editor.
3. **Orçamento rígido de destaques e B-roll.** Destaque visual ou texto na tela só entra para reforçar a tese central (número-chave, prova, contraste, conclusão). Detalhe secundário não ganha destaque.
4. **Timestamp do Whisper não é borda de corte.** Toda emenda passa pela medição de forma de onda (`bordas.py`, janelas de `20 ms`) para eliminar cabeça/cauda cortada, sílaba vazada e silêncio frouxo, gerando a **lista de escuta** ordenada por risco.
5. **Arquivo original é somente leitura.** Nunca mover, renomear ou sobrescrever a mídia de origem. No editor (DaVinci Resolve/Premiere), sempre criar checkpoint/cópia antes de alterar timeline.

## Roteamento

- **Primeira execução (sem `perfil.md` em `$SKILL_DIR/perfil.md`):** pare aqui e execute [onboarding.md](references/onboarding.md) (entrevista em 3 rodadas estilo `grill-me`) antes de processar qualquer vídeo.
- **Novo corte (já existe `perfil.md`):** siga os Passos `0` a `6`.
- **Revisão de um corte já entregue:** siga [Revisão](#revisão).
- **Retomar corte parado:** leia a 1ª linha de `<trabalho>/NOTAS.md` e continue do primeiro passo incompleto.
- **Atualizar preferências:** edite `$SKILL_DIR/perfil.md` ou rode a calibração novamente.

---

## Passo 0 — Abertura rápida

1. Leia `$SKILL_DIR/perfil.md`.
2. Cheque o que já veio no pedido do usuário (arquivo/link de vídeo, roteiro opcional, foco/tema desejado). Só pergunte o que faltar — numa única rodada curta, com `(Recomendado)` em primeiro para que `"sim"` destrave o fluxo.
3. Crie a pasta de trabalho `<pasta_trabalho>/<AAAAMMDD>-<slug>/`:
   ```text
   NOTAS.md          # estado na 1ª linha, fonte, tese, exclusões, decisões e revisões
   kit/              # link para fonte (somente leitura), audio16k.wav, transcricao.json
   work/             # mapa-blocos.md, plano.json, roteiro-corte.txt, bordas.json, lista-escuta.md, qa/
   entrega/          # corte.mp4, legenda.srt, corte.edl / corte.fcpxml, ENTREGA.md
   ```
4. **Pronto:** `perfil.md` lido, fonte localizada (sem modificar o original) e `NOTAS.md` iniciado com `estado: passo-1`.

---

## Passo 1 — Ingestão e transcrição por palavra

1. Extraia o áudio de referência (16 kHz mono):
   ```bash
   ffmpeg -hide_banner -y -i "<fonte>" -map 0:a:0 -ac 1 -ar 16000 kit/audio16k.wav
   ```
2. Gere ou importe a transcrição **com timestamps por palavra** em `kit/transcricao.json`, usando o motor salvo em `perfil.md` (ex.: `mlx-whisper`, `faster-whisper`, `whisper` CLI ou JSON/SRT exportado do editor — formatos aceitos por `montar.py` estão em [edicao-e-qa.md](references/edicao-e-qa.md)).
   - Se já houver transcrição da mesma fonte na pasta do projeto, reaproveite.
   - Limpe alucinações óbvias de silêncio, música ou vinheta.
3. Se o usuário forneceu roteiro escrito, use-o só como referência de grafia de nomes/termos — **vale o que foi falado na gravação**.

**Pronto:** `kit/transcricao.json` cobre toda a fala útil com tempos por palavra, sem buracos nem alucinações óbvias. Atualize `NOTAS.md` (`estado: passo-2`).

---

## Passo 2 — Mapa de blocos e escolha de ângulo (por partes)

Leia [editorial.md](references/editorial.md#mapa-de-blocos-por-partes).

1. **Se o vídeo tiver mais de 5 minutos:** divida a transcrição em blocos temáticos de 1 a 3 minutos em `work/mapa-blocos.md`, registrando para cada bloco:
   - `[início – fim]` e assunto em 1 linha;
   - classificação: `NÚCLEO` (tem argumento/prova/conclusão), `CONTEXTO` (ajuda a entender), `SECUNDÁRIO` (detalhe lateral) ou `PROIBIDO` (patrocínio, oferta, CTA do canal, vinheta, cacoete, erro de gravação).
2. Proponha **2 a 3 opções de ângulo fechado** (cada uma com: tese em 1 frase, gancho dos 3 primeiros segundos, duração estimada dentro do alvo de `perfil.md` e quais blocos usa). Marque a melhor como `(Recomendado)`.
3. **Parada curta (se o usuário não fechou o ângulo no pedido e o vídeo > 5 min):** mostre as 2–3 opções numeradas e espere a escolha dele antes de montar o roteiro. *(Vídeo curto ≤ 5 min ou tema único já definido: siga direto com o ângulo óbvio e registre em `NOTAS.md`.)*

**Pronto:** 1 única tese fechada escolhida, blocos `PROIBIDO` isolados e duração-alvo definida. Atualize `NOTAS.md` (`estado: passo-3`).

---

## Passo 3 — Roteiro do corte e Portão Editorial

Leia [editorial.md](references/editorial.md#portão-editorial-5-travas).

1. Selecione de `3` a `8` trechos contínuos que formam um arco autônomo:
   - `GANCHO` (primeiros `2–4 s`, cria tensão/curiosidade real);
   - `CONTEXTO` (mínimo necessário para entender sem ver o vídeo longo);
   - `DESENVOLVIMENTO / PROVA` (o coração do argumento, sem voltas);
   - `CONCLUSÃO` (fechamento real — resposta, resultado, virada ou lição).
2. Grave `work/plano.json` (schema completo em [edicao-e-qa.md](references/edicao-e-qa.md#formato-do-planojson)), contendo `trechos`, `destaques` (respeitando o limite do `perfil.md`, cada um com justificativa ligada à tese) e `correcoes` de grafia para legenda.
3. Gere `work/roteiro-corte.txt` com a fala corrida exata dos trechos concatenados, separada por `[CORTE]`, e preencha o **Portão Editorial (5 travas obrigatórias)** em `work/portao-editorial.md`:
   - **Trava 1 — Zero frase aberta:** conferir a última frase de cada trecho e a emenda com o próximo. Nenhuma frase pode terminar em gancho quebrado, vírgula solta ou conectivo sem conclusão.
   - **Trava 2 — Zero referente órfão:** nenhum "isso", "ele", "esse cara", "aquele teste" sem explicação dentro do próprio corte.
   - **Trava 3 — Hierarquia de importância:** todo trecho e todo destaque aponta para a tese central; detalhe lateral sai.
   - **Trava 4 — Fidelidade de sentido:** afirmações, negações, números e qualificadores ("talvez", "no meu caso") preservados.
   - **Trava 5 — Orçamento de tempo:** soma dos trechos dentro da faixa definida em `perfil.md` (nunca deixar estourar em corte longo perdido).
4. **Se qualquer trava falhar:** corrija `work/plano.json` e revalide antes de continuar.
5. **Ponto de aprovação (quando `aprovar_texto_antes: sim` no `perfil.md`):** apresente `work/roteiro-corte.txt`, duração estimada, tabela de destaques e o que ficou de fora. Espere o "ok" ou ajustes do criador antes do Passo 4.

**Pronto:** todas as 5 travas com `PASSOU`, texto corrido aprovado (quando configurado) e `work/plano.json` pronto. Atualize `NOTAS.md` (`estado: passo-4`).

---

## Passo 4 — Portão de bordas pela forma de onda

Nunca monte com os timestamps crus do Whisper. Rode:

```bash
python3 "$S/bordas.py" work/plano.json --midia "<fonte>" --corrigir \
  --saida work/bordas.json --lista work/lista-escuta.md
```

- O script mede o envelope RMS em janelas de `20 ms` ao redor de cada `inicio` e `fim` na mídia real.
- Detecta **cabeça cortada** (fala já começou antes do `in`), **cauda cortada** (sílaba final engolida no `out`), **sílaba vazada** e **silêncio excessivo** nas bordas, e desloca automaticamente para o silêncio limpo mais próximo (preservando respiro natural).
- Rode novamente sem `--corrigir` para confirmar que saiu com código `0` (ou que as únicas emendas restantes em risco são retomadas sem silêncio, devidamente listadas no topo de `work/lista-escuta.md`).
- Emenda sem silêncio automático fica marcada como `ALTO RISCO` na lista de escuta com o timecode exato para o criador conferir de ouvido.

**Pronto:** `work/bordas.json` conferido, `work/plano.json` com bordas ajustadas no silêncio e `work/lista-escuta.md` gerada. Atualize `NOTAS.md` (`estado: passo-5`).

---

## Passo 5 — Montagem, legenda e/ou timeline editável

Siga o modo de entrega definido em `perfil.md` (detalhes em [edicao-e-qa.md](references/edicao-e-qa.md)):

- **Entrega em vídeo pronto (`mp4` / `ambos`):**
  ```bash
  python3 "$S/montar.py" work/plano.json --midia "<fonte>" \
    --transcricao kit/transcricao.json --saida entrega \
    --formato "<16x9|9x16-crop|9x16-enquadrado>" --lufs -14
  ```
  Gera `entrega/<slug>.mp4` (micro-fades de áudio nas emendas, normalização `-14 LUFS`, encode por hardware quando disponível com fallback portátil) e `entrega/legenda.srt` (quebra inteligente sem terminar linha em preposição/artigo fraco, com `correcoes` aplicadas).
  - Releia `entrega/legenda.srt` inteiro contra a fala: corrija nomes próprios, números e qualquer palavra órfã da frase seguinte em `correcoes` do `plano.json` e rode `montar.py --so-legenda`.

- **Entrega em timeline editável (`timeline` / `ambos` — DaVinci Resolve, Premiere, Final Cut, CapCut):**
  ```bash
  python3 "$S/exportar_edl.py" work/plano.json --midia "<fonte>" --saida entrega
  ```
  Gera `entrega/<slug>.fcpxml` e `entrega/<slug>.edl` com os cortes já travados no silêncio, cores por função do arco (`Gancho`, `Contexto`, `Prova`, `Conclusão`) e marcadores nos pontos de destaque/B-roll aprovados.
  - Se o usuário usa **DaVinci Resolve com automação/MCP**, respeite o protocolo de segurança de [edicao-e-qa.md](references/edicao-e-qa.md#protocolo-davinci-resolve): checkpoint `.drp` antes de mexer e preservação de ajustes manuais.

**Pronto:** artefatos configurados em `perfil.md` gerados, duração e loudness conferidos (`-14 ± 0,5 LUFS` quando há MP4) e `.srt` revisado. Atualize `NOTAS.md` (`estado: passo-6`).

---

## Passo 6 — QA visual e entrega

1. **Se houve render de vídeo**, gere a folha de contato de QA:
   ```bash
   python3 "$S/qa_quadros.py" "entrega/<slug>.mp4" --plano work/plano.json \
     --saida work/qa --zonas
   ```
   Abra `work/qa/folha-qa.png` e verifique visualmente:
   - zero quadro preto ou travado nas emendas;
   - rosto/olhos/queixo bem enquadrados e livres de legenda;
   - títulos/destaques inteiros dentro das zonas seguras (sem cobrir interface de Reels/Shorts/TikTok).
2. Escreva `entrega/ENTREGA.md` e responda ao criador de forma objetiva com:
   - **Tese do corte** em 1–2 frases + **o que ficou de fora e por quê**;
   - **Duração final** (e loudness, se houver MP4) + caminhos dos arquivos gerados;
   - **Resumo dos destaques/B-roll** planejados;
   - **Lista de escuta** (`work/lista-escuta.md`): destaque só as emendas de risco alto/médio com timecode para conferência rápida de ouvido;
   - **Folha de QA** (`work/qa/folha-qa.png`, se renderizado);
   - **Sugestão de texto/legenda para postar** (curta, fiel aos números ditos, sem clichê nem travessão, seguindo [editorial.md](references/editorial.md#copy-para-postar)).

**Pronto:** `NOTAS.md` marcado como `estado: entregue (aguardando revisão)`.

---

## Revisão

Quando o criador apontar qualquer ajuste ("frase X ficou aberta", "corta mais cedo em 0:34", "tira esse destaque", "troca o gancho"):

1. Registre o comentário literal dele em `NOTAS.md` (`## Revisão (<data>)`), identificando a causa (editorial, borda ou visual).
2. Guarde os arquivos da versão anterior em `work/v<N>/` antes de sobrescrever `entrega/`.
3. Corrija sempre na fonte (`work/plano.json`), re-execute **somente** os passos afetados (Passos 3→6 se mudou trecho; 4→6 se mudou borda; `--so-legenda` se mudou texto) e re-entregue.
4. **Aprendizado contínuo:** se o ajuste revelar uma preferência recorrente do criador (ex.: "nunca começar com cumprimento", "prefiro cortes abaixo de 75 s", "nunca destacar preço"), pergunte em 1 linha: *"Quer que eu salve isso como regra fixa no seu `perfil.md` para os próximos vídeos?"* Se ele confirmar, grave imediatamente em `$SKILL_DIR/perfil.md`.
