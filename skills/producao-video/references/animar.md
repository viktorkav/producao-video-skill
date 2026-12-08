# Modo 2 — Animar vídeo longo (neutro em identidade visual)

Produz animações e gráficos (Remotion ou motor definido em `$PERFIL`) seguindo **estritamente o Design System da vault do criador**, com piloto validado antes do lote, ritmo checado por script e `manifesto-apoios.json` pronto para o Modo 3.

*(Use `$PY` com o comando Python salvo em `$PERFIL`: `python3`, `py` ou `python`.)*

---

## Identidade visual (regra obrigatória)

1. Leia o Design System apontado em `$PERFIL`.
2. Se ainda estiver como `"não configurado"`, peça o caminho da vault/Design System (ou feche com ele 3 escolhas rápidas: cor de fundo, cor de destaque e fonte) antes de desenhar a primeira peça.
3. Mapeie os tokens reais do criador num arquivo único (ex.: `src/tokens.ts` no Remotion) importado por todas as cenas — mantenha a identidade visual 100% fiel ao material dele.

---

## Passo 1 — Medir a montagem viva e mapear cenas

1. Anime sempre sobre a **montagem já medida**: leia a timeline atual (`work/plano.json`, `.fcpxml` + `kit/transcricao.json`, ou `.srt` exportado do editor). *(Se o vídeo ainda não foi gravado, marque os tempos como `PROVISÓRIO` e reprojete tudo pelo Modo 3 antes dos renders finais.)*
2. Crie `work/mapa-cenas.md` e `work/cenas.json` ([schema](esquemas-e-scripts.md#formato-do-cenasjson-e-manifesto-apoiosjson)) com `id`, `tipo` (`tela-cheia` ou `overlay`), `layout`, `inicio`, `fim`, `duracao`, `fala_ancora` (frase literal que dispara a cena) e `o_que_prova`.

**Pronto:** `work/cenas.json` preenchido com falas literais da montagem medida. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-2-passo-2`.

---

## Passo 2 — Validar ritmo e cobertura

Rode o validador com os parâmetros do perfil do criador (padrões em [esquemas-e-scripts.md](esquemas-e-scripts.md#padrões-de-ritmo-e-cobertura)):

```bash
"$PY" "$S/checar_cobertura.py" work/cenas.json --duracao <duracao_video_s> \
  --perfil "$PERFIL" --saida work/cobertura.json
```

Resolva todos os erros (`primeira_cheia_cedo`, `vao_curto_rosto`, `sobreposicao`, `bloco_proibido`) e revise avisos de `layout_repetido` ou meta de cobertura antes de começar a codar.

**Pronto:** `checar_cobertura.py` aprovado (`aprovado: true`) ou exceção registrada com motivo do criador. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-2-passo-3`.

---

## Passo 3 — Levantar material real com procedência

1. Liste os prints, capturas de tela, logos oficiais, dados ou vídeos reais necessários para as cenas.
2. Reaproveite o que já existe na pasta do projeto ou na vault; salve o restante em `public/<slug>/` e registre a origem de cada item em `work/PROCEDENCIA.md`.
3. Itens que exigem login ou gravação manual do criador viram pendência explícita antes de iniciar a construção.

**Pronto:** todo asset real disponível em `public/<slug>/` com procedência registrada (ou pendência clara listada). Grave na 1ª linha de `NOTAS.md`: `proximo: modo-2-passo-4`.

---

## Passo 4 — Preparar projeto e validar 1 peça piloto

Construa e aprove **1 única cena representativa** (o piloto) antes de produzir o restante do vídeo.

### Setup e comandos concretos de Remotion

- **Se ainda não existe projeto Remotion:** crie com `npx create-video@latest <pasta_remotion> --blank` (ou template mínimo TypeScript) e salve o caminho em `$PERFIL`.
- **Tokens do criador:** centralize cores, tipografia e espaçamentos do Design System dele em `src/tokens.ts`.
- **Stills rápidos de conferência (barato e instantâneo):**
  ```bash
  npx remotion still src/index.ts <CompId> work/qa/piloto-inicio.png --frame=15
  npx remotion still src/index.ts <CompId> work/qa/piloto-meio.png --frame=<meio>
  npx remotion still src/index.ts <CompId> work/qa/piloto-fim.png --frame=<fim>
  ```
- **Prévia rápida com a voz do trecho (para o criador aprovar ritmo e leitura):**
  ```bash
  npx remotion render src/index.ts <CompId> work/piloto-previa.mp4 \
    --codec=h264 --scale=0.5 --crf=26
  ```
- **Conferência antes de mostrar:** texto legível em tela pequena, nada cortado nas bordas, sincronia entre animação e fala, e em overlays: fundo transparente fora do rosto/olhos.
- **Mostre o piloto ao criador** (quando `aprovar_piloto: sim` em `$PERFIL`) e feche os ajustes antes do lote.

**Pronto:** piloto aprovado pelo criador e tokens/componentes base estabilizados. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-2-passo-5`.

---

## Passo 5 — Produzir o lote por partes, renderizar e gerar manifesto

1. Construa o restante em **lotes curtos de 3 a 5 cenas**, reaproveitando os componentes do piloto e alternando layouts.
2. **Comandos de render final (mesmo `fps` e resolução da timeline do vídeo longo):**
   - **Tela cheia (`tela-cheia`):**
     ```bash
     npx remotion render src/index.ts <CompId> entrega/renders/<id>.mp4 \
       --codec=h264 --crf=18 --color-space=bt709
     ```
   - **Overlay com transparência real (`overlay`) — escolha um dos dois:**
     ```bash
     # Opção A (recomendada para DaVinci Resolve / Final Cut / Premiere — ProRes 4444 com alfa):
     npx remotion render src/index.ts <CompId> entrega/renders/<id>.mov \
       --codec=prores --prores-profile=4444 --pixel-format=yuva444p10le --image-format=png

     # Opção B (arquivo mais leve — WebM VP9 com canal alfa):
     npx remotion render src/index.ts <CompId> entrega/renders/<id>.webm \
       --codec=vp9 --pixel-format=yuva420p --image-format=png
     ```
3. **QA obrigatório por peça:**
   ```bash
   "$PY" "$S/qa_quadros.py" "entrega/renders/<id>.mp4" --saida "work/qa/<id>"
   # Para overlays, exija transparência real medida nos pixels:
   "$PY" "$S/qa_quadros.py" "entrega/renders/<id>.mov" --saida "work/qa/<id>" --exigir-alfa
   ```
   Abra `folha-qa.png` e confirme legibilidade, enquadramento e zero quadro preto.
4. Grave `entrega/manifesto-apoios.json` com `id`, `tipo`, `layout`, `duracao`, `fala_ancora` e o caminho real de cada `arquivo`.

**Pronto:** todas as cenas renderizadas, aprovadas no `qa_quadros.py` (com `--exigir-alfa` em todo overlay) e registradas em `entrega/manifesto-apoios.json`. Grave na 1ª linha de `NOTAS.md`: `proximo: concluido (modo-2)`.
