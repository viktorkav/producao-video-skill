# Modo 3 — B-roll, animações e fechamento na timeline

Encaixa os B-rolls e animações prontas (do Modo 2 ou da pasta do projeto) na **timeline viva do vídeo longo**, respeitando os ajustes manuais que o criador já fez, e fecha a conferência visual final.

---

## Princípio central: a timeline viva manda

O criador quase sempre ajusta a decupagem no editor depois do Modo 1 (aperta pausas, corta uma frase, troca um trecho de lugar). Por isso:
- **Nunca** jogue B-roll ou animação em timecodes cegos de um roteiro antigo.
- Sempre releia o estado atual da timeline (`plano.json` atualizado, `.srt`/FCPXML exportado do editor ou retrato do DaVinci Resolve) e **projete cada apoio pela fala exata (`fala_ancora`)**.
- Se o criador cortou uma fala que tinha um apoio ligado a ela, marque esse apoio como **"não utilizado (fala removida)"** — nunca reinsira uma fala que ele deletou!

---

## Passo 1 — Ler timeline viva e checar checkpoint

1. Se for editar um projeto aberto (ex.: DaVinci Resolve), faça **checkpoint de backup (`.drp`)** antes da primeira alteração ([esquemas-e-scripts.md](esquemas-e-scripts.md#protocolo-davinci-resolve)).
2. Confirme a duração atual, o `fps` da timeline e a lista de apoios disponíveis (`entrega/manifesto-apoios.json` do Modo 2 e/ou pasta de b-rolls do projeto).

---

## Passo 2 — Projetar e validar ritmo + duração

1. Posicione cada apoio na timeline viva encontrando sua `fala_ancora` na transcrição/timeline atual e monte `work/plano-apoios.json` (ou atualize `apoios` dentro de `work/plano.json`).
2. Rode o validador de ritmo e cobertura:
   ```bash
   python3 "$S/checar_cobertura.py" work/plano-apoios.json --duracao <duracao_timeline_s> \
     --saida work/cobertura-final.json
   ```
3. **Resolva pendências comuns antes de aplicar:**
   - **Vão curto de rosto (`0,3–4,9 s` entre duas telas cheias):** avise o criador — normalmente resolve estendendo 1 das peças para emendar colada ou puxando um B-roll curto para cobrir o vão.
   - **B-roll mais curto que a fala:**
     - diferença pequena (até ~20%): desacelere suavemente (ex.: `85%–90%`) se o clipe tiver movimento compatível;
     - diferença grande: corte para outro plano/B-roll ou volte ao rosto do apresentador no momento de transição — **nunca** congele o último frame feio sem motivo nem deixe buraco preto.
   - **Overlay sem canal alfa:** rode `qa_quadros.py <arquivo> --exigir-alfa` antes de colocar na faixa V4; se acusar ausência de alfa, devolva ao Modo 2 para re-exportar em ProRes 4444 / WebM VP9 alpha.

---

## Passo 3 — Organizar faixas e aplicar na timeline

Mantenha a hierarquia limpa de faixas (funciona no FCPXML, DaVinci Resolve, Premiere e Final Cut):

| Faixa | O que entra | Regra |
|---|---|---|
| **V1** | Câmera / A-roll decupado | Base contínua do vídeo |
| **V2** | Fundo / resgate / tela de apoio secundária | Só quando necessário |
| **V3** | **Telas cheias** (animações full-screen e B-roll) | Cobre a V1 com corte seco ou clique sonoro suave (se o canal usar) |
| **V4** | **Overlays transparentes** (títulos, lower-thirds, gráficos com alfa) | Sempre com canal alfa real, fora do rosto, entra sem clique brusco |
| **A1** | Voz principal | Intocada em volume/sincronia |
| **A2 / A3** | Efeitos sonoros (SFX) e trilha musical | Separados da voz para facilitar mixagem final |

### Como entregar a montagem

- **Via FCPXML multi-faixa (compatível com DaVinci Resolve, Premiere e Final Cut):**
  ```bash
  python3 "$S/exportar_edl.py" work/plano.json --midia "<fonte>" \
    --apoios work/plano-apoios.json --saida entrega
  ```
  Gera `entrega/<slug>.fcpxml` já com **V1 (A-roll decupado)** + **V3/V4 (telas cheias e overlays conectados exatamente no quadro certo)** + marcadores de revisão, pronto para importar no editor sem destruir o original!
- **Peças fixas do canal (se configuradas no `perfil.md`):** inclua CTA, tela final, trilha ou som de transição **somente** se o criador tiver cadastrado os próprios arquivos no `perfil.md`. Nunca invente nem force peças fixas.
- **Reexecução após ajuste manual do criador:** preserve tudo o que ele moveu à mão e atualize só o que mudou.

---

## Passo 4 — QA visual e checklist de entrega

1. Conferência de transparência e integridade nos apoios usados:
   - nenhum arquivo ausente (Media Offline);
   - todos os overlays com canal alfa confirmado (`qa_quadros.py --exigir-alfa`);
   - se houver render prévio da timeline montada, rode `qa_quadros.py <mp4> --plano work/plano.json --saida work/qa` e abra `work/qa/folha-qa.png` para confirmar zero quadro preto, zero texto cortado e rosto desobstruído sob overlays.
2. Entregue em `entrega/ENTREGA.md` uma **checklist clara**:
   - duração final da timeline e % de cobertura visual;
   - tabela de apoios aplicados (faixa, timecode de entrada, duração);
   - apoios não usados (e o motivo, ex.: fala removida na revisão);
   - vãos curtos ou pendências que pedem decisão do criador.
