# Modo 2 — Animar vídeo longo (neutro em identidade visual)

Produz animações e composições visuais (Remotion ou motor escolhido no `perfil.md`) seguindo **estritamente o Design System da vault do criador**, evitando os erros clássicos de produção: animar em cima de tempos errados, criar 15 peças sem validar o estilo, repetir o mesmo layout ou quebrar o ritmo da edição.

---

## Regra de neutralidade visual (obrigatória)

- **Leia o Design System da vault do criador** (caminho salvo em `perfil.md`) antes de desenhar ou codar qualquer peça.
- Use **apenas** as cores, fontes, raios, espaçamentos, ícones e tom visual definidos lá (ou confirmados por ele).
- Nunca aplique um visual padrão genérico ou de terceiros se o criador tem Design System próprio. Se faltar algum token (ex.: cor de destaque ou fundo de overlay), pergunte em 1 linha antes de inventar.

---

## Passo 1 — Medir a montagem viva primeiro

Nunca anime em cima de tempos chutados do roteiro quando já existe montagem decupada.

1. Leia a timeline decupada atual (`work/plano.json`, `entrega/legenda.srt`, FCPXML ou transcrição da montagem já ajustada pelo criador) e salve as falas sincronizadas na timeline em `work/falas-montagem.json`.
   - Se o vídeo ainda não foi gravado/montado, trabalhe com tempos provisórios marcados como `PROVISÓRIO` e reprojete tudo antes dos renders finais.
2. Monte `work/mapa-cenas.md` e `work/cenas.json` listando cada peça visual planejada:
   - `id`, `tipo` (`tela-cheia` ou `overlay`), `layout` (nome da silhueta visual: ex. `comparacao`, `linha-do-tempo`, `grafico`, `interface`, `texto-destaque`, `lista`), `inicio`, `fim`, `fala_ancora` (trecho literal da fala que dispara a entrada) e `o_que_prova` (o que aquela cena ajuda o espectador a entender — nunca "só enfeite").

---

## Passo 2 — Validar ritmo e cobertura (antes de codar!)

Rode o validador determinístico de ritmo em `work/cenas.json`:

```bash
python3 "$S/checar_cobertura.py" work/cenas.json --duracao <duracao_video_s> \
  --saida work/cobertura.json
```

O script barra automaticamente as maiores tretas de ritmo na edição:
- **1ª tela cheia cedo demais:** o rosto do apresentador precisa abrir o vídeo por pelo menos `2,0 s` antes da primeira tela cheia.
- **Vão curto de rosto ("piscada"):** entre duas telas cheias, ou elas emendam coladas (`vão <= 0,25 s`), ou deixam pelo menos `5,0 s` de rosto respirando (overlays não interrompem o rosto). Vão de `0,3 s` a `4,9 s` dá sensação de corte apressado.
- **Sobreposição e fora de ordem:** duas telas cheias disputando o mesmo intervalo.
- **Monotonia visual:** duas cenas vizinhas com o mesmo `layout` / silhueta.
- **Cobertura em bloco proibido:** cena caindo em cima de patrocínio, CTA ou encerramento declarado em `blocos_proibidos`.

Corrija `work/cenas.json` até `checar_cobertura.py` sair limpo (ou registre exceção intencional do criador).

**Pronto:** mapa de cenas aprovado no ritmo, sem vãos curtos nem conflito de layout.

---

## Passo 3 — Levantar o material real antes de codar

Antes de começar a desenhar telas falsas ou dados inventados:
1. Liste todos os prints, capturas de tela, logos oficiais, gráficos de dados ou vídeos de apoio reais que as cenas precisam.
2. Confira o que o criador já tem na pasta do projeto ou na vault (para não baixar nem recriar o que já existe).
3. Salve cada arquivo real na pasta `public/<slug>/` do projeto de animação e registre a origem em `work/PROCEDENCIA.md` (de onde veio cada imagem, captura ou número). Se faltar algo que depende de login/app do criador, liste como pendência clara antes de começar.

**Pronto:** todo dado, print e asset real localizado ou listado como pendência.

---

## Passo 4 — Peça piloto (aprovar 1 antes de fazer todas!)

**Nunca** produza o lote inteiro de animações de uma vez — se o criador não gostar do tamanho da fonte, da velocidade ou do contraste, você desperdiça 10× mais tempo e cota.

1. Escolha **1 cena central** (o mecanismo principal ou a cena mais representativa do vídeo) para ser o **piloto**.
2. Construa o piloto importando os tokens do **Design System da vault do criador**.
3. Renderize uma prévia rápida com a voz real daquele trecho + gere quadros estáticos de início, meio e fim com `qa_quadros.py`.
4. **Conferência antes de mostrar ao criador:**
   - textos legíveis no celular (sem fonte microscópica);
   - nada encostando ou cortado nas bordas;
   - em **overlays**: fundo 100% transparente (canal alfa real) e posicionamento fora do rosto/olhos do apresentador;
   - sincronia real entre a entrada dos elementos e o momento em que a palavra correspondente é dita.
5. **Mostre o piloto ao criador** (se `aprovar_piloto: sim` no `perfil.md`) e feche o contrato curto de ajustes antes de partir para as demais cenas.

**Pronto:** piloto aprovado pelo criador, servindo de referência direta para o restante do lote.

---

## Passo 5 — Produzir o lote por partes + QA + Manifesto

1. **Produza em grupos pequenos** (3 a 5 cenas por vez), mantendo variedade de `layout` e reutilizando os componentes base criados no piloto (para manter consistência e economizar tokens).
2. **Renderize com canal alfa quando for overlay:**
   - `tela-cheia`: MP4 H.264 (ou ProRes 422) na mesma taxa de quadros (`fps`) e resolução da timeline do vídeo longo.
   - `overlay`: **ProRes 4444 (`.mov`, `yuva444p10le`)** ou **WebM VP9 com alfa** — nunca MP4 H.264 sem transparência, senão tapa o apresentador!
3. **Rode QA em cada peça exportada:**
   ```bash
   python3 "$S/qa_quadros.py" "<arquivo_render>" --saida "work/qa/<id>" --exigir-alfa   # --exigir-alfa só para overlays!
   ```
   Abra `folha-qa.png` para conferir enquadramento, bordas, transparência e zero quadro preto.
4. Gere `entrega/manifesto-apoios.json` (schema em [esquemas-e-scripts.md](esquemas-e-scripts.md#formato-do-manifesto-apoiosjson)) listando cada peça pronta com `id`, `arquivo`, `tipo`, `inicio`, `fim` e `fala_ancora` — é esse arquivo que o **Modo 3 (B-roll e Timeline)** lê para encaixar tudo no quadro certo.

**Pronto:** todas as peças renderizadas, conferidas no QA e registradas em `entrega/manifesto-apoios.json`.
