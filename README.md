# Produção de Vídeo — Skill completa de pós-produção para agentes de IA

Uma skill única e **neutra em identidade visual** para qualquer agente de IA (**Claude Code, Codex, Antigravity, Cursor** e compatíveis) cobrir as 4 etapas da pós-produção de um canal:

1. **Decupagem de vídeo longo:** encontra frases repetidas/retomadas, mede os cortes direto na forma de onda e entrega timeline editável + **lista de escuta** só com os cortes arriscados.
2. **Animar vídeo longo:** cria animações em Remotion (ou motor escolhido) lendo **o Design System da sua própria vault**, validando **1 peça piloto** com voz antes do lote inteiro e conferindo ritmo e transparência real.
3. **B-roll, animações e fechamento na timeline viva:** lê a timeline que você ajustou no editor (`.fcpxml` ou `.srt`), reprojeta cada apoio pela fala exata (`fala_ancora` — deixando fora apoios de falas que você cortou) e devolve um **FCPXML 1.9 multi-faixa** (V1 A-roll + V3 telas cheias + V4 overlays transparentes).
4. **Cortes sociais / resumos (Reels, Shorts, TikTok e X):** transforma vídeos longos em cortes fechados de 60–90 s **sem frases abertas, sem destacar o que não importa e sem virar um corte de 2:40 perdido**.

Projetada para rodar bem até em **modelos intermediários** (ex.: Sonnet / Sol): quebra decisões editoriais em passos curtos com critério `Pronto:` e delega áudio, retomadas, projeção de timeline, ritmo, legendas, exportação e QA visual para 7 scripts determinísticos em Python padrão + `ffmpeg`.

---

## Como instalar (jeito mais fácil — 1 prompt só!)

Você **não** precisa saber mexer em terminal nem copiar pasta na mão.
Abra seu agente de IA (Claude Code, Codex, Antigravity, Cursor, etc.) e **cole esta mensagem**:

```text
Acesse https://github.com/viktorkav/producao-video-skill, leia o README.md e siga o roteiro da seção "Para o Agente de IA" para instalar a skill producao-video na minha máquina, conferir se falta algum programa, rodar os testes de verificação e já começar a configuração comigo. Explique tudo de forma simples porque sou iniciante.
```

O agente baixa, instala no lugar certo (com symlink único para não duplicar), roda os 9 testes automáticos na sua máquina e conduz a configuração rápida (onde você pode responder só `"sim"` para as opções recomendadas).

---

## Como usar no dia a dia (depois de instalada)

Seu perfil fica salvo em `~/.config/producao-video/perfil.md` (fora da pasta da skill, preservado em atualizações e compartilhado entre Claude Code, Codex e Antigravity). É só arrastar um vídeo pro chat e escolher o modo:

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
  Usa a skill producao-video (Modo 3 - B-roll e Timeline) com o FCPXML que exportei do editor e o manifesto de apoios em /caminho/do/projeto.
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

## Limites honestos e escolhas técnicas

- **Retomadas (`tentativas.py`):** detecta automaticamente frases repetidas de 4+ palavras iguais dentro de 75 s (padrão configurável via `--n` e `--janela`). Retomadas parafraseadas ou muito distantes são tratadas na revisão editorial do passo 2.
- **Bordas (`bordas.py`):** para evitar estender um corte e engolir a palavra seguinte quando a fala emenda sem pausa, o ajuste automático respeita `--deslocamento-max` (padrão `0.18 s`). O que não tem silêncio limpo nesse limite fica intacto e sobe como `ALTO` na `lista-escuta.md`.
- **FCPXML vs EDL (`exportar_edl.py`):** prefira sempre o **`.fcpxml`** ao importar no DaVinci Resolve, Premiere ou Final Cut — ele leva a cadência exata (`29.97`, `23.976`, `30`, `60`) e as múltiplas faixas (V1 + V3 telas cheias + V4 overlays). O `.edl` sai com Drop-Frame exato em `29.97` e registra os apoios como comentários de referência (`* APOIO`).
- **Transparência real (`qa_quadros.py --exigir-alfa`):** suporta ProRes 4444, MOV RGBA e WebM VP9 (`alpha_mode=1`) e mede os pixels transparentes de fato — um RGBA/ProRes 4444 com fundo 100% opaco é reprovado.

---

## Para o Agente de IA: siga exatamente este roteiro de instalação

> **Atenção, agente:** fale em **português simples**, sem jargão desnecessário, explicando em 1 frase o que você está fazendo em cada passo.

Execute estes 5 passos na ordem:

### 1. Baixar e instalar com pasta única + symlink (sem duplicar arquivos)

O perfil do usuário mora fora da skill (`~/.config/producao-video/perfil.md`), então atualizar a skill nunca apaga as preferências dele.

**macOS / Linux:**
```bash
TMP_DIR="$(mktemp -d)"
git clone --depth 1 https://github.com/viktorkav/producao-video-skill.git "$TMP_DIR/repo"

DEST="$HOME/.agents/skills/producao-video"
rm -rf "$DEST"
mkdir -p "$HOME/.agents/skills"
cp -R "$TMP_DIR/repo/skills/producao-video" "$DEST"
rm -rf "$TMP_DIR"

# Se Claude Code estiver presente (ou for o agente atual), crie SYMLINK (nunca segunda cópia)
if [ -d "$HOME/.claude" ]; then
  mkdir -p "$HOME/.claude/skills"
  rm -rf "$HOME/.claude/skills/producao-video"
  ln -s "$DEST" "$HOME/.claude/skills/producao-video"
fi
```

