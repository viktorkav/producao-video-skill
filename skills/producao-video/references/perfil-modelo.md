---
perfil_vault: ""
python_cmd: "python3"
respiro_s: 0.08
silencio_max_s: 0.35
deslocamento_max_s: 0.18
abertura_min_s: 2.0
emenda_max_s: 0.25
vao_min_s: 5.0
meta_cobertura_min: 0.30
meta_cobertura_max: 0.55
---

# Perfil do Criador — Produção de Vídeo

> Local padrão: `~/.config/producao-video/perfil.md` (compartilhado entre todos os agentes e preservado em atualizações). Os scripts leem automaticamente o bloco YAML acima (e seguem `perfil_vault` se preenchido).

## Vault e Design System do criador
- **Caminho da vault:** `<caminho ou "não configurada">`
- **Caminho do Design System:** `<caminho ou "não configurado">`
- **Resumo do Design System (lido da vault):** `<fontes, cores e regras reais do criador>`
- **Pasta de roteiros na vault:** `<caminho ou "nenhuma">`

## Ambiente e ferramentas
- **Sistema operacional:** `<macOS / Windows / Linux>`
- **Encoder de hardware:** `<videotoolbox / nvenc / qsv / software>`
- **Motor de transcrição:** `<mlx-whisper / faster-whisper / whisper / importar do editor>`
- **Editor de vídeo:** `<DaVinci Resolve / Final Cut / Premiere / CapCut / só FFmpeg>`
- **Pasta padrão de trabalho:** `<~/Movies/producao-video ou ~/Videos/producao-video>`
- **Ferramenta de animação:** `<Remotion / HTML-FFmpeg / não definida>`
- **Pasta do projeto Remotion:** `<caminho ou "não definida">`

## Modo 1 — Decupagem (vídeos longos)
- **Estilo de gravação:** `<última tentativa completa vence | roteiro estrito | conversa livre>`
- **Saída preferida:** `<FCPXML + EDL | MP4 prévia | ambos>`

## Modos 2 e 3 — Animações, B-roll e Timeline
- **Aprovar 1 peça piloto antes do lote:** `<sim | não>`
- **Peças fixas do canal (opcional, caminhos locais):** `<nenhuma>`

## Modo 4 — Cortes Sociais / Resumos
- **Plataformas:** `<Reels / TikTok / Shorts / X>`
- **Duração alvo:** `<60–90 s (teto duro: 105 s)>`
- **Estilo de resumo:** `<1 ideia fechada por corte | síntese multi-ponto | perguntar por vídeo>`
- **Formato de vídeo:** `<16x9 | 9x16-crop | 9x16-enquadrado>`
- **Legenda:** `<.srt separado | queimada no vídeo | sem legenda>`
- **Orçamento de destaques:** `<máx. 2–4 por corte, só número-chave, prova visual ou conclusão>`
- **Aprovar texto corrido antes de montar (`aprovar_texto_antes`):** `<sim | não>`

## Blocos proibidos (fora de cortes e sem animação em cima)
- Patrocínio / publi / cupom / link / QR code
- CTA de inscrição / like / sininho / membros
- Vinheta, cumprimentos genéricos e encerramento

## Glossário de termos (correções fixas de legenda)
- `<termo errado>` → `<termo certo>`

## Regras aprendidas do canal
- Toda frase no corte fecha pensamento e gramática, sem depender de contexto cortado.
- Destaques visuais entram apenas para reforçar a tese central.
