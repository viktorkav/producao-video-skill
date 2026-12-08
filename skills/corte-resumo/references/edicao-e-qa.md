# Edição, bordas, timeline e QA visual

Guia técnico usado nos Passos 1, 3, 4, 5 e 6. Todos os scripts em `$SKILL_DIR/scripts/` usam apenas **Python 3 padrão + `ffmpeg`/`ffprobe`** — nenhuma biblioteca externa obrigatória.

---

## Formatos aceitos de transcrição (`kit/transcricao.json`)

`montar.py` aceita automaticamente:
1. **Whisper / mlx-whisper / faster-whisper JSON** (`{"segments": [{"start": ..., "end": ..., "text": ..., "words": [{"word": ..., "start": ..., "end": ...}]}]}`).
2. **Lista direta de palavras** (`{"palavras": [{"t": ..., "i": ..., "f": ...}]}` ou `[{"word": ..., "start": ..., "end": ...}]`).
3. **Arquivo `.srt` existente** (quando o criador exporta do DaVinci Resolve, Premiere ou CapCut): `montar.py` lê o `.srt` e estima tempos proporcionais se não houver JSON por palavra *(mas prefira JSON por palavra sempre que possível para cortes precisos)*.

### Comandos rápidos de transcrição local

- **macOS Apple Silicon (`mlx-whisper`):**
  ```bash
  uvx --from mlx-whisper mlx_whisper kit/audio16k.wav \
    --model mlx-community/whisper-large-v3-turbo \
    --language pt --word-timestamps True \
    --output-format json --output-dir kit --output-name transcricao
  ```
- **Windows / Linux / CPU ou CUDA (`faster-whisper` ou `openai-whisper`):**
  ```bash
  whisper kit/audio16k.wav --model turbo --language pt \
    --word_timestamps True --output_format json --output_dir kit
  ```

---

## Formato do `work/plano.json`

```json
{
  "slug": "nome-do-corte",
  "tese": "Frase única com a tese central que o corte fecha.",
  "fps": 30,
  "trechos": [
    {
      "id": "T01",
      "funcao": "GANCHO",
      "inicio": 12.40,
      "fim": 16.85,
      "titulo": "Abertura da tese",
      "fala": "Transcrição esperada desse trecho."
    },
    {
      "id": "T02",
      "funcao": "PROVA",
      "inicio": 84.10,
      "fim": 118.50,
      "titulo": "Demonstração principal",
      "fala": "Transcrição esperada desse trecho."
    },
    {
      "id": "T03",
      "funcao": "CONCLUSAO",
      "inicio": 241.00,
      "fim": 258.20,
      "titulo": "Veredito final",
      "fala": "Transcrição esperada desse trecho."
    }
  ],
  "destaques": [
    {
      "trecho_id": "T02",
      "fonte_s": 96.40,
      "duracao_s": 3.0,
      "tipo": "numero",
      "texto": "3x mais rápido",
      "motivo": "Número central que comprova a tese."
    }
  ],
  "correcoes": [
    ["Cloud", "Claude"],
    ["palavravazada", "", 12.0, 13.0]
  ],
  "excluidos": [
    "03:15–04:30 — bloco de patrocínio",
    "04:30–07:10 — assunto paralelo fora da tese"
  ]
}
```

- `funcao`: `GANCHO`, `CONTEXTO`, `PROVA`, `DESENVOLVIMENTO` ou `CONCLUSAO` (define também a cor dos clips/marcadores no EDL/FCPXML).
- `correcoes`: `[de, para]` vale no corte todo; `[de, para, inicio_fonte, fim_fonte]` vale só naquela janela; `para` vazio (`""`) remove palavra vazada na legenda.

---

## Portão de bordas (`scripts/bordas.py`)

O Whisper frequentemente adianta o início da primeira palavra pós-pausa (vazando `"e"`, `"aí"`, `"eu"`) ou encerra antes de uma sílaba fraca final (`"-te"`, `"-do"`, `"s"`).

```bash
python3 "$S/bordas.py" work/plano.json --midia "<fonte>" --corrigir \
  --saida work/bordas.json --lista work/lista-escuta.md
```

