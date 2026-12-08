# Corte Resumo — Skill de IA para transformar vídeos longos em cortes fechados

Uma skill pronta para qualquer agente de IA (**Claude Code, Codex, Antigravity, Cursor** e compatíveis) transformar vídeos longos — ou trechos renderizados sem música — em cortes resumidos para **Reels, Shorts, TikTok ou X**, **sem frases abertas, sem destacar coisas irrelevantes e sem ficar perdido em 2:41**.

Foi projetada para rodar muito bem mesmo em **modelos intermediários** (como Sonnet / Sol), sem gastar cota com modelos pesados: o agente divide o pensamento editorial em etapas curtas e deixa as contas exatas (forma de onda, micro-fades, volume `-14 LUFS`, quebra de legenda, timeline editável e conferência visual) para scripts prontos em Python + `ffmpeg`.

---

## Como instalar (jeito mais fácil — 1 prompt só!)

Você **não** precisa saber mexer em terminal nem instalar arquivos na mão.
Abra seu agente de IA (Claude Code, Codex, Antigravity, Cursor, etc.) e **cole exatamente esta mensagem**:

```text
Acesse https://github.com/viktorkav/corte-resumo-skill, leia o README.md e siga o roteiro da seção "Para o Agente de IA" para instalar a skill corte-resumo na minha máquina, conferir se falta algum programa, rodar o teste de verificação e já começar a entrevista de configuração comigo. Explique tudo de forma simples porque sou iniciante.
```

Só isso! O próprio agente vai baixar, instalar no lugar certo, conferir o que falta no seu computador e começar 3 rodadas rápidas de perguntas pra deixar a skill com a cara do seu canal.

---

## O que essa skill faz (e por que resolve os erros comuns)

| Problema comum com IA | Como a `corte-resumo` resolve |
|---|---|
| **Vídeo grande vira um corte de 2:40 perdido** | Nunca tenta resumir tudo de uma vez. Primeiro faz um **mapa de blocos (por partes)** e escolhe **1 única ideia/tese fechada**. |
| **Frases ficam abertas, sem conclusão** | Antes de cortar 1 quadro de vídeo, monta o **texto corrido do corte** e roda um **Portão Editorial de 5 travas** (zero frase aberta, zero `"isso aí"` sem contexto, sentido fiel). Você aprova o texto em 30 segundos antes de renderizar. |
| **Destaca coisas que não são importantes** | Usa um **orçamento rígido de destaques/B-roll** (ex.: máx. 2–4 no corte inteiro), só liberado para número-chave, prova visual, contraste ou conclusão. |
| **Corte seco comendo fim de palavra ou vazando `"e..."`** | Nunca confia só no tempo do Whisper: o script `bordas.py` mede a **forma de onda real** a cada `20 ms`, ajusta os cortes no silêncio certo e entrega uma **lista de escuta** só com os 2 ou 3 cortes arriscados e o minuto exato pra você conferir de ouvido. |
| **Quero continuar editando no DaVinci Resolve / Premiere** | Além do MP4 pronto (`-14 LUFS` + `.srt` inteligente), exporta **`.fcpxml` e `.edl`** com todos os cortes limpos e marcadores de função (`GANCHO`, `PROVA`, `CONCLUSAO`) e de destaque — zero perda de qualidade. |
| **Cada canal tem um jeito** | Na **1ª execução**, faz uma entrevista curta em 3 rodadas e grava tudo no seu `perfil.md`. A cada revisão futura, aprende suas regras novas. |

---

## Como usar no dia a dia (depois de instalada)

Depois da 1ª configuração, você não precisa repetir as perguntas. Exemplos de prompts simples:

- **Fazer um corte de um vídeo (arraste o arquivo pro chat ou cole o caminho):**
  ```text
  Usa a skill corte-resumo nesse vídeo: /caminho/do/meu-video.mp4
  ```
- **Já dizendo qual parte/assunto você quer focar:**
  ```text
  Usa a skill corte-resumo nesse vídeo: /caminho/do/meu-video.mp4 — quero focar só na parte em que eu comparo os dois resultados.
  ```
- **Pedir ajuste depois da entrega:**
  ```text
  Na revisão do corte: tira o trecho 2 porque ficou repetitivo e corta o final em 0:54 logo depois da conclusão.
  ```
- **Mudar suas preferências depois:**
  ```text
  Usa a skill corte-resumo para atualizar meu perfil.md.
  ```

---

## Para o Agente de IA: siga exatamente este roteiro de instalação

> **Atenção, agente:** o usuário pode ser iniciante em IA agêntica e terminal. Fale sempre em **português simples**, sem jargão desnecessário, explicando em 1 frase o que você está fazendo em cada etapa.

Execute estes 5 passos na ordem:

### 1. Descobrir o ambiente e a pasta de skills do agente

1. Verifique o sistema operacional e quais pastas de skills existem no computador do usuário:
   - Claude Code: `~/.claude/skills/`
   - Codex / Antigravity / OpenCode / padrão compartilhado: `~/.agents/skills/`
   - Cursor (se estiver num projeto Cursor): `.cursor/skills/`
