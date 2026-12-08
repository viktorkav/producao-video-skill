# Produção de Vídeo — Skill completa de pós-produção para agentes de IA

Uma skill única e **neutra em identidade visual** para qualquer agente de IA (**Claude Code, Codex, Antigravity, Cursor** e compatíveis) cobrir as 4 etapas da pós-produção de um canal:

1. **Decupagem de vídeo longo:** encontra frases repetidas/retomadas, mede os cortes direto na forma de onda e entrega timeline editável + **lista de escuta** só com os cortes arriscados.
2. **Animar vídeo longo:** cria animações em Remotion (ou motor escolhido) lendo **o Design System da sua própria vault**, validando **1 peça piloto** com voz antes do lote inteiro e conferindo ritmo e transparência real.
3. **B-roll, animações e fechamento na timeline viva:** lê o `.fcpxml` que você ajustou no DaVinci Resolve / Final Cut (incluindo timecodes de câmera, `<gap>`s e overlays manuais) — ou o `.srt` da timeline no Premiere / CapCut — reprojeta cada apoio pela fala exata (`fala_ancora`) e devolve uma **cópia atualizada do seu FCPXML** com os novos apoios em faixas livres (ou a tabela exata de marcação na rota `.srt`).
4. **Cortes sociais / resumos (Reels, Shorts, TikTok e X):** transforma vídeos longos em cortes fechados de 60–90 s **sem frases abertas, sem destacar o que não importa e sem virar um corte de 2:40 perdido**.

Projetada para rodar bem até em **modelos intermediários** (ex.: Claude Sonnet ou equivalentes): quebra decisões editoriais em passos curtos com critério `Pronto:` e delega áudio, retomadas, projeção de timeline, ritmo, legendas, exportação e QA visual para scripts determinísticos em Python padrão + `ffmpeg`.

---

## Como instalar (jeito mais fácil — 1 prompt só!)

Você **não** precisa saber mexer em terminal nem copiar pasta na mão.
Abra seu agente de IA (Claude Code, Codex, Antigravity, Cursor, etc.) e **cole esta mensagem**:

```text
Acesse https://github.com/viktorkav/producao-video-skill, leia o README.md e siga o roteiro da seção "Para o Agente de IA" para instalar a skill producao-video na minha máquina, conferir se falta algum programa, rodar os testes de verificação e já começar a configuração comigo. Explique tudo de forma simples porque sou iniciante.
```

O agente baixa com segurança, instala no lugar certo (criando links para seus agentes sem duplicar arquivos), roda os 10 testes automáticos na sua máquina e conduz a configuração rápida (onde você pode responder só `"sim"` para as opções recomendadas).

---

## Como usar no dia a dia (depois de instalada)

Seu perfil fica salvo em `~/.config/producao-video/perfil.md` (ou na sua vault via ponteiro `perfil_vault:`) — preservado em atualizações e compartilhado entre todos os agentes. É só arrastar um vídeo pro chat e escolher o modo:

- **1) Decupar gravação bruta de vídeo longo:**
  ```text
  Usa a skill producao-video (Modo 1 - Decupagem) nessa gravação bruta: /caminho/da/gravacao.mp4
  ```
- **2) Criar animações usando o Design System da sua vault:**
  ```text
  Usa a skill producao-video (Modo 2 - Animar) nesse vídeo decupado. Quero aprovar o piloto primeiro usando o Design System da minha vault.
  ```
- **3) Encaixar animações e B-roll sobre a timeline que você ajustou:**
  ```text
  Usa a skill producao-video (Modo 3 - B-roll e Timeline) com o FCPXML (ou SRT) que exportei do editor e o manifesto de apoios em /caminho/do/projeto.
  ```
- **4) Fazer corte resumido para Reels / Shorts / TikTok / X:**
  ```text
  Usa a skill producao-video (Modo 4 - Cortes Sociais) nesse vídeo: /caminho/do/video.mp4
  ```
- **Pedir ajuste depois de qualquer entrega:**
  ```text
  Na revisão: tira o trecho 2 porque ficou repetitivo e corta o final em 0:54 logo depois da conclusão.
  ```

---

## Limites honestos e compatibilidade por editor

