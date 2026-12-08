# Modo 1 — Decupagem de vídeo longo

Transforma uma gravação bruta (com erros de fala, repetições, pausas de prompter e silêncios mortos) num **esqueleto limpo e natural da timeline**, com bordas conferidas na forma de onda e **lista de escuta** das emendas arriscadas.

---

## Passo 1 — Ingestão, backup e transcrição

1. Leia `$SKILL_DIR/perfil.md` e confirme o arquivo de gravação (e o roteiro na vault, se existir — o roteiro orienta a intenção e a grafia, mas **a gravação determina o que foi realmente dito**).
2. **Guarda de segurança:** arquivo original é somente leitura. Se for mexer em um projeto existente do DaVinci Resolve, siga o protocolo de checkpoint em [esquemas-e-scripts.md](esquemas-e-scripts.md#protocolo-davinci-resolve).
3. Extraia o áudio 16 kHz mono e gere/importe a transcrição **por palavra** em `kit/transcricao.json` (se já existir transcrição da mesma fonte, reaproveite):
   ```bash
   ffmpeg -hide_banner -y -i "<fonte>" -map 0:a:0 -ac 1 -ar 16000 kit/audio16k.wav
   ```

**Pronto:** `kit/transcricao.json` cobre toda a gravação sem buracos nem alucinações óbvias.

---

## Passo 2 — Detectar retomadas e escolher as falas

Rode o detector de frases repetidas/retomadas antes de escolher os trechos manualmente:

```bash
python3 "$S/tentativas.py" kit/transcricao.json --saida work/tentativas.json
```

Resolva **todos os grupos** de `work/tentativas.json` seguindo estas regras de edição limpa:

1. **A última tentativa completa vence.** Só escolha uma tentativa anterior se a última tiver erro demonstrável (palavra trocada, tropeço audível, frase incompleta).
2. **Preserve o sentido exato:** nunca corte afirmação/negação (`"não"`), sujeito, números, condições (`"só se..."`) ou grau de certeza (`"talvez"`, `"nos meus testes"`).
3. **Improviso bom fica:** exemplos, esclarecimentos ou humor espontâneo que melhoram o argumento entram. Espera de prompter, preparação (`"tá, vamos lá"`, `"de novo"`), abandono de frase e duplicata saem.
4. **Pausas expressivas ficam:** não esmague todas as respirações a ponto de parecer robô; remova silêncios mortos longos, mas mantenha o ritmo humano da fala.
5. **Trabalhe por partes em gravações longas (> 15 min):** divida a transcrição em blocos de ~5 minutos para não perder contexto nem pular retomadas.

Monte `work/plano.json` (schema em [esquemas-e-scripts.md](esquemas-e-scripts.md#formato-do-planojson)) com um trecho por take mantido na ordem do vídeo, preenchendo `funcao` (`GANCHO`, `CONTEXTO`, `DESENVOLVIMENTO`, `PROVA`, `CONCLUSAO`) e `fala`.

**Pronto:** toda intenção do roteiro (ou da gravação) tem trecho escolhido, todo grupo de `tentativas.json` foi resolvido e zero retomada duplicada ficou no plano.

---

## Passo 3 — Portão de bordas pela forma de onda

O tempo de palavra do Whisper só aproxima a borda; quem põe o corte no lugar exato é o áudio real:

```bash
python3 "$S/bordas.py" work/plano.json --midia "<fonte>" --corrigir \
  --saida work/bordas.json --lista work/lista-escuta.md
```

- Corrige automaticamente **cabeça cortada**, **cauda/sílaba final engolida** e **silêncio excessivo** nas bordas, deixando respiro natural (padrão `0,08 s`).
- Rode novamente sem `--corrigir` para confirmar `reprovadas_alto_risco: 0`.
- Emenda em que o apresentador retomou falando colado (sem silêncio de nenhum lado) fica marcada como `ALTO` na `work/lista-escuta.md` com o timecode da timeline para conferência rápida de ouvido.

**Pronto:** `work/bordas.json` limpo e `work/lista-escuta.md` pronta.

---

## Passo 4 — Exportar timeline e/ou prévia + checar sobras

Conforme `perfil.md`:
- **Timeline editável (recomendado para vídeo longo):**
  ```bash
  python3 "$S/exportar_edl.py" work/plano.json --midia "<fonte>" --saida entrega
  ```
  Entrega `entrega/<slug>.fcpxml` e `entrega/<slug>.edl` prontos para importar no DaVinci Resolve, Premiere ou Final Cut mantendo a gravação original sem perda de qualidade e com marcadores por seção.
- **Prévia MP4 + legenda (se configurado ou pedido):**
  ```bash
  python3 "$S/montar.py" work/plano.json --midia "<fonte>" \
    --transcricao kit/transcricao.json --saida entrega --formato 16x9
  ```
- **Checagem final anti-sobra:** releia a concatenação das falas em `work/plano.json` (ou rode `tentativas.py` sobre o `.srt` gerado em `entrega/legenda.srt`) para garantir que **nenhuma frase repetida escapou** na montagem final.

---

## Passo 5 — Entregar para escuta

Entregue em `entrega/ENTREGA.md` e no chat:
- duração da gravação bruta → duração final decupada;
- arquivos gerados (`.fcpxml`, `.edl`, e prévia/legenda se houver);
- improvisos preservados e quaisquer dúvidas de sentido que precisem decisão do criador;
- **`work/lista-escuta.md`** destacando apenas as emendas de risco `ALTO`/`MÉDIO` com timecode exato.

> **Próximo passo natural:** depois que o criador der uma passada de ouvido rápida e fizer os ajustes finos dele na timeline, o vídeo está pronto para o **Modo 2 (Animar)** e o **Modo 3 (B-roll e Timeline)**.
