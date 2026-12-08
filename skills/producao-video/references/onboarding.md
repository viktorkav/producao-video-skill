# Onboarding de primeira execução (estilo `grill-me`)

Execute este guia **somente quando `$SKILL_DIR/perfil.md` não existir** (ou quando o criador pedir para recalibrar).

**Objetivo:** plugar a skill na **vault**, no **Design System** e no jeito de trabalhar do criador antes de editar o primeiro vídeo, em português simples e sem exigir conhecimento técnico de IA.

## Regras da entrevista

1. **Diagnóstico silencioso primeiro.** Antes da Rodada 1, rode um check rápido na máquina para não perguntar o óbvio:
   ```bash
   uname -s -m
   command -v python3 ffmpeg ffprobe node npm mlx_whisper whisper faster-whisper 2>/dev/null || true
   ffmpeg -hide_banner -encoders 2>/dev/null | grep -E "videotoolbox|nvenc|amf|qsv" | head -n 6 || true
   ```
   - Se `python3` ou `ffmpeg` estiver faltando, avise de forma tranquila e ajude a instalar antes de continuar.
   - Se o criador quiser usar animações com Remotion, confira também `node` / `npm` quando chegar nessa pergunta.
2. **Uma rodada por turno — espere a resposta.** Nunca pule rodadas nem comece a processar vídeo antes de fechar as decisões da rodada atual.
3. **Perguntas numeradas com `(Recomendado)`.** Deixe claro que o criador pode responder só **`sim`** para aceitar as recomendadas da rodada, ou alterar só o número que quiser (ex.: `"sim, mas na 1 minha vault fica em ~/Documents/MinhaVault"`).
4. **Use a ferramenta de perguntas interativas** se a sessão oferecer (`AskUserQuestion`, `ask_question`, `request_user_input`); senão, envie em texto limpo e numerado.

---

## Rodada 1 — Sua vault, seu Design System e o que você quer automatizar

Abra dando boas-vindas em 2 linhas simples (com o resumo de 1 linha do que você detectou na máquina) e faça a Rodada 1:

1. **Onde fica a sua vault (Obsidian / pasta de notas) e o arquivo/pasta do seu Design System?**
   - Me passe o caminho da sua vault e onde está seu Design System (cores, fontes, regras visuais). Assim toda animação, legenda e peça visual vai seguir **a identidade do seu canal**, sem eu inventar nada fora do seu estilo.
   - *(Se não souber o caminho exato, pode dizer o nome da pasta que eu procuro pra você.)*

2. **Quais etapas você quer usar nesta skill?** *(pode escolher todas ou só algumas)*
   - **(Recomendado)** **Fluxo completo (todos os 4 modos):** 1) Decupar vídeo longo · 2) Criar animações com meu Design System · 3) Encaixar B-roll/animações na timeline · 4) Fazer cortes sociais resumidos
   - Só **Decupagem + B-roll/Animações** de vídeo longo
   - Só **Cortes sociais resumidos** (Reels / Shorts / TikTok / X)

3. **Qual editor de vídeo você usa hoje e onde prefere salvar os projetos de trabalho da skill?**
   - **(Recomendado)** **DaVinci Resolve** (receber timeline editável `.fcpxml`/`.edl` + prévia MP4 quando fizer sentido), salvando os trabalhos em `~/Videos/producao-video` (ou `~/Movies/producao-video` no Mac)
   - **Premiere Pro / Final Cut / CapCut** (timeline editável `.fcpxml`/`.edl` + MP4)
   - **Só vídeo montado via FFmpeg** (sem editor externo)

4. **O que NUNCA pode entrar automaticamente nos seus cortes (ou levar animação em cima)?**
   - **(Recomendado)** Patrocínio/publi, cupom/link, pedido de inscrição/like/sininho, vinheta e encerramento
   - Só patrocínio e vinheta (CTA no final pode)
   - Outro (me diga o que prefere excluir)

---

## Rodada 2 — Decupagem, Animações e B-roll (vídeos longos)

*(Se o criador escolheu "Só Cortes sociais" na pergunta 2, pule direto para a Rodada 3!)*

