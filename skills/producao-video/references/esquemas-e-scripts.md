# Esquemas de dados, scripts e protocolo de segurança

Referência técnica compartilhada pelos 4 modos. Todos os scripts em `$SKILL_DIR/scripts/` usam **apenas Python 3 padrão + `ffmpeg`/`ffprobe`** (zero dependência externa obrigatória).

---

## Formatos de transcrição aceitos (`kit/transcricao.json`)

Os scripts (`tentativas.py` e `montar.py`) aceitam automaticamente:
1. **Whisper / mlx-whisper / faster-whisper JSON** (`{"segments": [{"start": ..., "end": ..., "text": ..., "words": [{"word": ..., "start": ..., "end": ...}]}]}`).
2. **Lista direta de palavras** (`{"palavras": [{"t": ..., "i": ..., "f": ...}]}` ou `[{"word": ..., "start": ..., "end": ...}]`).
3. **Arquivo `.srt` exportado do editor** (DaVinci Resolve, Premiere, CapCut) — tempos por palavra são estimados proporcionalmente quando não há JSON por palavra.

### Comandos rápidos de transcrição local

- **macOS Apple Silicon (`mlx-whisper`):**
  ```bash
  uvx --from mlx-whisper mlx_whisper kit/audio16k.wav \
    --model mlx-community/whisper-large-v3-turbo \
    --language pt --word-timestamps True \
    --output-format json --output-dir kit --output-name transcricao
  ```
- **Windows / Linux (`whisper` ou `faster-whisper`):**
  ```bash
  whisper kit/audio16k.wav --model turbo --language pt \
    --word_timestamps True --output_format json --output_dir kit
  ```

---

## Formato do `work/plano.json`

Usado pela **Decupagem (Modo 1)**, **B-roll/Timeline (Modo 3)** e **Cortes Sociais (Modo 4)**:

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
    },
    {
      "id": "T02",
      "funcao": "PROVA",
      "inicio": 84.10,
      "fim": 118.50,
      "titulo": "Demonstração principal",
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
    "03:15–04:30 — bloco de patrocínio"
  ]
}
```

---

## Formato do `work/cenas.json` e `entrega/manifesto-apoios.json`

Usado pelo **Animar (Modo 2)**, `checar_cobertura.py` e **B-roll/Timeline (Modo 3)**:

```json
{
  "slug": "nome-do-video",
  "meta_cobertura_min": 0.25,
  "meta_cobertura_max": 0.65,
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
      "fala_ancora": "quando a gente compara os dois resultados",
      "o_que_prova": "Mostra lado a lado o tempo antes e depois.",
      "arquivo": "renders/C01-comparacao.mp4"
    },
    {
      "id": "C02",
      "tipo": "overlay",
      "layout": "destaque-numero",
      "inicio": 19.0,
      "fim": 22.5,
      "fala_ancora": "isso reduziu quarenta por cento do tempo",
      "o_que_prova": "Reforça o número principal sem cobrir o rosto.",
      "arquivo": "renders/C02-numero.mov"
    }
  ]
}
```

---

## Resumo dos scripts em `$SKILL_DIR/scripts/`

| Script | Para que serve | Modos |
|---|---|---|
| `tentativas.py` | Detecta frases repetidas e retomadas na gravação bruta (última tentativa completa vence) | 1 |
| `bordas.py` | Mede RMS 20 ms na forma de onda, corrige cabeça/cauda cortada e gera `lista-escuta.md` | 1, 4 |
| `checar_cobertura.py` | Valida ritmo de animações/B-roll: 1ª cheia após 2 s, vãos curtos (`0,3–4,9 s`), sobreposição, layout repetido e blocos proibidos | 2, 3 |
| `montar.py` | Gera MP4 (`16x9`, `9x16-crop`, `9x16-enquadrado`) com micro-fades, `-14 LUFS` e `legenda.srt` inteligente | 1, 4 |
| `exportar_edl.py` | Exporta FCPXML 1.9 (com suporte multi-faixa V1 + V3/V4 de apoios!) e EDL CMX 3600 | 1, 3, 4 |
| `qa_quadros.py` | Monta `folha-qa.png` nos pontos críticos, detecta quadros pretos, desenha zonas seguras 9:16 e confere canal alfa de overlays (`--exigir-alfa`) | 2, 3, 4 |

---

## Protocolo DaVinci Resolve (e outros editores)

Quando o criador usa DaVinci Resolve (manual ou via automação/MCP):
1. **Checkpoint antes de mutar:** sempre exporte um backup `.drp` antes da primeira alteração num projeto aberto.
2. **Nunca salve/opere em `"Untitled Project"`** (pode travar modais internos ou a API do Resolve); trabalhe sempre num projeto nomeado.
3. **Timeline própria:** para cortes sociais ou novos ensaios, importe numa timeline separada (`Corte - <slug>`) sem sobrescrever a timeline principal do vídeo longo.
4. **Mídia regravada:** ao substituir um render corrigido, salve com caminho/versão nova (`v2`) em vez de sobrescrever o mesmo arquivo enquanto o editor está aberto (muitos editores mantêm cache do caminho antigo).
5. **Preservar trabalho manual:** em revisões, respeite cor, mixagem de áudio, música e trims manuais já feitos pelo criador.