- **DaVinci Resolve e Final Cut Pro:** importam `.fcpxml` 1.9 nativamente com múltiplas faixas, timecode exato e preservação de `<gap>`s/overlays manuais (`--fcpxml-base`).
- **Premiere Pro e CapCut:** o Premiere não importa `.fcpxml` nativamente (exige conversão via DaVinci Resolve ou XtoCC). Para Premiere/CapCut, use o `.edl` na decupagem/cortes e a **Rota B (`.srt` + `tabela-apoios.md`)** no Modo 3.
- **Retomadas (`tentativas.py`):** detecta automaticamente frases repetidas de 4+ palavras iguais dentro de 75 s (configurável com `--n` e `--janela`). Retomadas parafraseadas ou distantes entram na leitura editorial.
- **Bordas (`bordas.py`):** respeita `deslocamento_max_s` (padrão `0.18 s`) para evitar puxar a palavra seguinte quando a fala emenda sem pausa; o que não tem silêncio limpo nesse limite sobe como `ALTO` na `lista-escuta.md`.
- **Transparência real (`qa_quadros.py --exigir-alfa`):** suporta ProRes 4444, MOV RGBA e WebM VP9 (`alpha_mode=1`) e mede os pixels transparentes de fato — arquivos com canal alfa 100% opaco são reprovados.

---

## Para o Agente de IA: siga exatamente este roteiro de instalação

> **Atenção, agente:** fale em **português simples**, sem jargão desnecessário, explicando em 1 frase o que você está fazendo em cada passo.

Execute estes 4 passos na ordem:

### 1. Baixar e instalar com segurança (migra perfil antigo + backup + symlink)

Os comandos abaixo falham imediatamente se o download quebrar (sem apagar uma instalação existente), migram qualquer `perfil.md` legado para `~/.config/producao-video/perfil.md` e criam links para Claude Code e Cursor apontando para a pasta única em `~/.agents/skills/producao-video`.

**macOS / Linux:**
```bash
set -euo pipefail
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

git clone --depth 1 https://github.com/viktorkav/producao-video-skill.git "$TMP_DIR/repo"
test -f "$TMP_DIR/repo/skills/producao-video/SKILL.md"

# Migra perfil.md legado (de versoes antigas dentro da pasta da skill) sem sobrescrever perfil existente
PERFIL_CFG="$HOME/.config/producao-video/perfil.md"
mkdir -p "$HOME/.config/producao-video"
for LEGADO in "$HOME/.agents/skills/producao-video/perfil.md" "$HOME/.claude/skills/producao-video/perfil.md"; do
  if [ -f "$LEGADO" ] && [ ! -f "$PERFIL_CFG" ]; then
    cp "$LEGADO" "$PERFIL_CFG"
  fi
done

DEST="$HOME/.agents/skills/producao-video"
mkdir -p "$HOME/.agents/skills"
if [ -d "$DEST" ]; then
  mv "$DEST" "$TMP_DIR/anterior.bak"
fi
cp -R "$TMP_DIR/repo/skills/producao-video" "$DEST"

# Symlink para Claude Code e Cursor quando presentes (sem criar copias divergentes)
for AGENT_DIR in "$HOME/.claude" "$HOME/.cursor"; do
  if [ -d "$AGENT_DIR" ]; then
    mkdir -p "$AGENT_DIR/skills"
    rm -rf "$AGENT_DIR/skills/producao-video"
    ln -s "$DEST" "$AGENT_DIR/skills/producao-video"
  fi
done
```

**Windows (PowerShell):**
```powershell
$ErrorActionPreference = "Stop"
$tmp = Join-Path $env:TEMP ("producao-video-" + [guid]::NewGuid().ToString("N"))
try {
  git clone --depth 1 https://github.com/viktorkav/producao-video-skill.git $tmp
  $novo = Join-Path $tmp "skills\producao-video"
  if (-not (Test-Path (Join-Path $novo "SKILL.md"))) { throw "Download incompleto." }

  # Migra perfil.md legado se existir
  $cfgDir = Join-Path $HOME ".config\producao-video"
  $perfilCfg = Join-Path $cfgDir "perfil.md"
  New-Item -ItemType Directory -Force -Path $cfgDir | Out-Null
  foreach ($legado in @(
    (Join-Path $HOME ".agents\skills\producao-video\perfil.md"),
    (Join-Path $HOME ".claude\skills\producao-video\perfil.md")
  )) {
    if ((Test-Path $legado) -and -not (Test-Path $perfilCfg)) {
      Copy-Item -Force $legado $perfilCfg
    }
  }

  $dest = Join-Path $HOME ".agents\skills\producao-video"
  New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
  $bak = Join-Path $tmp "anterior.bak"
  if (Test-Path $dest) { Move-Item -Force $dest $bak }
  Copy-Item -Recurse -Force $novo $dest

  foreach ($agentDir in @((Join-Path $HOME ".claude"), (Join-Path $HOME ".cursor"))) {
    if (Test-Path $agentDir) {
      $link = Join-Path $agentDir "skills\producao-video"
      New-Item -ItemType Directory -Force -Path (Split-Path $link) | Out-Null
      if (Test-Path $link) { Remove-Item -Recurse -Force $link }
      New-Item -ItemType Junction -Path $link -Target $dest | Out-Null
    }
  }
} finally {
  if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
}
```