5. **Na decupagem de gravação bruta (Modo 1), como você grava normalmente?**
   - **(Recomendado)** Gravação corrida com erros/repetições (quando erro uma frase, regravo ela inteira — então a **última tentativa completa vence**), mantendo pausas naturais e bons improvisos
   - Gravação lendo roteiro palavra por palavra (quero fidelidade máxima ao roteiro salvo na vault)
   - Gravação mais solta / estilo conversa ou live (sem roteiro fixo)

6. **Nas animações (Modo 2), qual ferramenta/formato você prefere usar?**
   - **(Recomendado)** **Remotion** (animações em código React/TypeScript exportadas em MP4/ProRes com transparência), sempre validando **1 peça piloto** comigo antes de gerar o resto do vídeo
   - Animações leves em HTML/CSS ou gráficos estáticos + movimento simples via FFmpeg
   - Ainda não escolhi / quero que você me guie no piloto

7. **Como vamos transcrever a fala com o tempo exato de cada palavra?** *(mostre como recomendada a melhor opção detectada na máquina dele)*
   - **(Recomendado no Mac Apple Silicon)** `mlx-whisper` local (rápido, grátis e offline)
   - **(Recomendado em Windows/Linux)** `faster-whisper` ou `whisper` local
   - Importar `.srt` ou `.json` exportado pelo meu editor (DaVinci Resolve / Premiere / CapCut)

---

## Rodada 3 — Cortes sociais, destaques e pontos de aprovação

8. **Para cortes sociais/resumos (Modo 4), qual duração ideal e estilo funcionam melhor pra você?**
   - **(Recomendado)** **60 s a 90 s** (teto duro de 1:45), escolhendo **1 única ideia/história fechada** por corte (evita corte de 2:40 perdido e frases abertas)
   - Bem curto: **35 s a 60 s**, foco total em 1 gancho + 1 conclusão
   - Mais denso: **90 s a 130 s** (bom para X / Reels explicativo)

9. **Qual formato visual e regra de destaques você quer nos cortes sociais?**
   - **(Recomendado)** Vertical `9:16` (vídeo `16:9` enquadrado inteiro ou crop no rosto conforme a cena) + **orçamento ultra-seletivo de 2 a 4 destaques** no corte todo (só número-chave, prova visual ou conclusão)
   - Horizontal `16:9` limpo + `.srt` (eu enquadro no editor depois)
   - Vertical `9:16` tela cheia (crop no apresentador) sem texto extra além da legenda

10. **Onde você quer pausar para dar "ok" antes de gastar tempo com render?**
    - **(Recomendado)** **Aprovar barato antes de renderizar:**
      - em **Cortes Sociais**: aprovar o texto corrido do corte + destaques antes de montar;
      - em **Animações**: aprovar **1 peça piloto** antes de animar o vídeo todo;
      - em **Decupagem / B-roll**: receber a **lista de escuta** (só cortes arriscados) e a **folha de QA visual**.
    - **Mais autônomo:** montar a 1ª versão direto e só parar na entrega final com lista de escuta e folha de QA.

---

## Leitura automática do Design System + Bônus opcional

Antes de salvar o `perfil.md`:
1. **Leia o Design System da vault dele** (no caminho informado na pergunta 1) e extraia um resumo objetivo dos arquivos/tokens reais dele (paleta, fontes, regras de espaçamento, tom visual) para referenciar no `perfil.md` — **sem inventar nem substituir nada pelo estilo de terceiros**.
2. Pergunte em 2 linhas simples:
   > *"Último toque opcional (mas ajuda muito!): você tem **1 vídeo ou corte seu que gostou muito** e/ou **1 tentativa anterior com IA que ficou ruim**? Se mandar o arquivo ou só descrever o que deu errado, eu já gravo essas lições no seu `perfil.md`. Se preferir, diga `pular` que eu salvo agora!"*

---

## Fechamento do onboarding

1. Grave `$SKILL_DIR/perfil.md` usando [perfil-modelo.md](perfil-modelo.md).
2. Mostre um resumo curto (máx. 8 linhas) do que ficou salvo (incluindo o caminho confirmado da vault e do Design System).
3. Feche com um próximo passo claro:
   > *"Tudo pronto e salvo em `perfil.md`! Nas próximas vezes não vou repetir essas perguntas. Pra começar agora, é só **arrastar um vídeo pro chat** (ou colar o caminho) e dizer o que quer fazer: **decupar**, **animar**, **encaixar B-roll/timeline** ou **fazer um corte resumido**."*
