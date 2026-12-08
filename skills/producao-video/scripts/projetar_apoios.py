#!/usr/bin/env python3
"""Projeta apoios/animacoes (manifesto-apoios.json) sobre a timeline viva pela fala_ancora (Modo 3).

Le a timeline atual ajustada pelo criador a partir de:
  1) Um FCPXML exportado do editor (`--fcpxml`) + transcricao da fonte (`--transcricao`):
     - Le `<resources>/<asset>` e subtrai o `start` (timecode de camera) de cada asset
       para converter tempos do FCPXML em segundos relativos da midia (`0..duracao`).
     - Mapeia `ref` por fonte (em timelines multi-fonte, usa `--midia-ref` ou o asset
       principal com maior duracao na spine).
     - Preserva a contagem exata de `<gap>`s e clipes conectados preexistentes.
     - O resultado alimenta `exportar_edl.py --fcpxml-base <editor.fcpxml> --apoios ...`
       para acrescentar os novos apoios sobre uma copia do FCPXML sem perder edicoes manuais.
  2) Uma legenda `.srt` exportada diretamente da timeline viva (`--srt`), gerando
     `plano-apoios.json` e uma tabela de marcacao (`--tabela`) com timecodes exatos.

Seguranca contra erro silencioso de timecode/fonte:
- Se mais da metade das cenas com `fala_ancora` nao for localizada (ou nenhuma for
  localizada), sai com codigo 1 alertando possivel divergencia de timecode ou fonte
  (use `--permitir-nao-encontradas` se o criador realmente deletou a maioria das falas).

Uso:
  python3 projetar_apoios.py --manifesto entrega/manifesto-apoios.json
                             (--fcpxml editor.fcpxml --transcricao kit/transcricao.json | --srt vivo.srt)
                             --saida work/plano-apoios.json [--tabela work/tabela-apoios.md]
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from typing import Any
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tentativas as tn  # noqa: E402


def _norm_tok(s: str) -> str:
    sem = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", sem.casefold())


def _parse_fcpxml_s(val: str | None) -> float:
    if not val:
        return 0.0
    s = val.strip().rstrip("s")
    if "/" in s:
        num, den = s.split("/", 1)
        return float(Fraction(int(num), int(den)))
    return float(s)


def _fmt_tc(seg: float) -> str:
    ms = max(0, int(round(seg * 1000)))
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    cs = (ms % 1000) // 10
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}.{cs:02d}"
    return f"{m:02d}:{s:02d}.{cs:02d}"


def ler_assets_fcpxml(root: ET.Element) -> dict[str, dict[str, Any]]:
    assets: dict[str, dict[str, Any]] = {}
    for asset in root.findall(".//resources/asset"):
        aid = asset.attrib.get("id", "")
        if not aid:
            continue
        rep = asset.find("media-rep")
        src = (rep.attrib.get("src") if rep is not None else None) or asset.attrib.get("src") or ""
        assets[aid] = {
            "id": aid,
            "name": asset.attrib.get("name", ""),
            "start_s": _parse_fcpxml_s(asset.attrib.get("start")),
            "duration_s": _parse_fcpxml_s(asset.attrib.get("duration")),
            "src": unquote(src),
        }
    return assets


def ler_spine_fcpxml(
    fcpxml_path: Path,
    midia_ref: str | None = None,
) -> dict[str, Any]:
    """Extrai trechos da spine com tempos normalizados pelo timecode de camera do asset."""
    root = ET.fromstring(fcpxml_path.read_text(encoding="utf-8"))
    assets = ler_assets_fcpxml(root)
    spine = root.find(".//sequence/spine")
    if spine is None:
        raise ValueError(f"FCPXML sem <sequence><spine>: {fcpxml_path}")

    itens: list[dict[str, Any]] = []
    dur_por_ref: dict[str, float] = {}
    gaps = 0
    conectados_existentes = 0
    cursor = 0.0
    idx = 0

    for child in list(spine):
        tag = child.tag.split("}")[-1]
        dur = _parse_fcpxml_s(child.attrib.get("duration"))
        if dur <= 0:
            continue

        # Conta clipes conectados preexistentes (overlays/b-rolls manuais do editor)
        for sub in list(child):
            if "lane" in sub.attrib:
                conectados_existentes += 1

        if tag in ("asset-clip", "clip", "mc-clip", "ref-clip"):
            idx += 1
            ref = child.attrib.get("ref", "")
            asset = assets.get(ref, {})
            asset_start_s = float(asset.get("start_s", 0.0))
            clip_start_s = _parse_fcpxml_s(child.attrib.get("start"))
            # Converte timecode de camera para tempo relativo do arquivo (0..duracao)
            midia_ini = max(0.0, clip_start_s - asset_start_s)
            dur_por_ref[ref] = dur_por_ref.get(ref, 0.0) + dur
            itens.append(
                {
                    "id": f"V{idx:02d}",
                    "ref": ref,
                    "asset_name": asset.get("name", ""),
                    "asset_src": asset.get("src", ""),
                    "asset_start_s": round(asset_start_s, 4),
                    "titulo": child.attrib.get("name", f"Clip {idx}"),
                    "inicio": round(midia_ini, 4),
                    "fim": round(midia_ini + dur, 4),
                    "timeline_inicio": round(cursor, 4),
                    "timeline_fim": round(cursor + dur, 4),
                }
            )
            cursor += dur
        elif tag == "gap":
            gaps += 1
            cursor += dur

    # Define qual ref corresponde a transcricao fornecida (em timelines multi-fonte)
    ref_escolhido: str | None = None
    if midia_ref:
        alvo = midia_ref.casefold()
        for rid, a in assets.items():
            if alvo in a["id"].casefold() or alvo in a["name"].casefold() or alvo in a["src"].casefold():
                ref_escolhido = rid
                break
    elif dur_por_ref:
        ref_escolhido = max(dur_por_ref.items(), key=lambda kv: kv[1])[0]

    refs_unicos = [r for r in dur_por_ref if r]
    if ref_escolhido and len(refs_unicos) > 1:
        trechos_filtrados = [it for it in itens if it["ref"] == ref_escolhido]
    else:
        trechos_filtrados = itens

    return {
        "trechos": trechos_filtrados,
        "todos_trechos": itens,
        "duracao_viva_s": round(cursor, 4),
        "gaps": gaps,
        "conectados_existentes": conectados_existentes,
        "fontes_na_spine": len(refs_unicos),
        "ref_transcricao": ref_escolhido,
    }


def projetar_palavras_no_vivo(
    trechos_vivos: list[dict[str, Any]],
    palavras_fonte: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    palavras_vivas: list[dict[str, Any]] = []
    for tr in trechos_vivos:
        src_ini = float(tr["inicio"])
        src_fim = float(tr["fim"])
        tl_ini = float(tr["timeline_inicio"])
        dur = src_fim - src_ini
        for w in palavras_fonte:
            meio = (w["i"] + w["f"]) / 2.0
            if src_ini <= meio <= src_fim:
                wi = max(0.0, w["i"] - src_ini) + tl_ini
                wf = min(dur, max(w["i"] - src_ini + 0.04, w["f"] - src_ini)) + tl_ini
                palavras_vivas.append({"t": w["t"], "i": round(wi, 3), "f": round(wf, 3)})
    return palavras_vivas


def localizar_ancora(
    ancora: str,
    palavras_vivas: list[dict[str, Any]],
    norm_vivas: list[str],
    apos_s: float = 0.0,
) -> dict[str, Any] | None:
    alvo_tokens = [_norm_tok(t) for t in ancora.split()]
    alvo_tokens = [t for t in alvo_tokens if t]
    if not alvo_tokens or not palavras_vivas:
        return None

    m = len(alvo_tokens)
    alvo_str = " ".join(alvo_tokens)
    n = len(norm_vivas)
    melhor: tuple[float, int, int] = (-1.0, 0, 0)

    tamanhos = sorted({max(1, m - 1), m, min(n, m + 1)})
    for tam in tamanhos:
        if tam > n:
            continue
        for i in range(0, n - tam + 1):
            janela = [t for t in norm_vivas[i : i + tam] if t]
            if not janela:
                continue
            inter = len(set(alvo_tokens) & set(janela))
            if inter == 0:
                continue
            cand_str = " ".join(janela)
            seq_score = difflib.SequenceMatcher(None, alvo_str, cand_str).ratio()
            tok_score = inter / max(len(set(alvo_tokens)), len(set(janela)))
            score = 0.7 * seq_score + 0.3 * tok_score
            if palavras_vivas[i]["i"] >= apos_s - 0.5:
                score += 0.01
            if score > melhor[0]:
                melhor = (score, i, i + tam)

    if melhor[0] < 0:
        return None
    score_final = round(min(1.0, melhor[0]), 3)
    i0, i1 = melhor[1], melhor[2]
    return {
        "score": score_final,
        "inicio": round(palavras_vivas[i0]["i"], 3),
        "fim_ancora": round(palavras_vivas[i1 - 1]["f"], 3),
        "texto_achado": " ".join(w["t"] for w in palavras_vivas[i0:i1]),
    }


def projetar_manifesto(
    manifesto: dict[str, Any],
    palavras_vivas: list[dict[str, Any]],
    duracao_viva: float,
    limiar: float = 0.70,
) -> dict[str, Any]:
    norm_vivas = [_norm_tok(w["t"]) for w in palavras_vivas]
    cenas_in = list(manifesto.get("cenas") or manifesto.get("apoios") or [])

    localizadas: list[dict[str, Any]] = []
    baixa_confianca: list[dict[str, Any]] = []
    nao_encontradas: list[dict[str, Any]] = []
    total_com_ancora = 0

    cursor_cronologico = 0.0
    for c in cenas_in:
        ancora = str(c.get("fala_ancora") or "").strip()
        dur_orig = float(
            c.get("duracao")
            if c.get("duracao") is not None
            else max(0.5, float(c.get("fim", 0.0)) - float(c.get("inicio", 0.0)))
        )

        if not ancora:
            copia = dict(c)
            copia["localizacao"] = {"modo": "tempo_fixo", "score": 1.0}
            localizadas.append(copia)
            continue

        total_com_ancora += 1
        achado = localizar_ancora(ancora, palavras_vivas, norm_vivas, apos_s=cursor_cronologico)
        if not achado or achado["score"] < 0.45:
            nao_encontradas.append(
                {
                    "id": c.get("id", "?"),
                    "fala_ancora": ancora,
                    "arquivo": c.get("arquivo"),
                    "motivo": "fala_ancora nao localizada na timeline viva",
                    "melhor_score": achado["score"] if achado else 0.0,
                }
            )
            continue

        ini_novo = achado["inicio"]
        fim_novo = round(min(duracao_viva, ini_novo + dur_orig), 3) if duracao_viva > 0 else round(ini_novo + dur_orig, 3)

        copia = dict(c)
        copia["inicio"] = ini_novo
        copia["fim"] = max(ini_novo + 0.1, fim_novo)
        copia["localizacao"] = {
            "modo": "fala_ancora",
            "score": achado["score"],
            "texto_achado": achado["texto_achado"],
        }

        if achado["score"] < limiar:
            baixa_confianca.append(copia)
        else:
            localizadas.append(copia)
            cursor_cronologico = ini_novo

    suspeita_divergencia = (
        total_com_ancora >= 1
        and len(localizadas) == 0
        and len(baixa_confianca) == 0
    ) or (
        total_com_ancora >= 2
        and len(nao_encontradas) > (len(localizadas) + len(baixa_confianca))
    )

    return {
        "slug": manifesto.get("slug", "projeto"),
        "duracao_viva_s": round(duracao_viva, 3),
        "meta_cobertura_min": manifesto.get("meta_cobertura_min"),
        "meta_cobertura_max": manifesto.get("meta_cobertura_max"),
        "blocos_proibidos": manifesto.get("blocos_proibidos", []),
        "cenas": localizadas,
        "baixa_confianca": baixa_confianca,
        "nao_encontradas": nao_encontradas,
        "suspeita_divergencia_tc_ou_fonte": suspeita_divergencia,
    }


def gerar_tabela_md(projetado: dict[str, Any]) -> str:
    linhas = [
        f"# Tabela de apoios na timeline viva — {projetado.get('slug', 'projeto')}",
        "",
        f"- **Duração da timeline viva:** `{_fmt_tc(projetado['duracao_viva_s'])}` ({projetado['duracao_viva_s']:.2f} s)",
        f"- **Apoios localizados:** `{len(projetado['cenas'])}` · **Baixa confiança:** `{len(projetado['baixa_confianca'])}` · **Não encontrados:** `{len(projetado['nao_encontradas'])}`",
        "",
        "| ID | Tipo / Faixa | Entrada | Saída | Score | Arquivo | Trecho localizado |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in projetado["cenas"]:
        faixa = "V4 (overlay)" if str(c.get("tipo", "")).lower() == "overlay" else "V3 (tela-cheia)"
        loc = c.get("localizacao") or {}
        linhas.append(
            f"| {c.get('id', '?')} | {faixa} | `{_fmt_tc(float(c['inicio']))}` | `{_fmt_tc(float(c['fim']))}` | "
            f"{loc.get('score', '—')} | `{c.get('arquivo', '—')}` | {loc.get('texto_achado', '—')} |"
        )
    if projetado["nao_encontradas"]:
        linhas.extend(["", "## Apoios não localizados", ""])
        for n in projetado["nao_encontradas"]:
            linhas.append(f"- **{n['id']}** (`{n['fala_ancora']}`): {n['motivo']} (melhor score: {n['melhor_score']})")
    linhas.append("")
    return "\n".join(linhas)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Projeta apoios/animacoes pela fala_ancora sobre a timeline viva (FCPXML com TC de camera ou SRT)."
    )
    parser.add_argument("--manifesto", type=Path, required=True, help="manifesto-apoios.json ou cenas.json")
    parser.add_argument("--fcpxml", type=Path, default=None, help="FCPXML exportado da timeline viva no editor")
    parser.add_argument("--transcricao", type=Path, default=None, help="transcricao.json da gravacao de origem (com --fcpxml)")
    parser.add_argument("--midia-ref", type=str, default=None, help="Nome/ID parcial do asset principal em FCPXML multi-fonte")
    parser.add_argument("--srt", type=Path, default=None, help="Alternativa: .srt exportado diretamente da timeline viva")
    parser.add_argument("--saida", type=Path, required=True, help="Caminho do plano-apoios.json projetado")
    parser.add_argument("--tabela", type=Path, default=None, help="Tabela Markdown opcional de timecodes (util na rota SRT)")
    parser.add_argument("--limiar", type=float, default=0.70, help="Score minimo para casar fala_ancora (padrao: 0.70)")
    parser.add_argument(
        "--permitir-nao-encontradas",
        action="store_true",
        help="Nao falhar mesmo quando a maioria das ancoras nao for encontrada",
    )
    args = parser.parse_args()

    manifesto = json.loads(args.manifesto.read_text(encoding="utf-8"))

    info_spine: dict[str, Any] = {}
    if args.fcpxml:
        if not args.transcricao:
            parser.error("--fcpxml exige --transcricao (palavras da gravacao de origem).")
        info_spine = ler_spine_fcpxml(args.fcpxml, midia_ref=args.midia_ref)
        palavras_fonte = tn.carregar_palavras(args.transcricao)
        palavras_vivas = projetar_palavras_no_vivo(info_spine["trechos"], palavras_fonte)
        duracao_viva = info_spine["duracao_viva_s"]
    elif args.srt:
        palavras_vivas = tn.carregar_palavras(args.srt)
        duracao_viva = max((w["f"] for w in palavras_vivas), default=0.0)
    else:
        parser.error("Informe --fcpxml + --transcricao OU --srt da timeline viva.")

    projetado = projetar_manifesto(manifesto, palavras_vivas, duracao_viva, limiar=args.limiar)
    if info_spine:
        projetado["timeline_viva"] = {
            "fcpxml": str(args.fcpxml),
            "gaps": info_spine["gaps"],
            "conectados_existentes": info_spine["conectados_existentes"],
            "fontes_na_spine": info_spine["fontes_na_spine"],
            "ref_transcricao": info_spine["ref_transcricao"],
        }

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(projetado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.tabela:
        args.tabela.parent.mkdir(parents=True, exist_ok=True)
        args.tabela.write_text(gerar_tabela_md(projetado), encoding="utf-8")

    resumo: dict[str, Any] = {
        "duracao_viva_s": projetado["duracao_viva_s"],
        "palavras_projetadas": len(palavras_vivas),
        "localizadas": len(projetado["cenas"]),
        "baixa_confianca": len(projetado["baixa_confianca"]),
        "nao_encontradas": len(projetado["nao_encontradas"]),
        "suspeita_divergencia_tc_ou_fonte": projetado["suspeita_divergencia_tc_ou_fonte"],
        "saida": str(args.saida),
    }
    if args.tabela:
        resumo["tabela"] = str(args.tabela)
    if info_spine:
        resumo["gaps"] = info_spine["gaps"]
        resumo["conectados_existentes"] = info_spine["conectados_existentes"]

    if projetado["suspeita_divergencia_tc_ou_fonte"] and not args.permitir_nao_encontradas:
        resumo["erro"] = (
            "maioria das ancoras nao encontrada na timeline viva — confira se o FCPXML "
            "e a transcricao pertencem a mesma fonte/timecode (ou passe --midia-ref / --permitir-nao-encontradas)."
        )
        print(json.dumps(resumo, ensure_ascii=False, indent=2))
        return 1

    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
