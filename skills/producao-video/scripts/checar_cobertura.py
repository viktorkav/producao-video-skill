#!/usr/bin/env python3
"""Validador de ritmo, cobertura visual e vaos curtos para animacoes e B-roll (Modos 2 e 3).

Checa automaticamente:
- 1a tela cheia so depois de `abertura_min` segundos de rosto (padrao: 2.0 s)
- Vaos curtos de rosto entre duas telas cheias (`emenda_max < vao < vao_min`, padrao 0.25–5.0 s)
- Sobreposicao ou ordem invertida entre telas cheias
- Dois layouts/silhuetas iguais em cenas vizinhas (aviso de monotonia)
- Cena caindo em bloco proibido (patrocinio, CTA, encerramento)
- Percentual total de cobertura visual contra meta opcional

Usa apenas Python 3 padrao.

Uso:
  python3 checar_cobertura.py work/cenas.json --duracao 420 [--saida work/cobertura.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import perfil_cfg  # noqa: E402


def ler_defaults_perfil(perfil_path: Path | None) -> tuple[dict[str, float], str | None]:
    cfg, _, aviso = perfil_cfg.carregar_perfil(perfil_path)
    out: dict[str, float] = {}
    mapa = {
        "abertura_min_s": "abertura_min",
        "emenda_max_s": "emenda_max",
        "vao_min_s": "vao_min",
        "meta_cobertura_min": "meta_cobertura_min",
        "meta_cobertura_max": "meta_cobertura_max",
    }
    for src, dst in mapa.items():
        if src in cfg:
            out[dst] = float(cfg[src])
    return out, aviso


def intervalos_uniao(intervalos: list[tuple[float, float]]) -> float:
    if not intervalos:
        return 0.0
    ord_i = sorted(intervalos)
    total = 0.0
    cur_a, cur_b = ord_i[0]
    for a, b in ord_i[1:]:
        if a <= cur_b:
            cur_b = max(cur_b, b)
        else:
            total += max(0.0, cur_b - cur_a)
            cur_a, cur_b = a, b
    total += max(0.0, cur_b - cur_a)
    return total


def analisar_cobertura(
    dados: dict[str, Any],
    duracao_s: float,
    abertura_min: float = 2.0,
    emenda_max: float = 0.25,
    vao_min: float = 5.0,
) -> dict[str, Any]:
    cenas = list(dados.get("cenas") or dados.get("apoios") or [])
    proibidos = list(dados.get("blocos_proibidos") or [])

    erros: list[dict[str, Any]] = []
    avisos: list[dict[str, Any]] = []

    # Valida tempos basicos e blocos proibidos em todas as cenas
    for c in cenas:
        cid = c.get("id", "?")
        ini = float(c["inicio"])
        fim = float(c["fim"])
        if fim <= ini:
            erros.append({"regra": "intervalo_invalido", "cena": cid, "inicio": ini, "fim": fim})
        if duracao_s > 0 and fim > duracao_s + 0.1:
            erros.append({"regra": "fora_da_duracao", "cena": cid, "fim": fim, "duracao_s": duracao_s})
        for pb in proibidos:
            p0, p1 = float(pb["inicio"]), float(pb["fim"])
            if ini < p1 and fim > p0:
                erros.append(
                    {
                        "regra": "bloco_proibido",
                        "cena": cid,
                        "motivo": pb.get("motivo", "proibido"),
                        "sobreposicao": [round(max(ini, p0), 2), round(min(fim, p1), 2)],
                    }
                )

    # Checa telas cheias (ordem, abertura, sobreposicao e vaos curtos de rosto)
    cheias = [c for c in cenas if str(c.get("tipo", "tela-cheia")).lower() != "overlay"]
    cheias_ord = sorted(cheias, key=lambda c: (float(c["inicio"]), float(c["fim"])))

    if cheias_ord:
        primeira = cheias_ord[0]
        if float(primeira["inicio"]) < abertura_min:
            erros.append(
                {
                    "regra": "primeira_cheia_cedo",
                    "cena": primeira.get("id", "?"),
                    "inicio_s": round(float(primeira["inicio"]), 2),
                    "minimo_s": abertura_min,
                }
            )

    for prev, nxt in zip(cheias_ord, cheias_ord[1:]):
        p_fim = float(prev["fim"])
        n_ini = float(nxt["inicio"])
        vao = round(n_ini - p_fim, 3)
        if vao < -0.02:
            erros.append(
                {
                    "regra": "sobreposicao",
                    "cenas": [prev.get("id", "?"), nxt.get("id", "?")],
                    "sobreposicao_s": round(-vao, 3),
                }
            )
        elif emenda_max < vao < vao_min:
            erros.append(
                {
                    "regra": "vao_curto_rosto",
                    "cenas": [prev.get("id", "?"), nxt.get("id", "?")],
                    "vao_s": vao,
                    "regra_ritmo": f"emendar colado (<= {emenda_max}s) ou deixar >= {vao_min}s de rosto",
                }
            )

    # Checa repeticao de layout/silhueta em cenas vizinhas (todas as cenas ordenadas)
    todas_ord = sorted(cenas, key=lambda c: (float(c["inicio"]), float(c["fim"])))
    for prev, nxt in zip(todas_ord, todas_ord[1:]):
        l1 = str(prev.get("layout") or "").strip().casefold()
        l2 = str(nxt.get("layout") or "").strip().casefold()
        if l1 and l1 == l2:
            avisos.append(
                {
                    "regra": "layout_repetido",
                    "cenas": [prev.get("id", "?"), nxt.get("id", "?")],
                    "layout": l1,
                }
            )

    coberto_s = intervalos_uniao([(float(c["inicio"]), float(c["fim"])) for c in cheias_ord if float(c["fim"]) > float(c["inicio"])])
    cobertura_pct = round(coberto_s / duracao_s, 3) if duracao_s > 0 else 0.0

    meta_min = dados.get("meta_cobertura_min")
    meta_max = dados.get("meta_cobertura_max")
    if meta_min is not None and cobertura_pct < float(meta_min):
        avisos.append({"regra": "cobertura_abaixo_meta", "atual": cobertura_pct, "meta_min": float(meta_min)})
    if meta_max is not None and cobertura_pct > float(meta_max):
        avisos.append({"regra": "cobertura_acima_meta", "atual": cobertura_pct, "meta_max": float(meta_max)})

    return {
        "duracao_s": round(duracao_s, 2),
        "total_cenas": len(cenas),
        "total_telas_cheias": len(cheias_ord),
        "total_overlays": len(cenas) - len(cheias_ord),
        "tempo_coberto_s": round(coberto_s, 2),
        "cobertura_pct": cobertura_pct,
        "erros": erros,
        "avisos": avisos,
        "aprovado": len(erros) == 0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida ritmo, vaos curtos e cobertura de cenas/apoios.")
    parser.add_argument("cenas", type=Path, help="Caminho do cenas.json ou manifesto-apoios.json")
    parser.add_argument("--duracao", type=float, required=True, help="Duracao total da timeline em segundos")
    parser.add_argument("--perfil", type=Path, default=None, help="perfil.md opcional para carregar abertura-min e vao-min")
    parser.add_argument("--saida", type=Path, default=None, help="Arquivo JSON de relatorio")
    parser.add_argument("--abertura-min", type=float, default=None, help="Minimo de rosto antes da 1a cheia (padrao: perfil ou 2.0 s)")
    parser.add_argument("--emenda-max", type=float, default=None, help="Vao maximo para emenda colada (padrao: perfil ou 0.25 s)")
    parser.add_argument("--vao-min", type=float, default=None, help="Vao minimo de rosto entre cheias (padrao: perfil ou 5.0 s)")
    args = parser.parse_args()

    cfg, aviso_perfil = ler_defaults_perfil(args.perfil)
    abertura_min = args.abertura_min if args.abertura_min is not None else cfg.get("abertura_min", 2.0)
    emenda_max = args.emenda_max if args.emenda_max is not None else cfg.get("emenda_max", 0.25)
    vao_min = args.vao_min if args.vao_min is not None else cfg.get("vao_min", 5.0)

    dados = json.loads(args.cenas.read_text(encoding="utf-8"))
    if dados.get("meta_cobertura_min") is None and "meta_cobertura_min" in cfg:
        dados["meta_cobertura_min"] = cfg["meta_cobertura_min"]
    if dados.get("meta_cobertura_max") is None and "meta_cobertura_max" in cfg:
        dados["meta_cobertura_max"] = cfg["meta_cobertura_max"]

    rel = analisar_cobertura(
        dados,
        duracao_s=args.duracao,
        abertura_min=abertura_min,
        emenda_max=emenda_max,
        vao_min=vao_min,
    )
    if aviso_perfil:
        rel["aviso_perfil"] = aviso_perfil
    if args.saida:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(json.dumps(rel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(rel, ensure_ascii=False, indent=2))
    return 0 if rel["aprovado"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