O que o script faz:
1. Decodifica janelas curtas ao redor de cada `inicio` e `fim` com `ffmpeg` (PCM 16 kHz mono) e calcula o RMS a cada `20 ms`.
2. Estima o piso de silêncio do próprio áudio (ou usa `--limiar`, padrão adaptativo entre `-55 dB` e `-42 dB`).
3. Classifica cada borda:
   - `cabeca-cortada` / `cauda-cortada`: fala ativa dos dois lados do corte → **reprova** e com `--corrigir` busca o primeiro silêncio limpo (≥ `60 ms`) dentro de `±1,2 s`.
   - `fala-encostada`: borda cai em silêncio mas há ataque colado do outro lado → entra como **risco médio** na lista de escuta.
   - `silencio-longo`: mais de `350 ms` de silêncio morto antes/depois da fala → com `--corrigir` apara deixando `100 ms` de respiro natural (`--respiro 0.10`).
   - `ok`: borda limpa em silêncio com respiro natural.
4. Gera `work/lista-escuta.md` com **timecode da timeline montada** (ex.: `00:00:14.20`) ordenado do maior risco para o menor. Assim o criador ouve só os 2–3 pontos suspeitos em vez de revisar tudo.

---

## Montagem (`scripts/montar.py`)

```bash
python3 "$S/montar.py" work/plano.json --midia "<fonte>" \
  --transcricao kit/transcricao.json --saida entrega \
  --formato 16x9 --lufs -14
```

Opções úteis:
- `--formato`:
  - `16x9` (padrão): mantém a resolução/aspecto original (ou escala para `1920x1080`).
  - `9x16-crop`: recorte central vertical `1080x1920` (aceita `--crop-x` entre `0.0` e `1.0`, padrão `0.5` = centro, para acompanhar o rosto).
  - `9x16-enquadrado`: quadro `16:9` centralizado em canvas `1080x1920` escuro/desfocado, mantendo texto/interface original inteira na zona segura do Reels/Shorts/TikTok.
- `--queimar-legenda`: queima o `.srt` no vídeo dentro da zona segura inferior (acima dos botões do Reels/TikTok).
- `--so-legenda`: regenera apenas `entrega/legenda.srt` (instantâneo, após ajustar `correcoes`).
- `--fade-in 0.02 --fade-out 0.04`: micro-fades de áudio nas emendas (eliminam cliques digitais).
- `--lufs -14`: normalização loudness `loudnorm` em duas passadas para `-14 LUFS` / `-1 dBTP`.

---

## Timeline editável (`scripts/exportar_edl.py`) e DaVinci Resolve

```bash
python3 "$S/exportar_edl.py" work/plano.json --midia "<fonte>" --saida entrega
```

Gera:
- `entrega/<slug>.fcpxml` (FCPXML 1.9 — importa direto no **DaVinci Resolve**, **Final Cut Pro** e **Premiere Pro** mantendo o arquivo original intacto sem re-encode, com marcadores de função do arco e marcadores de destaque/B-roll).
- `entrega/<slug>.edl` (CMX 3600 — compatível com qualquer NLE clássico, com comentários `LOC:` nos pontos de destaque).

### Protocolo DaVinci Resolve (quando o criador usa Resolve)

Se o criador importar no Resolve ou usar automação/MCP no Resolve:
1. **Checkpoint antes de mutar:** exportar backup `.drp` antes de qualquer alteração numa timeline existente.
2. **Timeline nova para o corte:** nunca sobrescrever a timeline do vídeo longo; criar ou importar numa timeline separada (`Corte - <slug>`).
3. **Preservar ajustes manuais:** numa revisão, respeitar cor, áudio, música e trims manuais já feitos pelo criador; trocar só o trecho pedido.
4. **Cores por função** (padrão visual rápido): `GANCHO` = Orange, `CONTEXTO` = Blue, `PROVA`/`DESENVOLVIMENTO` = Teal/Green, `CONCLUSAO` = Purple.

---

## QA visual e zonas seguras (`scripts/qa_quadros.py`)

```bash
python3 "$S/qa_quadros.py" "entrega/<slug>.mp4" --plano work/plano.json \
  --saida work/qa --zonas
```

Extrai automaticamente:
- início (`0,5 s`),
- `0,25 s` antes e `0,25 s` depois de cada emenda (para pegar quadro preto ou pulo visual esquisito),
- meio de cada destaque planejado,
- último segundo do corte.

Monta `work/qa/folha-qa.png` (grade de miniaturas) com:
- carimbo do timecode e motivo do quadro;
- quando vídeo vertical (`9:16`) e `--zonas` ligado: linhas-guia translúcidas das **zonas ocupadas por Reels / Shorts / TikTok** (topo `~12%`, base `~22%`, lateral direita `~13%`) para checar numa olhada se rosto, legenda ou manchete foram invadidos.
