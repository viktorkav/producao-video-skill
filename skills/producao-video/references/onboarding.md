# Onboarding de primeira execução (estilo `grill-me`)

Execute este guia quando `$PERFIL` (`~/.config/producao-video/perfil.md`) ainda não existir, ou quando o criador pedir para recalibrar.

**Objetivo:** coletar só o necessário em português simples, adaptando o tamanho da entrevista ao que o criador pediu agora.

## Regras da entrevista

1. **Diagnóstico silencioso primeiro:** verifique o ambiente antes de perguntar qualquer coisa técnica:
   - **macOS / Linux:**
     ```bash
     PY="$(command -v python3 || command -v python)"
     uname -s -m && "$PY" --version
     command -v ffmpeg ffprobe node npm mlx_whisper whisper 2>/dev/null || true
     "$PY" -c "import faster_whisper; print('faster_whisper OK')" 2>/dev/null || true
     ffmpeg -hide_banner -encoders 2>/dev/null | grep -E "videotoolbox|nvenc|amf|qsv" | head -n 6 || true
     ```
   - **Windows (PowerShell):**
     ```powershell
     $py = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "python3" }
     & $py --version
     Get-Command ffmpeg, ffprobe, node, whisper -ErrorAction SilentlyContinue
     & $py -c "import faster_whisper; print('faster_whisper OK')" 2>$null
     ```
   - Se `python` ou `ffmpeg` estiver faltando, ajude a instalar antes de continuar.
2. **Uma rodada por turno — espere a resposta** antes de seguir.
3. **Perguntas numeradas com `(Recomendado)` em primeiro**, avisando que responder só **`sim`** aceita tudo daquela rodada (ou ele muda só o número que quiser).
4. **Use a ferramenta de perguntas interativas** se a sessão tiver (`AskUserQuestion`, `ask_question`, `request_user_input`); sem ferramenta, mande em texto limpo numerado.

---

## Escolha do caminho (curto ou completo)

- **Caminho A — Configuração rápida (1 rodada, 4 perguntas):** use quando o criador já chegou com uma tarefa direta (ex.: *"decupe esta gravação"* ou *"faz um corte resumido deste vídeo"*). Pergunte só o essencial abaixo, grave `$PERFIL` (com o bloco YAML preenchido) e vá direto ao vídeo! Vault, Design System e preferências do Modo 2 ficam para a primeira vez que ele pedir animações ou visual customizado.
- **Caminho B — Configuração completa (3 rodadas):** use quando o criador pediu para configurar a skill toda logo na instalação.

---

## Caminho A — Configuração rápida (1 rodada)

Mostre em 1 linha o que foi detectado na máquina e faça estas 4 perguntas:

1. **Como vamos gerar a transcrição com o tempo exato de cada palavra?** *(recomende a melhor opção disponível na máquina)*
   - **(Recomendado no Mac Apple Silicon)** `mlx-whisper` local (rápido, grátis e offline)
   - **(Recomendado no Windows/Linux)** `faster-whisper` (via Python) ou `whisper` CLI local
   - Vou mandar o `.srt` ou `.json` exportado pelo meu editor (DaVinci Resolve / Premiere / CapCut)

2. **Como você prefere receber o resultado?**
   - **(Recomendado)** Timeline editável (`.fcpxml` para DaVinci Resolve / Final Cut; `.edl` ou tabela para Premiere) **+ prévia MP4 com legenda `.srt`**
   - Só vídeo montado pronto (`MP4` + `.srt`)
   - Só timeline editável (`.fcpxml` / `.edl`)

3. **Quais exclusões e duração valem para o seu canal?**
   - **(Recomendado)** Fora patrocínio, cupom/link, CTA de inscrição e vinheta; para cortes sociais, alvo de **60–90 s** (teto 1:45) focado em **1 ideia fechada** e **aprovar o texto corrido antes de montar**
   - Quero outra faixa de duração ou outras exclusões (me diga quais)

4. **Onde prefere salvar as pastas de trabalho e quer conectar uma vault/Design System agora?**
   - **(Recomendado)** Trabalhos em `~/Movies/producao-video` *(ou `~/Videos/producao-video` no Windows/Linux)*; **ainda não vou conectar vault/Design System agora** (configuro depois se precisar)
   - Já tenho vault/Design System (me passe o caminho da pasta ou o nome dela)

*(Gravou `$PERFIL` → siga imediatamente para o modo que o criador pediu!)*

---

## Caminho B — Configuração completa (3 rodadas)

### Rodada 1 — Seu setup, transcrição e vault

Mostre em 1 linha o que foi detectado na máquina e pergunte:

1. **Você tem uma vault (Obsidian / pasta de notas) com Design System?**
   - **(Recomendado se tiver)** Sim — me diga o caminho da vault e onde está seu Design System (cores, fontes e regras visuais), para toda animação seguir a identidade do seu canal
   - **Não tenho vault / Design System ainda** — seguir com visual limpo básico e perguntar antes de criar qualquer peça visual

