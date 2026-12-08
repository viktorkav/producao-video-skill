# Onboarding de primeira execução (estilo `grill-me`)

Execute este guia **somente quando `$SKILL_DIR/perfil.md` não existir** (ou quando o criador pedir para recalibrar o perfil).

**Objetivo:** configurar a skill com a cara exata do criador antes de cortar o primeiro vídeo, em linguagem simples e acessível (sem exigir conhecimento técnico de IA ou terminal).

## Regras da entrevista

1. **Diagnóstico silencioso primeiro.** Antes da Rodada 1, rode um check rápido na máquina para descobrir o que já está instalado (SO, `python3`, `ffmpeg`, `ffprobe`, encoders de hardware, `mlx-whisper` / `faster-whisper` / `whisper`). Nunca pergunte ao usuário algo que o terminal já responde sozinho.
   ```bash
   uname -s -m
   command -v python3 ffmpeg ffprobe mlx_whisper whisper faster-whisper 2>/dev/null || true
   ffmpeg -hide_banner -encoders 2>/dev/null | grep -E "videotoolbox|nvenc|amf|qsv" | head -n 6 || true
   ```
   - Se `python3` ou `ffmpeg` estiver faltando, avise de forma tranquila e ofereça instalar antes de continuar (no macOS: `brew install ffmpeg python3`; no Windows: `winget install Gyan.FFmpeg` / Python; no Linux: `apt`/`dnf`).
2. **Uma rodada por turno — espere a resposta.** Não pule para a rodada seguinte nem comece a editar vídeo antes de fechar a rodada atual.
3. **Perguntas numeradas com `(Recomendado)`.** Cada pergunta traz opções curtas e sem jargão, com a recomendada em primeiro. Deixe sempre claro que o usuário pode:
   - responder só **`sim`** para aceitar todas as recomendadas daquela rodada; ou
   - mudar só o que quiser (ex.: *"sim, mas na 1 quero 45–60s e na 2 quero resumo de vários pontos"*).
4. **Use a ferramenta de perguntas interativas** se a sessão tiver (`AskUserQuestion`, `ask_question`, `request_user_input`); sem ferramenta, mande em texto limpo e numerado.

---

## Rodada 1 — Seu estilo de vídeo e o que te incomoda hoje

Abra dando boas-vindas rápidas em 2 linhas (ex.: *"Pronto! Já chequei sua máquina [resumo em 1 linha do que achou]. Agora vou fazer 3 rodadas bem rápidas de perguntas pra deixar a skill com a cara do seu canal. Pode responder só `sim` em qualquer rodada se concordar com as opções recomendadas."*) e faça a Rodada 1:

1. **Onde você vai postar esses cortes e qual a duração ideal?**
   - **(Recomendado)** Reels / TikTok / Shorts entre **60 s e 90 s** (teto duro de 1:45 — sem deixar esticar demais)
   - Bem curtinho e direto: **35 s a 60 s**
   - Corte mais denso / X / YouTube: **90 s a 130 s**
   - Outro (me diga a faixa)

2. **Quando você manda um vídeo grande (10–40 min), o que faz um resumo ficar bom no seu estilo?**
   - **(Recomendado)** Escolher **1 única ideia ou história completa** do vídeo e fechar começo-meio-fim nela (evita aquele corte de 2:40 perdido tentando resumir tudo)
   - Resumo geral do vídeo inteiro em **3 a 5 pontos-chave** conectados em ritmo rápido
   - Depende do vídeo (sempre me proponha 2–3 caminhos antes de montar)

3. **Quais erros mais te incomodam hoje quando tenta fazer isso com IA?** *(pode marcar vários ou escrever com suas palavras)*
   - **(Recomendado)** Todos os clássicos: **frases abertas sem conclusão**, **destacar coisas que não são tão importantes** e **ficar longo/perdido**
   - Cortes secos engolindo fim de palavra ou vazando começo da frase seguinte
   - Mudar o sentido do que eu falei ou matar meu jeito de falar
   - Outro (me conta o que aconteceu nos últimos testes)

4. **O que NUNCA pode entrar num corte seu?**
   - **(Recomendado)** Patrocínio/publi, cupom/link, pedido de inscrição/like/sininho, vinheta e encerramento
   - Só patrocínio e vinheta (CTA no final pode)
   - Nada específico / decido vídeo a vídeo

---

## Rodada 2 — Como você manda o vídeo e como quer receber

*(Adapte as opções da pergunta 7 conforme o diagnóstico técnico já rodado!)*