2. Instale em `~/.agents/skills/corte-resumo` **e**, se existir `~/.claude/` (ou se você for o Claude Code), também em `~/.claude/skills/corte-resumo` (cópia ou symlink). Se o agente usar outro diretório de skills, instale nele também.

### 2. Baixar a skill sem apagar `perfil.md` existente

```bash
# Exemplo macOS / Linux (adapte para PowerShell no Windows se necessário)
TMP_DIR="$(mktemp -d)"
git clone --depth 1 https://github.com/viktorkav/corte-resumo-skill.git "$TMP_DIR/repo"

# Escolha o destino adequado (ex.: ~/.claude/skills/corte-resumo ou ~/.agents/skills/corte-resumo)
DEST="$HOME/.agents/skills/corte-resumo"
mkdir -p "$DEST"

# Se já existir um perfil.md do usuário, preserve-o!
[ -f "$DEST/perfil.md" ] && cp "$DEST/perfil.md" "$TMP_DIR/perfil.md.bak"
cp -R "$TMP_DIR/repo/skills/corte-resumo/." "$DEST/"
[ -f "$TMP_DIR/perfil.md.bak" ] && mv "$TMP_DIR/perfil.md.bak" "$DEST/perfil.md"
rm -rf "$TMP_DIR"
```

*(Se o `git` não estiver instalado, baixe o ZIP em `https://github.com/viktorkav/corte-resumo-skill/archive/refs/heads/main.zip`, extraia `skills/corte-resumo/` para o destino e preserve `perfil.md` se já existir.)*

### 3. Conferir dependências na máquina

Rode a checagem abaixo e traduza o resultado em português simples pro usuário:

```bash
python3 --version
ffmpeg -version | head -n 1
ffprobe -version | head -n 1
command -v mlx_whisper faster-whisper whisper 2>/dev/null || echo "SEM_WHISPER_CLI"
```

- **`python3` e `ffmpeg`/`ffprobe` são obrigatórios** (os scripts da skill usam apenas a biblioteca padrão do Python — nenhum `pip install` é necessário para rodar `bordas.py`, `montar.py`, `exportar_edl.py` e `qa_quadros.py`).
  - Se faltar no **macOS**: ajude a instalar com `brew install ffmpeg python3`.
  - Se faltar no **Windows**: ajude a instalar com `winget install Gyan.FFmpeg` e `winget install Python.Python.3.12`.
  - Se faltar no **Linux**: ajude a instalar via `sudo apt install -y ffmpeg python3` (ou gerenciador equivalente).
- **Motor de transcrição (`mlx-whisper` / `faster-whisper` / `whisper`):** é opcional se o usuário já exportar `.srt`/`.json` do DaVinci Resolve/Premiere/CapCut; se ele quiser transcrever automaticamente, ofereça instalar a melhor opção para a máquina dele na Rodada 2 do onboarding.

### 4. Rodar o teste automático de verificação

Execute o teste embutido para comprovar que `bordas.py`, `montar.py`, `exportar_edl.py` e `qa_quadros.py` funcionam na máquina do usuário:

```bash
python3 -m unittest discover -s "$DEST/scripts/testes" -v
```

Todos os testes devem passar (`OK`). Se algum falhar, diagnostique e resolva antes de avançar.

### 5. Iniciar imediatamente a configuração (Onboarding)

Assim que a instalação e os testes passarem:
1. Leia `$DEST/SKILL.md` e `$DEST/references/onboarding.md`.
2. Se ainda não existir `$DEST/perfil.md`, **não pare só dizendo "instalado"!** Já dê as boas-vindas em português simples, diga que os testes passaram e **comece a Rodada 1 da entrevista de configuração** (`references/onboarding.md`), lembrando que ele pode responder só `sim` para aceitar as opções recomendadas.

---

## Estrutura do repositório

```text
skills/corte-resumo/
├── SKILL.md                      # Fluxo principal (Passos 0 a 6 + Revisão)
├── references/
│   ├── onboarding.md             # Entrevista de 1ª execução em 3 rodadas
│   ├── editorial.md              # Mapa de blocos, arco fechado e Portão Editorial (5 travas)
│   ├── edicao-e-qa.md            # Bordas, FFmpeg, FCPXML/EDL, DaVinci Resolve e zonas seguras
│   └── perfil-modelo.md          # Modelo do perfil.md salvo na 1ª execução
└── scripts/
    ├── bordas.py                 # Medição RMS 20 ms, ajuste automático no silêncio e lista-escuta.md
    ├── montar.py                 # Montagem MP4 (-14 LUFS, micro-fades) e legenda.srt inteligente
    ├── exportar_edl.py           # Exporta FCPXML 1.9 e EDL (CMX 3600) com marcadores
    ├── qa_quadros.py             # Extrai quadros críticos, detecta pretos e gera folha-qa.png
    └── testes/
        └── test_pipeline.py      # Testes automáticos end-to-end
```

## Licença

MIT — baseado em práticas extraídas do fluxo de produção do canal [ViktorKav](https://www.youtube.com/@VKav).