2. **Quais modos você pretende usar?**
   - **(Recomendado)** **Todos os 4 modos:** Decupagem · Animações · B-roll/Timeline · Cortes sociais
   - Só Decupagem + B-roll/Animações (vídeo longo)
   - Só Cortes sociais resumidos (Reels / Shorts / TikTok / X)

3. **Qual editor de vídeo você usa e como quer receber os arquivos?**
   - **(Recomendado)** **DaVinci Resolve / Final Cut** — timeline `.fcpxml` multi-faixa + prévia MP4 com `.srt` quando útil
   - **Premiere Pro / CapCut** — `.edl`, tabela de timecodes (ou conversão de `.fcpxml`) + MP4 com `.srt`
   - **Só vídeo montado via FFmpeg** (`MP4` + `.srt`)

4. **Como vamos transcrever a fala com tempo por palavra?** *(coloque como recomendada a opção mais fácil para a máquina dele)*
   - **(Recomendado no Mac Apple Silicon)** `mlx-whisper` local
   - **(Recomendado no Windows/Linux)** `faster-whisper` (via Python) ou `whisper` local
   - Importar `.srt` / `.json` do meu editor

### Rodada 2 — Vídeo longo (Decupagem e Animações)

*(Se na pergunta 2 ele escolheu "Só Cortes sociais", pule direto para a Rodada 3!)*

5. **Na decupagem (Modo 1), qual estilo de gravação é o seu?**
   - **(Recomendado)** Gravação com repetições (**última tentativa completa vence**), mantendo bons improvisos e pausas naturais
   - Leitura fiel ao roteiro salvo na vault
   - Conversa livre / live (sem roteiro fixo)

6. **Nas animações (Modo 2), qual ferramenta prefere?**
   - **(Recomendado)** **Remotion** (React/TypeScript exportando MP4 e overlays com transparência real), sempre validando **1 peça piloto** com voz antes do lote
   - Gráficos leves em HTML/FFmpeg
   - Decido quando rodar o primeiro vídeo

7. **O que deve ficar fora de cortes e sem animação em cima?**
   - **(Recomendado)** Patrocínio/publi, cupom/link, CTA de inscrição/like e vinheta
   - Só patrocínio e vinheta

### Rodada 3 — Cortes sociais, destaques e aprovações

8. **Para cortes sociais (Modo 4), qual duração e formato visual?**
   - **(Recomendado)** **60–90 s** (teto 1:45), **1 ideia fechada** por corte, vertical `9:16` (`16:9` enquadrado inteiro ou crop no rosto)
   - Curto **35–60 s**, vertical `9:16` tela cheia (crop no rosto)
   - Denso **90–130 s**, horizontal `16:9` limpo + `.srt`

9. **Como tratar destaques visuais / B-roll nos cortes sociais?**
   - **(Recomendado)** **Ultra-seletivo:** máx. **2 a 4 destaques** no corte todo, só para número-chave, prova visual ou conclusão
   - Só marcadores na timeline (sem texto sobre o vídeo)
   - Nenhum destaque (só fala limpa + `.srt`)

10. **Onde pausar para aprovação antes de renderizar?**
    - **(Recomendado)** Aprovar o **texto corrido** antes de montar cortes sociais e aprovar **1 piloto** antes do lote de animações; em todos os modos, entregar `lista-escuta.md` e `folha-qa.png`
    - Montar a 1ª versão direto e revisar só na entrega final

---

## Leitura do Design System + Bônus opcional

1. Se o criador informou um Design System na vault, leia os arquivos reais dele e registre o resumo (paleta, fontes, regras) em `$PERFIL`.
2. Pergunte em 2 linhas:
   > *"Último toque opcional: você tem **1 corte seu que ficou muito bom** e/ou **1 tentativa que ficou ruim**? Se mandar o arquivo ou contar o que deu errado, eu já gravo essas lições no seu perfil. Se preferir, responda `pular`!"*
   - Se mandar exemplos, extraia 3–6 regras concretas para `## Regras aprendidas do canal` em `$PERFIL`.

## Fechamento

1. Crie `~/.config/producao-video/` e grave `$PERFIL` mantendo o **bloco YAML no topo** de [perfil-modelo.md](perfil-modelo.md) com o `python_cmd` detectado e os valores calibrados *(se o criador quiser guardar o perfil na vault, grave o arquivo completo lá e ponha `perfil_vault: <caminho>` no YAML de `~/.config/producao-video/perfil.md`)*.
2. Mostre um resumo de até 8 linhas do perfil salvo.
3. Feche convidando para o primeiro vídeo: *"Tudo salvo em `perfil.md`! Nas próximas vezes já sigo esse padrão direto. Pode arrastar um vídeo aqui pro chat e dizer o que quer fazer (decupar, animar, encaixar B-roll ou fazer corte resumido)."*
