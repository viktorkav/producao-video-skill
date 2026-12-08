# Esquemas de dados, scripts e protocolo de segurança

Fonte única de referência técnica compartilhada pelos 4 modos. Todos os scripts em `$SKILL_DIR/scripts/` usam **apenas Python 3 padrão + `ffmpeg`/`ffprobe`**.

---

## Formatos de transcrição (`kit/transcricao.json`)

`tentativas.py`, `montar.py` e `projetar_apoios.py` aceitam automaticamente:
1. **Whisper / mlx-whisper / faster-whisper JSON** (`{"segments": [{"start": ..., "end": ..., "text": ..., "words": [{"word": ..., "start": ..., "end": ...}]}]}`).
2. **Lista direta de palavras** (`{"palavras": [{"t": ..., "i": ..., "f": ...}]}` ou `[{"word": ..., "start": ..., "end": ...}]`).
3. **Arquivo `.srt` exportado do editor** (tempos por palavra estimados proporcionalmente quando não há JSON por palavra).

### Comandos de transcrição local

- **Extrair áudio base (16 kHz mono):**
  ```bash
  ffmpeg -hide_banner -y -i "<fonte>" -map 0:a:0 -ac 1 -ar 16000 kit/audio16k.wav
  ```
- **macOS Apple Silicon (`mlx-whisper`):**
  ```bash
  uvx --from mlx-whisper mlx_whisper kit/audio16k.wav \
    --model mlx-community/whisper-large-v3-turbo \
    --language pt --word-timestamps True \
    --output-format json --output-dir kit --output-name transcricao
  ```
- **Windows / Linux (`whisper` CLI — renomeia `audio16k.json` para `transcricao.json`):**
  ```bash
  whisper kit/audio16k.wav --model turbo --language pt \
    --word_timestamps True --output_format json --output_dir kit \
    && mv kit/audio16k.json kit/transcricao.json
  ```
- **Windows / Linux (`faster-whisper` via Python):**
  ```bash
  "$PY" -c "import json; from faster_whisper import WhisperModel; m=WhisperModel('turbo'); segs,_=m.transcribe('kit/audio16k.wav', language='pt', word_timestamps=True); json.dump({'palavras':[{'t':w.word.strip(),'i':w.start,'f':w.end} for s in segs for w in (s.words or [])]}, open('kit/transcricao.json','w',encoding='utf-8'), ensure_ascii=False, indent=2)"
  ```

---

## Padrões de ritmo e cobertura

Valores padrão lidos do bloco YAML de `$PERFIL` (via `perfil_cfg.py`, seguindo `perfil_vault` quando preenchido) e ajustáveis pelo criador:
- **Bordas (`bordas.py --perfil "$PERFIL"`):** `respiro_s: 0.08`, `silencio_max_s: 0.35`, `deslocamento_max_s: 0.18`.
- **Ritmo visual (`checar_cobertura.py --perfil "$PERFIL"`):** `abertura_min_s: 2.0`, `emenda_max_s: 0.25`, `vao_min_s: 5.0`, `meta_cobertura_min: 0.30`, `meta_cobertura_max: 0.55` (overlays contam como rosto; aviso quando duas cenas vizinhas repetem o mesmo `layout`).

---

## Formato do `work/plano.json`

```json
{
  "slug": "nome-do-projeto",
  "tese": "Resumo em 1 frase do objetivo do corte ou vídeo.",
  "fps": 30,
  "trechos": [
    {
      "id": "T01",
      "funcao": "GANCHO",
      "inicio": 12.40,
      "fim": 16.85,
      "titulo": "Abertura",
      "fala": "Transcrição esperada desse trecho."
    }
  ],
  "destaques": [
    {
      "trecho_id": "T01",
      "fonte_s": 14.20,
      "duracao_s": 2.5,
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
    "03:15–04:30 — bloco de patrocínio"
  ]
}
```

---

## Formato do `cenas.json` e `manifesto-apoios.json`

```json
{
  "slug": "nome-do-video",
  "meta_cobertura_min": 0.30,
  "meta_cobertura_max": 0.55,
  "blocos_proibidos": [
    {"inicio": 180.0, "fim": 225.0, "motivo": "patrocinio"}
  ],
  "cenas": [
    {
      "id": "C01",
      "tipo": "tela-cheia",
      "layout": "comparacao",
      "inicio": 4.2,
      "fim": 12.8,
      "duracao": 8.6,
      "fala_ancora": "quando a gente compara os dois resultados",
      "o_que_prova": "Mostra lado a lado o tempo antes e depois.",
      "arquivo": "entrega/renders/C01-comparacao.mp4"
    },
    {
      "id": "C02",
      "tipo": "overlay",
      "layout": "destaque-numero",
      "inicio": 19.0,
      "fim": 22.5,
      "duracao": 3.5,
      "fala_ancora": "isso reduziu quarenta por cento do tempo",
      "o_que_prova": "Reforça o número principal sem cobrir o rosto.",
      "arquivo": "entrega/renders/C02-numero.mov"
    }
  ]
}
```

---

## Mapa dos scripts em `$SKILL_DIR/scripts/`

| Script | Função | Modos |
|---|---|---|
| `perfil_cfg.py` | Módulo compartilhado: lê YAML frontmatter do `perfil.md` e segue ponteiro `perfil_vault` | 1–4 |
| `tentativas.py` | Detecta retomadas (4+ palavras repetidas em 75 s) marcando a última como recomendada | 1 |
| `bordas.py` | Mede RMS 20 ms, corrige bordas dentro de `--deslocamento-max` e gera `lista-escuta.md` | 1, 4 |
| `checar_cobertura.py` | Valida ritmo, vãos curtos, layouts, blocos proibidos e meta de cobertura (lê `--perfil`) | 2, 3 |
| `projetar_apoios.py` | Lê timeline viva (`.fcpxml` com timecode de câmera + transcrição, ou `.srt`), casa cada `fala_ancora` e gera `plano-apoios.json` + `tabela-apoios.md` | 3 |
| `montar.py` | Monta MP4 (`16x9`, `9x16-crop`, `9x16-enquadrado`) com micro-fades, `-14 LUFS` e `.srt` inteligente | 1, 4 |
| `exportar_edl.py` | Exporta FCPXML 1.9 válido (novo ou `--fcpxml-base` preservando gaps/overlays manuais) e EDL Drop-Frame 29,97 | 1, 3, 4 |
| `qa_quadros.py` | Gera `folha-qa.png`, detecta pretos, desenha zonas 9:16 e mede transparência real (ProRes 4444 / RGBA / WebM VP9 `alpha_mode=1`) | 2, 3, 4 |

---

## Protocolo DaVinci Resolve (e outros editores)

1. **Backup antes de mutar:** exporte um `.drp` antes da primeira edição num projeto aberto.
2. **Projeto nomeado:** trabalhe sempre num projeto salvo com nome (evite `"Untitled Project"`).
3. **Timeline própria:** importe ensaios ou cortes sociais numa timeline separada (`Corte - <slug>`).
4. **Mídia regravada:** salve renders revisados com versão nova (`v2`) em vez de sobrescrever o mesmo arquivo enquanto o editor está aberto.
5. **Ajustes manuais preservados:** no Modo 3, exporte o `.fcpxml` atual e rode `exportar_edl.py --fcpxml-base` sobre uma cópia dele.