*(Sem `git`: baixe `https://github.com/viktorkav/producao-video-skill/archive/refs/heads/main.zip`, valide `skills/producao-video/SKILL.md` e siga a mesma migração de perfil e cópia.)*

### 2. Conferir dependências na máquina

Detecte o comando Python (`python3` no macOS/Linux; `py` ou `python` no Windows) e confira `ffmpeg`/`ffprobe`:

- **macOS / Linux:**
  ```bash
  PY="$(command -v python3 || command -v python)"
  "$PY" --version
  ffmpeg -version | head -n 1
  ffprobe -version | head -n 1
  command -v node npm mlx_whisper whisper 2>/dev/null || true
  "$PY" -c "import faster_whisper; print('faster_whisper OK')" 2>/dev/null || true
  ```
- **Windows (PowerShell):**
  ```powershell
  $py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "python3" }
  & $py --version
  ffmpeg -version | Select-Object -First 1
  ffprobe -version | Select-Object -First 1
  & $py -c "import faster_whisper; print('faster_whisper OK')" 2>$null
  ```

- **Obrigatórios:** Python 3 + `ffmpeg`/`ffprobe` (zero `pip install` necessário para os scripts da skill). Se faltar, ajude a instalar (`brew install ffmpeg python3` no Mac; `winget install Gyan.FFmpeg` e `winget install Python.Python.3.12` no Windows; `sudo apt install -y ffmpeg python3` no Linux).
- **Opcionais:** `node`/`npm` (só para Remotion no Modo 2) e Whisper local (`mlx-whisper`, `faster-whisper` via Python ou `whisper` CLI).

### 3. Rodar os 10 testes automáticos de verificação

```bash
# macOS / Linux (no Windows use & $py e $dest)
"$PY" -m unittest discover -s "$DEST/scripts/testes" -v
```

Todos os 10 testes devem passar (`OK`). Se algum falhar, diagnostique e corrija antes de avançar.

### 4. Iniciar a configuração imediatamente

Assim que os testes passarem:
1. Leia `$DEST/SKILL.md` e `$DEST/references/onboarding.md`.
2. Se ainda não existir `~/.config/producao-video/perfil.md`, dê as boas-vindas em português simples, confirme que os 10 testes passaram e comece o onboarding (Caminho A rápido se o usuário já trouxe um vídeo/tarefa, ou Caminho B completo em 3 rodadas se veio só instalar).

---

## Estrutura do repositório

```text
skills/producao-video/
├── SKILL.md                          # Roteador principal + regras universais
├── references/
│   ├── onboarding.md                 # Calibração adaptativa (1 rodada rápida ou 3 completas)
│   ├── decupagem.md                  # Modo 1: gravação bruta → timeline limpa + lista de escuta
│   ├── animar.md                     # Modo 2: Remotion lendo o Design System da vault + piloto
│   ├── broll-timeline.md             # Modo 3: projeção sobre timeline viva + FCPXML patch / SRT
│   ├── cortes-sociais.md             # Modo 4: resumos fechados + Portão Editorial (5 travas)
│   ├── esquemas-e-scripts.md         # Fonte única: schemas JSON, transcrição, ritmo e Resolve
│   └── perfil-modelo.md              # Modelo YAML+MD de ~/.config/producao-video/perfil.md
└── scripts/
    ├── perfil_cfg.py                 # Leitor YAML frontmatter + ponteiro perfil_vault
    ├── tentativas.py                 # Detecta retomadas (4+ palavras repetidas em 75 s)
    ├── bordas.py                     # RMS 20 ms, limite --deslocamento-max e lista-escuta.md
    ├── checar_cobertura.py           # Valida ritmo, vãos curtos, layouts, cobertura e perfil
    ├── projetar_apoios.py            # Projeta apoios pela fala_ancora (FCPXML com TC de câmera ou SRT)
    ├── montar.py                     # MP4 (-14 LUFS, micro-fades) e legenda.srt inteligente
    ├── exportar_edl.py               # FCPXML 1.9 (novo ou --fcpxml-base) + EDL Drop-Frame 29.97
    ├── qa_quadros.py                 # Folha de QA, pretos, zonas 9:16 e transparência real
    └── testes/
        └── test_pipeline.py          # 10 testes end-to-end e de regressão
```

## Licença

MIT
