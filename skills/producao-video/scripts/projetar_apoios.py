#!/usr/bin/env python3
"""Projeta apoios/animacoes (manifesto-apoios.json) sobre a timeline viva pela fala_ancora (Modo 3).

Le a timeline atual ajustada pelo criador a partir de:
  1) Um FCPXML exportado do editor (`--fcpxml`) + transcricao da fonte (`--transcricao`),
     projetando cada palavra falada no relogio da timeline viva e gravando opcionalmente
     um `plano-vivo.json` com todos os cortes/trims manuais preservados; OU
  2) Uma legenda `.srt` exportada diretamente da timeline viva (`--srt`).

Em seguida localiza cada `fala_ancora` do manifesto na fala viva, calcula `inicio`/`fim`
exatos na timeline atual e separa:
- `cenas`: apoios localizados com confianca >= `--limiar` (padrao: 0.70)
- `baixa_confianca`: ocorrencias duvidosas para revisao humana
- `nao_encontrados`: apoios cuja fala foi cortada pelo criador (marcados como nao usados)

Uso:
  python3 projetar_apoios.py --manifesto entrega/manifesto-apoios.json
                             (--fcpxml editor.fcpxml --transcricao kit/transcricao.json | --srt vivo.srt)
                             --saida work/plano-apoios.json [--plano-vivo work/plano-vivo.json]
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


def ler_spine_fcpxml(fcpxml_path: Path) -> tuple[list[dict[str, Any]], float]:
    """Extrai os trechos da spine principal (V1) de um FCPXML preservando trims/cortes manuais."""
    root = ET.fromstring(fcpxml_path.read_text(encoding="utf-8"))
    spine = root.find(".//sequence/spine")
    if spine is None:
        raise ValueError(f"FCPXML sem <sequence><spine>: {fcpxml_path}")

    trechos: list[dict[str, Any]] = []
    cursor = 0.0
    idx = 0
    for child in list(spine):
        tag = child.tag.split("}")[-1]
        dur = _parse_fcpxml_s(child.attrib.get("duration"))
        if tag in ("asset-clip", "clip", "mc-clip", "ref-clip") and dur > 0:
            idx += 1
            start = _parse_fcpxml_s(child.attrib.get("start"))
            trechos.append(
                {
                    "id": f"V{idx:02d}",
                    "funcao": "TRECHO",
                    "titulo": child.attrib.get("name", f"Clip {idx}"),
                    "inicio": round(start, 4),
                    "fim": round(start + dur, 4),
                    "timeline_inicio": round(cursor, 4),
                    "timeline_fim": round(cursor + dur, 4),
                }
            )
            cursor += dur
        elif tag == "gap" and dur > 0:
            cursor += dur
    return trechos, round(cursor, 4)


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
    """Encontra o trecho de `palavras_vivas` que melhor casa com `ancora`."""
    alvo_tokens = [_norm_tok(t) for t in ancora.split()]
    alvo_tokens = [t for t in alvo_tokens if t]
    if not alvo_tokens or not palavras_vivas:
        return None

    m = len(alvo_tokens)
    alvo_str = " ".join(alvo_tokens)
    n = len(norm_vivas)
    melhor: tuple[float, int, int] = (-1.0, 0, 0)

    # Busca janelas de tamanho m-1..m+2 sobre a timeline viva
    tamanhos = sorted({max(1, m - 1), m, min(n, m + 1)})
    for tam in tamanhos:
        if tam > n:
            continue
        for i in range(0, n - tam + 1):
            janela = [t for t in norm_vivas[i : i + tam] if t]
            if not janela:
                continue
            # Pre-filtro rapido por interseccao de tokens
            inter = len(set(alvo_tokens) & set(janela))
            if inter == 0:
                continue
            cand_str = " ".join(janela)
            seq_score = difflib.SequenceMatcher(None, alvo_str, cand_str).ratio()
            tok_score = inter / max(len(set(alvo_tokens)), len(set(janela)))
            score = 0.7 * seq_score + 0.3 * tok_score
            # Pequeno desempate cronologico a favor de ocorrencias >= apos_s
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

    cursor_cronologico = 0.0
    for c in cenas_in:
        ancora = str(c.get("fala_ancora") or "").strip()
        dur_orig = float(
            c.get("duracao")
            if c.get("duracao") is not None
            else max(0.5, float(c.get("fim", 0.0)) - float(c.get("inicio", 0.0)))
        )

        if not ancora:
            # Sem fala_ancora: mantem tempo declarado mas sinaliza
            copia = dict(c)
            copia["localizacao"] = {"modo": "tempo_fixo", "score": 1.0}
            localizadas.append(copia)
            continue

        achado = localizar_ancora(ancora, palavras_vivas, norm_vivas, apos_s=cursor_cronologico)
        if not achado or achado["score"] < 0.45:
            nao_encontradas.append(
                {
                    "id": c.get("id", "?"),
                    "fala_ancora": ancora,
                    "arquivo": c.get("arquivo"),
                    "motivo": "fala_ancora nao encontrada na timeline viva (possivel fala removida pelo criador)",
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

    return {
        "slug": manifesto.get("slug", "projeto"),
        "duracao_viva_s": round(duracao_viva, 3),
        "meta_cobertura_min": manifesto.get("meta_cobertura_min"),
        "meta_cobertura_max": manifesto.get("meta_cobertura_max"),
        "blocos_proibidos": manifesto.get("blocos_proibidos", []),
        "cenas": localizadas,
        "baixa_confianca": baixa_confianca,
        "nao_encontradas": nao_encontradas,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Projeta apoios/animacoes pela fala_ancora sobre a timeline viva (FCPXML ou SRT)."
    )
    parser.add_argument("--manifesto", type=Path, required=True, help="manifesto-apoios.json ou cenas.json")
    parser.add_argument("--fcpxml", type=Path, default=None, help="FCPXML exportado da timeline viva no editor")
    parser.add_argument("--transcricao", type=Path, default=None, help="transcricao.json da gravacao de origem (com --fcpxml)")
    parser.add_argument("--srt", type=Path, default=None, help="Alternativa: .srt exportado diretamente da timeline viva")
    parser.add_argument("--saida", type=Path, required=True, help="Caminho do plano-apoios.json projetado")
    parser.add_argument("--plano-vivo", type=Path, default=None, help="Grava plano-vivo.json com os cortes do --fcpxml")
    parser.add_argument("--limiar", type=float, default=0.70, help="Score minimo para casar fala_ancora (padrao: 0.70)")
    args = parser.parse_args()

    manifesto = json.loads(args.manifesto.read_text(encoding="utf-8"))

    trechos_vivos: list[dict[str, Any]] = []
    if args.fcpxml:
        if not args.transcricao:
            parser.error("--fcpxml exige --transcricao (palavras da gravacao de origem).")
        trechos_vivos, duracao_viva = ler_spine_fcpxml(args.fcpxml)
        palavras_fonte = tn.carregar_palavras(args.transcricao)
        palavras_vivas = projetar_palavras_no_vivo(trechos_vivos, palavras_fonte)
    elif args.srt:
        palavras_vivas = tn.carregar_palavras(args.srt)
        duracao_viva = max((w["f"] for w in palavras_vivas), default=0.0)
    else:
        parser.error("Informe --fcpxml + --transcricao OU --srt da timeline viva.")

    projetado = projetar_manifesto(manifesto, palavras_vivas, duracao_viva, limiar=args.limiar)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(projetado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.plano_vivo and trechos_vivos:
        plano_vivo = {
            "slug": manifesto.get("slug", "projeto"),
            "trechos": [
                {k: tr[k] for k in ("id", "funcao", "titulo", "inicio", "fim")}
                for tr in trechos_vivos
            ],
        }
        args.plano_vivo.parent.mkdir(parents=True, exist_ok=True)
        args.plano_vivo.write_text(json.dumps(plano_vivo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "duracao_viva_s": projetado["duracao_viva_s"],
                "localizadas": len(projetado["cenas"]),
                "baixa_confianca": len(projetado["baixa_confianca"]),
                "nao_encontradas": len(projetado["nao_encontradas"]),
                "saida": str(args.saida),
                "plano_vivo": str(args.plano_vivo) if (args.plano_vivo and trechos_vivos) else None,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
