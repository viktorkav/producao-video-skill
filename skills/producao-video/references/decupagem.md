# Modo 1 — Decupagem de vídeo longo

Transforma uma gravação bruta (com erros de fala, frases repetidas e pausas mortas) num **esqueleto limpo da timeline**, com bordas medidas na forma de onda e **lista de escuta** das emendas arriscadas.

*(Use `$PY` com o comando Python salvo em `$PERFIL`: `python3`, `py` ou `python`.)*

---

## Passo 1 — Ingestão, backup e transcrição

1. Leia `$PERFIL` e confirme a mídia bruta (somente leitura) e o roteiro opcional na vault (o roteiro guia intenção e grafia; **a gravação determina o que foi falado**).
2. Em projeto aberto do DaVinci Resolve, siga o protocolo de backup em [esquemas-e-scripts.md](esquemas-e-scripts.md#protocolo-davinci-resolve).
3. Extraia áudio 16 kHz mono e gere/importe `kit/transcricao.json` conforme [esquemas-e-scripts.md](esquemas-e-scripts.md#formatos-de-transcrição) (reaproveite transcrição já existente da mesma fonte).

**Pronto:** `kit/transcricao.json` cobre a fala inteira sem buracos nem alucinações óbvias. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-1-passo-2`.

---

## Passo 2 — Detectar retomadas e montar o plano

1. Rode o detector de frases repetidas:
   ```bash
   "$PY" "$S/tentativas.py" kit/transcricao.json --saida work/tentativas.json
   ```
   *(Lembrete: `tentativas.py` detecta repetições de 4+ palavras iguais dentro de 75 s; retomadas parafraseadas ou distantes entram na leitura editorial das fatias.)*
2. Em gravações acima de 15 min, processe a transcrição em fatias de ~5 minutos para manter precisão.
3. Resolva cada grupo de `work/tentativas.json` e monte `work/plano.json` ([schema](esquemas-e-scripts.md#formato-do-planojson)):
   - **Última tentativa completa vence:** escolha uma anterior apenas se a última tiver erro demonstrável (palavra trocada, tropeço audível, frase incompleta).
   - **Preserve sentido exato:** mantenha afirmação/negação, sujeito, números, condições e qualificadores (`"talvez"`, `"nos meus testes"`).
   - **Mantenha bons improvisos e pausas expressivas:** corte preparações (`"tá, vamos lá"`), esperas de prompter, abandonos e duplicatas, conservando o ritmo natural da pessoa.

**Pronto:** todos os grupos de `tentativas.json` resolvidos e `work/plano.json` cobre o vídeo em ordem sem retomada duplicada. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-1-passo-3`.

---

## Passo 3 — Portão de bordas pela forma de onda

Ajuste as bordas sobre o áudio real usando os parâmetros do perfil do criador:

```bash
"$PY" "$S/bordas.py" work/plano.json --midia "<fonte>" --perfil "$PERFIL" --corrigir \
  --saida work/bordas.json --lista work/lista-escuta.md
```

- O limite `deslocamento_max_s` de `$PERFIL` (padrão `0.18 s`) corrige sílabas cortadas sem esticar o corte a ponto de engolir a palavra vizinha.
- **Código de saída `1` com item `ALTO` (fala colada sem silêncio no limite) é esperado:** siga em frente sem rodar em loop; esse item vai para o topo de `work/lista-escuta.md` para conferência de ouvido. Bordas estendidas `>= 0.08 s` entram como `MEDIO`.

**Pronto:** `work/bordas.json` conferido e `work/lista-escuta.md` gerada com os timecodes da timeline. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-1-passo-4`.

---

## Passo 4 — Exportar timeline e/ou prévia + conferir sobras

Conforme `$PERFIL`:
- **Timeline editável (`.fcpxml` para DaVinci Resolve / Final Cut; `.edl` para Premiere / referência):**
  ```bash
  "$PY" "$S/exportar_edl.py" work/plano.json --midia "<fonte>" --saida entrega
  ```
- **Prévia MP4 + `.srt` (quando configurado ou pedido):**
  ```bash
  "$PY" "$S/montar.py" work/plano.json --midia "<fonte>" \
    --transcricao kit/transcricao.json --saida entrega --formato 16x9
  ```
- **Checagem anti-sobra:** rode `tentativas.py` sobre `entrega/legenda.srt` (se gerada) ou releia a concatenação de `fala` em `work/plano.json` para confirmar que zero frase repetida sobrou.

**Pronto:** arquivos de entrega gerados e checagem anti-sobra limpa. Grave na 1ª linha de `NOTAS.md`: `proximo: modo-1-passo-5`.

---

## Passo 5 — Entregar para escuta

Grave `entrega/ENTREGA.md` e entregue no chat:
- duração bruta → duração decupada e caminhos dos arquivos;
- improvisos preservados e dúvidas que pedem decisão do criador;
- **`work/lista-escuta.md`** destacando só os itens `ALTO` e `MEDIO` com timecode.

**Pronto:** entrega enviada e 1ª linha de `NOTAS.md` marcada como `proximo: concluido (modo-1)`.
