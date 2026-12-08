# Método editorial (desenhado para acertar em modelo intermediário)

O principal motivo de um resumo automático sair **perdido, longo demais, com frases abertas e destacando o que não importa** não é falta de "inteligência" do modelo — é tentar fazer 3 decisões diferentes de uma vez sobre uma transcrição gigante.

Siga esta separação estrita.

---

## Mapa de blocos (por partes)

Quando o vídeo de entrada tiver mais de ~5 minutos, **nunca** selecione trechos direto do texto bruto.

1. Leia a transcrição em fatias de 3–5 minutos (se for muito longa) e monte `work/mapa-blocos.md`:

| Bloco | Intervalo | Papel | Resumo em 1 linha | Fecha sozinho? |
|---|---|---|---|---|
| B01 | 00:00–00:48 | PROIBIDO | Abertura + vinheta + recado | não |
| B02 | 00:48–03:15 | NÚCLEO | Explica o problema X e testa a solução Y | sim |
| B03 | 03:15–04:30 | PROIBIDO | Publi / cupom / CTA de inscrição | não |
| B04 | 04:30–07:10 | SECUNDÁRIO | Curiosidade paralela sobre detalhe Z | não |
| B05 | 07:10–09:40 | NÚCLEO | Mostra o resultado final e a lição prática | sim |

2. **Regra do Eixo Único:** um bom corte social de 60–120 s carrega **UMA** pergunta/tese e **UMA** resposta/conclusão.
   - Se um vídeo de 25 minutos tem 4 assuntos grandes, isso são **4 cortes possíveis**, nunca 1 resumo de 2:41 tentando citar os 4 pela metade.
3. Monte **2 a 3 propostas de ângulo** a partir dos blocos `NÚCLEO`:
   - **Tese (1 frase):** o que quem assistir vai aprender ou concluir no final.
   - **Gancho (0–3 s):** a frase literal mais forte (sem "fala galera", sem "no vídeo de hoje").
   - **Blocos usados:** ex. `B02 + B05` (deixando `B04` explicitamente de fora).
   - **Duração estimada:** dentro da faixa do `perfil.md`.

---

## Seleção de trechos: anatomia do arco fechado

Cada trecho em `work/plano.json` recebe uma `funcao` obrigatória:

1. **`GANCHO` (1 trecho, 2–5 s):** uma frase completa (ou pergunta fechada) que entrega tensão, promessa concreta, resultado surpreendente ou conflito. Nunca comece com cumprimento, "então...", "aí...", "como eu disse antes".
2. **`CONTEXTO` (0–2 trechos):** só o mínimo para alguém que **não viu o vídeo longo** entender de que ferramenta/assunto/situação estamos falando.
3. **`PROVA` / `DESENVOLVIMENTO` (1–4 trechos):** a explicação central, demonstração, número ou virada que sustenta o gancho. Cortar desvios, exemplos redundantes e hesitações longas.
4. **`CONCLUSÃO` (1 trecho, 5–15 s):** fechamento real! Um veredito, resultado medido, lição prática ou provocação fechada. **Proibido terminar no meio de uma explicação ou com frase de transição para outro bloco do vídeo longo.**

**Regra dos poucos saltos:** prefira `3` a `8` trechos contínuos e bem fechados em vez de `25` picotes de 2 segundos. Picote demais destrói o raciocínio e multiplica risco de frase aberta.

---

## Portão Editorial (5 travas)

Antes de passar para `bordas.py` ou qualquer render, gere `work/roteiro-corte.txt` (a fala corrida concatenada com `[CORTE]` entre trechos) e preencha `work/portao-editorial.md` verificando **cada trava com evidência literal**:

### Trava 1 — Zero frase aberta (o erro nº 1!)
- Leia a **última frase de cada trecho** isoladamente e depois lendo direto para o trecho seguinte.
- **Reprova se:**
  - um trecho termina com vírgula implícita ou conector pendente (`"porque..."`, `"mas..."`, `"então..."`, `"aí..."`, `"e aí..."`, `"só que..."`, `"por exemplo..."`);
  - o apresentador abre um raciocínio (`"tem dois motivos"`, `"o primeiro ponto é"`) e o corte não entrega o resto;
  - o trecho seguinte muda de assunto sem o anterior ter fechado sujeito + verbo + conclusão.
- **Como corrigir:** estenda o trecho até o ponto final natural da ideia **ou** corte a abertura daquela frase inteira (nunca deixe metade).

### Trava 2 — Zero referente órfão
- Procure palavras que dependem do que foi cortado: `"isso"`, `"aquilo"`, `"ele"`, `"essa ferramenta"`, `"como eu mostrei antes"`, `"o segundo caso"`.
- Se o espectador que caiu de paraquedas no feed não sabe o que é `"isso"`, ou inclua a frase curta que nomeia o referente, ou troque o ponto de entrada.

### Trava 3 — Hierarquia de importância (o erro nº 2!)
- Pergunte para cada trecho e para cada destaque: *"Se eu tirar isso, a tese central desaba?"*
  - Se não desaba e só ocupa tempo → **corta**.
- **Regra para destaques visuais / B-roll / texto na tela:**
  - Máximo definido no `perfil.md` (padrão: `2` a `4` no corte inteiro).
  - **Pode destacar:** número/métrica decisiva, nome da ferramenta/conceito central, contraste antes/depois, frase-veredito da conclusão.
  - **Proibido destacar:** adjetivo genérico (`"muito bom"`, `"incrível"`), conector, detalhe técnico secundário que não muda a conclusão, ou texto repetindo o que a imagem já mostra claramente.

### Trava 4 — Fidelidade de sentido
- Nunca cole o começo de uma frase com o final de outra se isso transformar opinião em fato, apagar uma negação (`"não"`), remover uma condição (`"só funciona se..."`) ou sumir com um qualificador (`"nos meus testes"`, `"talvez"`).

### Trava 5 — Orçamento de tempo e exclusões
- Duração total somada dentro da faixa do `perfil.md` (ex.: `60–90 s`, teto duro `105 s`). Se passou do teto, **não acelere nem corte metade das frases**: remova um sub-bloco inteiro menos essencial.
- Zero vazamento de itens `PROIBIDO` do `perfil.md` (patrocínio, cupom, QR, CTA de canal, vinheta).

---

## Copy para postar

Ao entregar o corte, inclua em `entrega/ENTREGA.md` uma sugestão enxuta de legenda para postar:
- **1ª linha:** gancho curto e direto (até ~80 caracteres), fiel à tese do corte.
- **Corpo:** 1–2 frases curtas com fatos ou números reais ditos na fala (sem exagerar promessa).
- **Chamada final (opcional, conforme `perfil.md`):** convite natural ao vídeo completo.
- **Estilo:** linguagem natural em PT-BR, sem travessão artificial, sem clichê de IA ("no mundo acelerado de hoje", "descubra o segredo"), `3` a `5` hashtags específicas do nicho (se usar).
