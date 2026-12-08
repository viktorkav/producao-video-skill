# Produção de Vídeo — Skill completa de pós-produção para agentes de IA

Uma skill única e **neutra em identidade visual** para qualquer agente de IA (**Claude Code, Codex, Antigravity, Cursor** e compatíveis) cobrir as 4 etapas da pós-produção de um canal:

1. **Decupagem de vídeo longo:** limpa erros de gravação, frases repetidas (retomadas) e pausas mortas, mede os cortes direto na forma de onda e entrega a timeline pronta + **lista de escuta** só com os cortes arriscados.
2. **Animar vídeo longo:** cria animações e gráficos lendo **o Design System da sua própria vault** (cores, fontes e regras do seu canal), sempre validando **1 peça piloto** antes de gerar o lote inteiro e checando o ritmo de cobertura.
3. **B-roll, animações e fechamento na timeline:** encaixa suas animações, overlays transparentes e B-rolls na timeline viva (respeitando cortes manuais que você já fez) em faixas organizadas (`.fcpxml` / `.edl` para DaVinci Resolve, Premiere ou Final Cut) + conferência visual.
4. **Cortes sociais / resumos (Reels, Shorts, TikTok e X):** transforma vídeos longos (ou trechos sem música) em cortes fechados de 60–90 s **sem frases abertas, sem destacar o que não importa e sem virar um corte de 2:40 perdido**.

Foi projetada para rodar muito bem mesmo em **modelos intermediários** (como Sonnet / Sol), sem queimar cota em modelos pesados: quebra as decisões em passos curtos e joga a parte matemática/técnica para scripts prontos em Python padrão + `ffmpeg`.

---

## Como instalar (jeito mais fácil — 1 prompt só!)

Você **não** precisa mexer em terminal nem copiar pasta na mão.
Abra seu agente de IA (Claude Code, Codex, Antigravity, Cursor, etc.) e **cole exatamente esta mensagem**:

```text
Acesse https://github.com/viktorkav/producao-video-skill, leia o README.md e siga o roteiro da seção "Para o Agente de IA" para instalar a skill producao-video na minha máquina, conferir se falta algum programa, rodar o teste de verificação e já começar a entrevista de configuração comigo (inclusive conectando minha vault e meu Design System). Explique tudo de forma simples porque sou iniciante.
```

Pronto! O próprio agente baixa, instala no lugar certo, testa tudo na sua máquina e conduz **3 rodadas rápidas de perguntas** (onde você pode responder só `"sim"` pras recomendações) pra deixar a skill calibrada pro seu canal e pro seu Design System.

---

## Como usar no dia a dia (depois de instalada)

Depois da 1ª configuração, o agente já conhece sua vault, seu Design System e suas regras. É só mandar o arquivo (ou arrastar pro chat) e dizer qual etapa quer:

- **1) Decupar gravação bruta de vídeo longo:**
  ```text
  Usa a skill producao-video (Modo 1 - Decupagem) nessa gravação bruta: /caminho/da/gravacao.mp4
  ```
- **2) Criar animações usando o Design System da sua vault:**
  ```text
  Usa a skill producao-video (Modo 2 - Animar) nesse vídeo decupado. Quero validar o piloto primeiro usando o Design System da minha vault.
  ```
- **3) Encaixar animações e B-roll na timeline:**
  ```text
  Usa a skill producao-video (Modo 3 - B-roll e Timeline) para montar a timeline com os apoios prontos da pasta /caminho/do/projeto.
  ```
- **4) Fazer corte resumido para Reels / Shorts / TikTok / X:**
  ```text
  Usa a skill producao-video (Modo 4 - Cortes Sociais) nesse vídeo: /caminho/do/video.mp4
  ```
- **Pedir ajuste depois de qualquer entrega:**
  ```text
  Na revisão: corta o trecho 2 porque ficou repetitivo e ajusta o final em 0:54 logo depois da conclusão.
  ```

---

## Por que ela evita as maiores dores da pós-produção com IA

| Dor comum | Como a `producao-video` resolve |
|---|---|
| **Decupagem deixa frases repetidas ou engole fim de palavra** | `tentativas.py` acha todas as retomadas ("última tentativa completa vence") e `bordas.py` mede o áudio real a cada `20 ms`, gerando uma `lista-escuta.md` com os poucos cortes que merecem ouvido humano. |
| **Animação fica fora do estilo do canal ou quebra o ritmo** | Lê o **Design System da sua vault**, valida **1 peça piloto** antes do lote inteiro e usa `checar_cobertura.py` para barrar telas cheias cedo demais, vãos curtos de rosto (`0,3–4,9 s`), layouts repetidos e sobreposição em patrocínio/CTA. |
| **Overlay tampa o apresentador ou B-roll quebra a timeline** | `qa_quadros.py --exigir-alfa` barra overlay sem canal alfa real e `exportar_edl.py --apoios` exporta FCPXML multi-faixa (V1 A-roll + V3 telas cheias + V4 overlays) preservando seus arquivos originais intactos. |
| **Resumo de vídeo grande fica com 2:41 perdido e frases abertas** | Mapeia o vídeo grande em blocos (por partes), escolhe **1 única tese fechada** e exige passar num **Portão Editorial de 5 travas** (zero frase aberta, zero `"isso aí"` solto, orçamento rígido de destaques) antes de montar. |

---

## Para o Agente de IA: siga exatamente este roteiro de instalação

> **Atenção, agente:** o usuário pode ser iniciante em IA agêntica e terminal. Fale sempre em **português simples**, sem jargão desnecessário, explicando em 1 frase o que você está fazendo em cada passo.