5. **O que você normalmente vai mandar pra mim aqui no chat?**
   - **(Recomendado)** Um vídeo longo já editado ou um trecho renderizado **sem música** (só fala + imagem)
   - Vídeo já publicado (com música de fundo)
   - Gravação bruta com erros e repetições de fala
   - Link do YouTube ou arquivo salvo no computador

6. **Como você prefere receber o resultado?**
   - **(Recomendado)** **Os dois:** arquivo de timeline editável (`.fcpxml` / `.edl` — você importa no DaVinci Resolve ou Premiere já com todos os cortes limpos pra pôr música/cor/b-roll) **+ uma prévia em MP4 com legenda `.srt`** pra assistir rápido
   - **Só o vídeo montado pronto** (MP4 + legenda `.srt`)
   - **Só a timeline editável** (`.fcpxml` / `.edl`, sem renderizar vídeo final)
   - **Direto no DaVinci Resolve** aberto na minha máquina

7. **Como vamos transcrever sua fala com o tempo exato de cada palavra?** *(coloque como recomendada a opção mais fácil que funciona na máquina dele)*
   - **(Recomendado no Mac Apple Silicon)** `mlx-whisper` rodando local no seu Mac (rápido, grátis e sem precisar de conta)
   - **(Recomendado no Windows/Linux)** `faster-whisper` ou `whisper` rodando local
   - Eu mesmo exporto a legenda/transcrição (`.srt` ou `.json`) do meu editor (DaVinci Resolve / Premiere / CapCut) e mando junto
   - Outro (me diga qual você usa)

---

## Rodada 3 — Visual, destaques e momento de aprovar

8. **Qual formato de tela você quer na prévia/vídeo montado?**
   - **(Recomendado)** Vertical `9:16` mantendo seu vídeo `16:9` inteiro centralizado (bom quando tem tela/texto/jogo que não pode cortar)
   - Vertical `9:16` tela cheia (recorte focado em você / no rosto)
   - Horizontal `16:9` (igual ao original — eu reenquadro no meu editor depois)

9. **Como você quer tratar os destaques visuais / B-roll / texto na tela?**
   - **(Recomendado)** **Ultra-seletivo:** no máximo **2 a 4 destaques** no corte inteiro, **só** para número-chave, prova visual, contraste ou conclusão — proibido destacar frase comum
   - **Só marcadores na timeline:** marcar onde cabe B-roll/zoom no meu editor, sem pôr texto por cima
   - **Nenhum destaque:** só corte limpo de fala + legenda `.srt`

10. **Você quer aprovar o texto do corte ANTES de eu montar o vídeo?**
    - **(Recomendado)** **Sim!** Me mostre primeiro o texto corrido do corte + duração + destaques (levo 30 segundos pra ler e já evito renderizar coisa errada). Depois de montar, me entregue a **lista de escuta** só com os cortes que valem conferir de ouvido.
    - **Não, monta direto** a 1ª versão e me entrega junto com a lista de escuta pra eu revisar.

---

## Bônus opcional — Afinar com 1 exemplo seu (super útil!)

Ao fechar a Rodada 3, pergunte em 2 linhas simples:
> *"Último toque opcional (mas ajuda muito!): você tem **1 corte seu que gostou muito** e/ou **1 tentativa que ficou ruim**? Pode mandar o vídeo, o texto ou só me contar o que deu errado nele — aí eu já gravo essas lições no seu perfil. Se preferir, pode dizer `pular` que eu já salvo tudo e a gente testa no primeiro vídeo!"*

Se o criador mandar exemplos:
- Analise o exemplo bom (ritmo, gancho, tamanho médio dos trechos, como fecha a ideia, quantos destaques usa).
- Analise o exemplo ruim (onde a frase ficou aberta, qual detalhe irrelevante entrou, por que ficou longo/perdido).
- Transforme isso em **3 a 6 regras concretas** dentro da seção `## Regras aprendidas do canal` do `perfil.md`.

---

## Fechamento do onboarding

1. Preencha e grave `$SKILL_DIR/perfil.md` usando [perfil-modelo.md](perfil-modelo.md).
2. Mostre um resumo curto (máx. 8 linhas) do perfil salvo.
3. Feche com um próximo passo óbvio para iniciantes:
   > *"Tudo configurado e salvo em `perfil.md`! Nas próximas vezes não vou repetir essas perguntas — já vou seguir o seu padrão direto. Pra testar agora, é só **arrastar um vídeo aqui pro chat** (ou colar o caminho dele) e me dizer se tem algum trecho ou assunto específico que você quer focar."*