**Windows (PowerShell):**
```powershell
$tmp = Join-Path $env:TEMP "producao-video-install"
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
git clone --depth 1 https://github.com/viktorkav/producao-video-skill.git $tmp

$dest = Join-Path $HOME ".agents\skills\producao-video"
if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
Copy-Item -Recurse -Force (Join-Path $tmp "skills\producao-video") $dest
Remove-Item -Recurse -Force $tmp

if (Test-Path (Join-Path $HOME ".claude")) {
  $claudeSkill = Join-Path $HOME ".claude\skills\producao-video"
  New-Item -ItemType Directory -Force -Path (Split-Path $claudeSkill) | Out-Null
  if (Test-Path $claudeSkill) { Remove-Item -Recurse -Force $claudeSkill }
  New-Item -ItemType Junction -Path $claudeSkill -Target $dest | Out-Null
}
```

*(Sem `git`: baixe `https://github.com/viktorkav/producao-video-skill/archive/refs/heads/main.zip` e extraia `skills/producao-video` para `$DEST`.)*

### 2. Conferir dependências na máquina

Detecte qual comando Python existe (`python3` no macOS/Linux; `py` ou `python` no Windows) e confira `ffmpeg`/`ffprobe`:

- **macOS / Linux:**
  ```bash
  PY="$(command -v python3 || command -v python)"
  "$PY" --version
  ffmpeg -version | head -n 1
  ffprobe -version | head -n 1
  command -v node npm mlx_whisper faster-whisper whisper 2>/dev/null || echo "OPCIONAIS_NAO_DETECTADOS"
  ```
- **Windows (PowerShell):**
  ```powershell
  $py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "python3" }
  & $py --version
  ffmpeg -version | Select-Object -First 1
  ffprobe -version | Select-Object -First 1
  ```

- **Obrigatórios:** Python 3 + `ffmpeg`/`ffprobe` (nenhum `pip install` é necessário para os 7 scripts). Se faltar, ajude a instalar (`brew install ffmpeg python3` no Mac; `winget install Gyan.FFmpeg` e `winget install Python.Python.3.12` no Windows; `sudo apt install -y ffmpeg python3` no Linux).
- **Opcionais:** `node`/`npm` (só para Remotion no Modo 2) e Whisper local (`mlx-whisper`, `faster-whisper` ou `whisper`).

### 3. Rodar os 9 testes automáticos de verificação

```bash
# macOS / Linux (no Windows troque "$PY" por $py e "$DEST" por $dest)
"$PY" -m unittest discover -s "$DEST/scripts/testes" -v
```

Todos os 9 testes devem passar (`OK`). Se algum falhar, diagnostique e corrija antes de avançar.

### 4. Iniciar a configuração imediatamente

Assim que os testes passarem:
1. Leia `$DEST/SKILL.md` e `$DEST/references/onboarding.md`.
2. Se ainda não existir `~/.config/producao-video/perfil.md`, dê as boas-vindas em português simples, confirme que os 9 testes passaram e comece o onboarding (Caminho A rápido se o usuário já trouxe um vídeo/tarefa, ou Caminho B completo em 3 rodadas se ele veio só instalar).

---

## Estrutura do repositório

```text
skills/producao-video/
├── SKILL.md                          # Roteador principal + regras universais
├── references/
│   ├── onboarding.md                 # Calibração adaptativa (1 rodada rápida ou 3 completas)
│   ├── decupagem.md                  # Modo 1: gravação bruta → timeline limpa + lista de escuta
│   ├── animar.md                     # Modo 2: Remotion lendo o Design System da vault + piloto
│   ├── broll-timeline.md             # Modo 3: projeção sobre timeline viva + FCPXML multi-faixa
│   ├── cortes-sociais.md             # Modo 4: resumos fechados + Portão Editorial (5 travas)
│   ├── esquemas-e-scripts.md         # Fonte única: schemas JSON, transcrição, ritmo e Resolve
│   └── perfil-modelo.md              # Modelo de ~/.config/producao-video/perfil.md
└── scripts/
    ├── tentativas.py                 # Detecta retomadas (4+ palavras repetidas em 75 s)
    ├── bordas.py                     # RMS 20 ms, limite --deslocamento-max e lista-escuta.md
    ├── checar_cobertura.py           # Valida ritmo, vãos curtos, layouts e blocos proibidos
    ├── projetar_apoios.py            # Projeta apoios pela fala_ancora sobre FCPXML/SRT vivo
    ├── montar.py                     # MP4 (-14 LUFS, micro-fades) e legenda.srt inteligente
    ├── exportar_edl.py               # FCPXML 1.9 válido (multi-faixa) + EDL Drop-Frame 29.97
    ├── qa_quadros.py                 # Folha de QA, pretos, zonas 9:16 e transparência real
    └── testes/
        └── test_pipeline.py          # 9 testes end-to-end e de regressão
```

## Licença

MIT