Execute estes 5 passos na ordem:

### 1. Descobrir o ambiente e a pasta de skills do agente

1. Verifique o sistema operacional e quais pastas de skills existem no computador do usuário:
   - Claude Code: `~/.claude/skills/`
   - Codex / Antigravity / OpenCode / padrão compartilhado: `~/.agents/skills/`
   - Cursor (se estiver num projeto Cursor): `.cursor/skills/`
2. Instale em `~/.agents/skills/producao-video` **e**, se existir `~/.claude/` (ou se você for o Claude Code), também em `~/.claude/skills/producao-video` (cópia ou symlink). Se o agente usar outro diretório de skills, instale nele também.

### 2. Baixar a skill sem apagar `perfil.md` existente

```bash
# Exemplo macOS / Linux (adapte para PowerShell no Windows se necessário)
TMP_DIR="$(mktemp -d)"
git clone --depth 1 https://github.com/viktorkav/producao-video-skill.git "$TMP_DIR/repo"

# Escolha o destino adequado (ex.: ~/.agents/skills/producao-video e/ou ~/.claude/skills/producao-video)
DEST="$HOME/.agents/skills/producao-video"
mkdir -p "$DEST"

# Se já existir um perfil.md do usuário, preserve-o!
[ -f "$DEST/perfil.md" ] && cp "$DEST/perfil.md" "$TMP_DIR/perfil.md.bak"
cp -R "$TMP_DIR/repo/skills/producao-video/." "$DEST/"
[ -f "$TMP_DIR/perfil.md.bak" ] && mv "$TMP_DIR/perfil.md.bak" "$DEST/perfil.md"
rm -rf "$TMP_DIR"
```

*(Se o `git` não estiver instalado, baixe o ZIP em `https://github.com/viktorkav/producao-video-skill/archive/refs/heads/main.zip`, extraia `skills/producao-video/` para o destino e preserve `perfil.md` se já existir.)*

### 3. Conferir dependências na máquina

Rode a checagem abaixo e traduza o resultado em português simples pro usuário:

```bash
python3 --version
ffmpeg -version | head -n 1
ffprobe -version | head -n 1
command -v node npm mlx_whisper faster-whisper whisper 2>/dev/null || echo "OPCIONAIS_NAO_DETECTADOS"
```

- **`python3` e `ffmpeg`/`ffprobe` são obrigatórios** (todos os scripts usam apenas a biblioteca padrão do Python — nenhum `pip install` é obrigatório para rodar os 6 scripts da skill).
  - Se faltar no **macOS**: ajude a instalar com `brew install ffmpeg python3`.
  - Se faltar no **Windows**: ajude a instalar com `winget install Gyan.FFmpeg` e `winget install Python.Python.3.12`.
  - Se faltar no **Linux**: ajude a instalar via `sudo apt install -y ffmpeg python3` (ou gerenciador equivalente).
- **`node`/`npm`** (só necessário se o usuário escolher Remotion para o Modo 2) e **Whisper local** (`mlx-whisper`, `faster-whisper` ou `whisper`) são opcionais e serão definidos na entrevista.

### 4. Rodar o teste automático de verificação

Execute a suíte de testes embutida para comprovar que todos os 6 scripts funcionam na máquina do usuário:

```bash
python3 -m unittest discover -s "$DEST/scripts/testes" -v
```

Todos os 6 testes devem passar (`OK`). Se algum falhar, diagnostique e corrija antes de avançar.

### 5. Iniciar imediatamente a configuração (Onboarding)

Assim que a instalação e os testes passarem:
1. Leia `$DEST/SKILL.md` e `$DEST/references/onboarding.md`.
2. Se ainda não existir `$DEST/perfil.md`, **não pare só dizendo "instalado"!** Já dê as boas-vindas em português simples, diga que os 6 testes passaram e **comece a Rodada 1 da entrevista de configuração** (`references/onboarding.md`), perguntando pela vault/Design System dele e lembrando que ele pode responder só `sim` para aceitar as opções recomendadas.

---

## Estrutura do repositório

```text
skills/producao-video/
├── SKILL.md                          # Roteador principal + regras universais
├── references/
│   ├── onboarding.md                 # Entrevista de 1ª execução (conecta vault + Design System)
│   ├── decupagem.md                  # Modo 1: gravação bruta → timeline limpa + lista de escuta
│   ├── animar.md                     # Modo 2: animações neutras lendo o Design System da vault
│   ├── broll-timeline.md             # Modo 3: encaixe de apoios/overlays na timeline viva + QA
│   ├── cortes-sociais.md             # Modo 4: resumos fechados para Reels, Shorts, TikTok e X
│   ├── esquemas-e-scripts.md         # Formatos JSON, transcrição e protocolo DaVinci Resolve
│   └── perfil-modelo.md              # Modelo do perfil.md salvo na 1ª execução
└── scripts/
    ├── tentativas.py                 # Detecta frases repetidas / retomadas na gravação bruta
    ├── bordas.py                     # Medição RMS 20 ms, ajuste no silêncio e lista-escuta.md
    ├── checar_cobertura.py           # Valida ritmo, vãos curtos, layouts e blocos proibidos
    ├── montar.py                     # Montagem MP4 (-14 LUFS, micro-fades) e legenda.srt inteligente
    ├── exportar_edl.py               # Exporta FCPXML 1.9 (multi-faixa V1+V3+V4) e EDL CMX 3600
    ├── qa_quadros.py                 # Folha de QA visual, quadros pretos, zonas 9:16 e checagem alfa
    └── testes/
        └── test_pipeline.py          # 6 testes automáticos end-to-end
```

## Licença

MIT
