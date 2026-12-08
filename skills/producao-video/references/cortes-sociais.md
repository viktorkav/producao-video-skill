# Modo 4 — Cortes sociais / resumos (Reels, Shorts, TikTok e X)

Transforma um vídeo longo (ou trecho sem música) num corte resumido **autônomo, fechado e curto**, combatendo os 3 erros clássicos: corte longo perdido, frases abertas sem conclusão e destaques em detalhes irrelevantes.

*(Use `$PY` com o comando Python salvo em `$PERFIL`: `python3`, `py` ou `python`.)*

---

## Passo 1 — Ingestão e transcrição por palavra

1. Leia `$PERFIL` e confirme o arquivo de origem (somente leitura) + eventual foco pedido.
2. Extraia áudio 16 kHz mono e gere/importe `kit/transcricao.json` ([formatos e comandos](esquemas-e-scripts.md#formatos-de-transcrição)).
3. Limpe alucinações óbvias de silêncio, música ou vinheta.

**Pronto:** `kit/transcricao.json` cobre toda a fala útil com tempos por palavra. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-4-passo-2`.

---

## Passo 2 — Mapa de blocos e eixo único (por partes)

Para vídeos acima de 5 minutos, divida a transcrição em fatias de 3–5 minutos antes de escolher qualquer corte:

1. Monte `work/mapa-blocos.md` classificando cada bloco temático:

| Bloco | Intervalo | Papel | Assunto em 1 linha | Fecha sozinho? |
|---|---|---|---|---|
| B01 | 00:00–00:45 | `PROIBIDO` | Abertura + vinheta | não |
| B02 | 00:45–03:20 | `NÚCLEO` | Explica problema X e testa solução Y | sim |
| B03 | 03:20–04:30 | `PROIBIDO` | Patrocínio / cupom / CTA | não |
| B04 | 04:30–07:00 | `SECUNDÁRIO` | Detalhe lateral fora da tese | não |
| B05 | 07:00–09:30 | `NÚCLEO` | Resultado final e lição prática | sim |

2. **Regra do Eixo Único:** cada corte carrega **UMA** pergunta/tese e **UMA** conclusão. Um vídeo de 25 min com 4 temas rende 4 cortes separados, em vez de 1 resumo perdido tentando citar tudo.
3. Proponha **2 a 3 ângulos fechados** (tese em 1 frase, gancho dos 3 primeiros segundos, duração estimada dentro do alvo de `$PERFIL` e blocos usados), marcando o melhor como `(Recomendado)`.
4. Em vídeo > 5 min sem tema fechado no pedido, apresente as opções numeradas e aguarde a escolha antes do Passo 3. *(Vídeo ≤ 5 min ou tema já definido segue direto.)*

**Pronto:** 1 única tese fechada escolhida, blocos `PROIBIDO` isolados e duração-alvo definida. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-4-passo-3`.

---

## Passo 3 — Roteiro do corte e Portão Editorial (5 travas)

1. Selecione de `3` a `8` trechos contínuos formando um arco completo (poucos saltos, sem picotar em frases de 2 s):
   - `GANCHO` (2–5 s): abre tensão/curiosidade real, entrando direto no assunto.
   - `CONTEXTO` (0–2 trechos): o mínimo para quem caiu no feed entender sem ver o vídeo longo.
   - `PROVA` / `DESENVOLVIMENTO` (1–4 trechos): o coração do argumento.
   - `CONCLUSÃO` (5–15 s): fechamento real — resultado, veredito ou lição.
2. Grave `work/plano.json` (com `destaques` dentro do teto de `$PERFIL` e `correcoes` de grafia) e gere `work/roteiro-corte.txt` (fala corrida concatenada com `[CORTE]` entre trechos).
3. Preencha `work/portao-editorial.md` validando **as 5 travas com evidência literal**:
   - **Trava 1 — Zero frase aberta:** leia a última frase de cada trecho + a emenda com o próximo. Reprova se terminar em conector pendente (`"porque"`, `"mas"`, `"então"`, `"aí"`, `"só que"`) ou abrir lista sem entregar o resto. *Correção:* estenda até o ponto final natural ou remova a frase inteira.
   - **Trava 2 — Zero referente órfão:** todo `"isso"`, `"ele"`, `"aquela ferramenta"` precisa de referente explícito dentro do próprio corte.
   - **Trava 3 — Hierarquia de importância:** remova qualquer trecho lateral cuja retirada não derruba a tese. Nos **destaques visuais / B-roll**, respeite o orçamento de `$PERFIL` (padrão `2–4`), liberado apenas para número-chave, prova visual, contraste ou conclusão.
   - **Trava 4 — Fidelidade de sentido:** preserve afirmações, negações, números, condições e qualificadores (`"talvez"`, `"no meu caso"`).
   - **Trava 5 — Orçamento de tempo e exclusões:** soma dentro da faixa de `$PERFIL` e zero item `PROIBIDO`.
4. **Aprovação de texto (`aprovar_texto_antes: sim` em `$PERFIL`):** mostre `work/roteiro-corte.txt`, duração estimada, tabela de destaques e o que ficou de fora. Espere o "ok" antes do Passo 4.

**Pronto:** todas as 5 travas aprovadas, texto corrido validado pelo criador (quando configurado) e `work/plano.json` salvo. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-4-passo-4`.

---

## Passo 4 — Bordas pela forma de onda

```bash
"$PY" "$S/bordas.py" work/plano.json --midia "<fonte>" --perfil "$PERFIL" --corrigir \
  --saida work/bordas.json --lista work/lista-escuta.md
```

- **Código de saída `1` com item `ALTO` (fala colada sem silêncio no limite) é esperado:** siga sem rodar em loop e destaque esse item na `lista-escuta.md`.
- Se alguma borda foi estendida (`MEDIO`) ou ficou `ALTO`, confirme na transcrição que nenhuma palavra da frase vizinha vazou e revalide a Trava 1 antes de montar.

**Pronto:** `work/bordas.json` conferido, Trava 1 mantida após os ajustes e `work/lista-escuta.md` gerada. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-4-passo-5`.

---

## Passo 5 — Montagem, legenda e/ou timeline editável

- **MP4 + `.srt` inteligente:**
  ```bash
  "$PY" "$S/montar.py" work/plano.json --midia "<fonte>" \
    --transcricao kit/transcricao.json --saida entrega \
    --formato "<16x9|9x16-crop|9x16-enquadrado>" --lufs -14
  ```
  Releia `entrega/legenda.srt` inteiro contra a fala; corrija nomes/termos em `correcoes` do `plano.json` e rode `montar.py --so-legenda`.
- **Timeline editável (quando configurada em `$PERFIL`):**
  ```bash
  "$PY" "$S/exportar_edl.py" work/plano.json --midia "<fonte>" --saida entrega
  ```
- **Visual customizado:** para cartelas, manchetes ou capa, siga o Design System da vault apontado em `$PERFIL`.

**Pronto:** artefatos configurados gerados, loudness em `-14 ± 0,5 LUFS` (quando há MP4) e `legenda.srt` revisada. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-4-passo-6`.

---

## Passo 6 — QA visual, copy e entrega

1. Com MP4 gerado, rode o QA visual com zonas seguras:
   ```bash
   "$PY" "$S/qa_quadros.py" "entrega/<slug>.mp4" --plano work/plano.json \
     --saida work/qa --zonas
   ```
   Abra `work/qa/folha-qa.png` e confira: zero quadro preto, rosto/queixo livres de legenda e textos dentro da zona segura de Reels/Shorts/TikTok.
2. Escreva `entrega/ENTREGA.md` e entregue no chat:
   - tese em 1–2 frases + o que ficou de fora e por quê;
   - duração final, loudness medido e caminhos dos arquivos;
   - destaques planejados + **`work/lista-escuta.md`** (itens `ALTO`/`MEDIO` com TC) + `folha-qa.png`;
   - **copy curta para postar:** 1ª linha gancho direto (≤ 80 chars), 1–2 frases com fatos/números ditos na fala, sem clichê nem travessão artificial, `3–5` hashtags do nicho.

**Pronto:** entrega enviada com QA limpo e 1ª linha de `NOTAS.md` marcada como `proximo: concluido (modo-4)`.
