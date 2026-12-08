# Modo 4 — Cortes sociais / resumos (Reels, Shorts, TikTok e X)

Transforma um vídeo longo (ou trecho sem música) num corte resumido **autônomo, fechado e curto**, eliminando os 3 erros mais comuns de modelos intermediários: **corte longo perdido (2:40+)**, **frases abertas sem conclusão** e **destaques em coisas pouco importantes**.

---

## Passo 1 — Ingestão e transcrição por palavra

1. Leia `$SKILL_DIR/perfil.md` e confirme a fonte (somente leitura) + eventual foco desejado.
2. Extraia áudio 16 kHz mono e gere/importe `kit/transcricao.json` com tempo por palavra (formatos aceitos em [esquemas-e-scripts.md](esquemas-e-scripts.md#formatos-de-transcrição)).
3. Limpe alucinações óbvias de silêncio, música ou vinheta.

---

## Passo 2 — Mapa de blocos e eixo único (por partes!)

**Nunca** tente resumir um vídeo grande (> 5 min) de uma vez sobre a transcrição bruta.

1. Leia a transcrição em fatias de 3–5 minutos e monte `work/mapa-blocos.md`:

| Bloco | Intervalo | Papel | Assunto em 1 linha | Fecha sozinho? |
|---|---|---|---|---|
| B01 | 00:00–00:45 | `PROIBIDO` | Abertura + vinheta | não |
| B02 | 00:45–03:20 | `NÚCLEO` | Explica problema X e testa solução Y | sim |
| B03 | 03:20–04:30 | `PROIBIDO` | Patrocínio / cupom / CTA | não |
| B04 | 04:30–07:00 | `SECUNDÁRIO` | Detalhe lateral fora da tese | não |
| B05 | 07:00–09:30 | `NÚCLEO` | Resultado final e lição prática | sim |

2. **Regra do Eixo Único:** um corte de `60–120 s` carrega **UMA** pergunta/tese e **UMA** conclusão. Um vídeo de 25 min com 4 assuntos rende **4 cortes diferentes**, nunca 1 resumo perdido tentando citar tudo.
3. Proponha **2 a 3 ângulos fechados** (tese em 1 frase + gancho dos 3 primeiros segundos + duração estimada + blocos usados), marcando o melhor como `(Recomendado)`.
4. **Parada curta (se o vídeo > 5 min e o usuário não fechou o tema no pedido):** mostre as opções numeradas e espere ele escolher qual ângulo quer (vídeo curto ≤ 5 min ou tema já definido segue direto).

---

## Passo 3 — Roteiro do corte e Portão Editorial (5 travas)

1. Escolha `3` a `8` trechos contínuos formando um arco completo (poucos saltos — evite 25 picotes de 2 s!):
   - `GANCHO` (2–5 s): frase forte que abre curiosidade/tensão real (nunca "fala galera", "então...", "como eu disse antes").
   - `CONTEXTO` (0–2 trechos): o mínimo para quem não viu o vídeo longo entender.
   - `PROVA` / `DESENVOLVIMENTO` (1–4 trechos): o coração do argumento.
   - `CONCLUSÃO` (5–15 s): fechamento real — resultado, veredito ou lição.
2. Grave `work/plano.json` (incluindo `destaques` dentro do orçamento do `perfil.md` e `correcoes` de grafia) e gere `work/roteiro-corte.txt` (a fala corrida exata com `[CORTE]` entre trechos).
3. Preencha `work/portao-editorial.md` verificando **todas as 5 travas com evidência literal**:
   - **Trava 1 — Zero frase aberta:** leia a última frase de cada trecho + a emenda com o próximo. Reprova se terminar em conector pendente (`"porque"`, `"mas"`, `"então"`, `"aí"`, `"só que"`) ou abrir lista (`"tem dois motivos"`) sem entregar o resto. *Correção:* estenda até o ponto final natural ou corte a frase inteira.
   - **Trava 2 — Zero referente órfão:** nenhum `"isso"`, `"ele"`, `"aquela ferramenta"` sem contexto dentro do próprio corte.
   - **Trava 3 — Hierarquia de importância:** *"Se eu tirar isso, a tese desaba?"* Se não desaba, corta. Nos **destaques visuais / B-roll**, respeite o teto do `perfil.md` (padrão `2–4`), liberado **só** para número-chave, prova visual, contraste ou conclusão — nunca adjetivo comum ou detalhe lateral.
   - **Trava 4 — Fidelidade de sentido:** preservar negações, números, condições e qualificadores (`"talvez"`, `"no meu caso"`).
   - **Trava 5 — Orçamento de tempo e exclusões:** soma dentro da faixa do `perfil.md` e zero vazamento de itens `PROIBIDO`.
4. **Aprovação de texto (quando `aprovar_texto_antes: sim`):** mostre `work/roteiro-corte.txt`, duração estimada, tabela de destaques e o que ficou de fora. Espere o "ok" antes do Passo 4.

---

## Passo 4 — Bordas pela forma de onda

```bash
python3 "$S/bordas.py" work/plano.json --midia "<fonte>" --corrigir \
  --saida work/bordas.json --lista work/lista-escuta.md
```

Rode de novo sem `--corrigir` para confirmar `reprovadas_alto_risco: 0` (ou emendas sem silêncio no topo de `lista-escuta.md`).

---

## Passo 5 — Montagem, legenda e/ou timeline editável

- **MP4 + `.srt` inteligente:**
  ```bash
  python3 "$S/montar.py" work/plano.json --midia "<fonte>" \
    --transcricao kit/transcricao.json --saida entrega \
    --formato "<16x9|9x16-crop|9x16-enquadrado>" --lufs -14
  ```
  Releia `entrega/legenda.srt` inteiro contra a fala; corrija nomes/termos em `correcoes` do `plano.json` e rode `montar.py --so-legenda`.
- **Timeline editável (se configurado no `perfil.md`):**
  ```bash
  python3 "$S/exportar_edl.py" work/plano.json --midia "<fonte>" --saida entrega
  ```
- **Visual customizado:** se o criador quiser cartelas/manchetes/capa no vertical, leia sempre o **Design System da vault dele** (nunca imponha um visual fixo).

---

## Passo 6 — QA visual, copy e entrega

1. Se houve MP4, gere a folha de contato com zonas seguras:
   ```bash
   python3 "$S/qa_quadros.py" "entrega/<slug>.mp4" --plano work/plano.json \
     --saida work/qa --zonas
   ```
   Abra `work/qa/folha-qa.png` e confira: zero quadro preto, rosto/queixo livres de legenda, textos dentro da zona segura de Reels/Shorts/TikTok.
2. Entregue `entrega/ENTREGA.md` e resumo no chat com:
   - tese em 1–2 frases + o que ficou de fora e por quê;
   - duração final, loudness (`-14 ± 0,5 LUFS`) e caminhos dos arquivos;
   - destaques planejados + **`work/lista-escuta.md`** (só riscos alto/médio com TC) + `folha-qa.png`;
   - **copy curta para postar:** 1ª linha gancho direto (≤ 80 chars), 1–2 frases com fatos/números reais ditos, sem clichê de IA nem travessão artificial, `3–5` hashtags do nicho.
