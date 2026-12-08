#!/usr/bin/env python3
"""Extrai quadros criticos do video, detecta quadros pretos, checa alfa e monta folha-qa.png.

Usa apenas Python 3 padrao + `ffmpeg`/`ffprobe`.

Uso:
  python3 qa_quadros.py entrega/corte.mp4 --saida work/qa
                        [--plano work/plano.json] [--zonas] [--exigir-alfa]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any


def ffprobe_video(mp4: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate,pix_fmt:format=duration",
        "-of",
        "json",
        str(mp4),
    ]
    data = json.loads(subprocess.check_output(cmd, text=True))
    s = (data.get("streams") or [{}])[0]
    pix_fmt = str(s.get("pix_fmt") or "")
    tem_alfa = bool(re.match(r"^(yuva|rgba|argb|abgr|bgra|gbrap|ya\d)", pix_fmt))
    return {
        "width": int(s.get("width", 1920)),
        "height": int(s.get("height", 1080)),
        "fps": s.get("r_frame_rate", "30/1"),
        "pix_fmt": pix_fmt,
        "tem_alfa": tem_alfa,
        "duration": float(data.get("format", {}).get("duration", 0.0)),
    }


def detectar_pretos(mp4: Path) -> list[dict[str, float]]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(mp4),
        "-vf",
        "blackdetect=d=0.08:pix_th=0.10",
        "-an",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    achados: list[dict[str, float]] = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", res.stderr):
        achados.append(
            {
                "inicio_s": round(float(m.group(1)), 3),
                "fim_s": round(float(m.group(2)), 3),
                "duracao_s": round(float(m.group(3)), 3),
            }
        )
    return achados


def calcular_instantes(duracao: float, plano: dict[str, Any] | None) -> list[tuple[float, str]]:
    brutos: list[tuple[float, str]] = [(min(0.5, max(0.05, duracao * 0.1)), "inicio")]

    if plano and plano.get("trechos"):
        cursor = 0.0
        trechos = plano["trechos"]
        destaques = plano.get("destaques", [])
        for idx, tr in enumerate(trechos):
            ini = float(tr["inicio"])
            fim = float(tr["fim"])
            dur = max(0.0, fim - ini)
            if idx > 0:
                brutos.append((max(0.05, cursor - 0.25), f"pre-emenda-{idx}"))
                brutos.append((min(duracao - 0.05, cursor + 0.25), f"pos-emenda-{idx}"))
            for d in destaques:
                if str(d.get("trecho_id", "")) == str(tr.get("id", "")):
                    dt = float(d.get("fonte_s", ini))
                    if ini <= dt <= fim:
                        meio = cursor + (dt - ini) + float(d.get("duracao_s", 2.0)) / 2.0
                        brutos.append((meio, f"destaque-{d.get('tipo', 'visual')}"))
            cursor += dur
    else:
        for k in range(1, 5):
            brutos.append((duracao * k / 5.0, f"amostra-{k}"))

    brutos.append((max(0.05, duracao - 0.5), "fim"))

    ordenados = sorted(
        [(round(max(0.05, min(max(0.05, duracao - 0.05), t)), 2), mot) for t, mot in brutos],
        key=lambda x: x[0],
    )
    unicos: list[tuple[float, str]] = []
    for t, mot in ordenados:
        if not unicos or abs(t - unicos[-1][0]) >= 0.35:
            unicos.append((t, mot))
    return unicos[:18]


def extrair_qa(
    mp4: Path,
    saida: Path,
    plano: dict[str, Any] | None = None,
    zonas: bool = False,
    exigir_alfa: bool = False,
) -> dict[str, Any]:
    meta = ffprobe_video(mp4)
    duracao = meta["duration"]
    vertical = meta["height"] > meta["width"]
    saida.mkdir(parents=True, exist_ok=True)

    instantes = calcular_instantes(duracao, plano)
    largura_thumb = 360 if vertical else 480

    vf_base = f"scale={largura_thumb}:-2"
    if vertical and zonas:
        vf_base += (
            ",drawbox=x=0:y=0:w=iw:h=ih*0.12:color=red@0.22:t=fill"
            ",drawbox=x=0:y=ih*0.78:w=iw:h=ih*0.22:color=red@0.22:t=fill"
            ",drawbox=x=iw*0.87:y=ih*0.35:w=iw*0.13:h=ih*0.43:color=yellow@0.22:t=fill"
        )

    quadros: list[dict[str, Any]] = []
    for idx, (t, motivo) in enumerate(instantes, start=1):
        img = saida / f"q-{idx:02d}-{t:06.2f}s.png"
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{t:.3f}",
                "-i",
                str(mp4),
                "-frames:v",
                "1",
                "-vf",
                vf_base,
                str(img),
            ],
            check=True,
        )
        quadros.append({"arquivo": str(img), "tempo_s": t, "motivo": motivo})

    folha = saida / "folha-qa.png"
    if quadros:
        cols = min(4 if vertical else 3, len(quadros))
        rows = math.ceil(len(quadros) / cols)
        lista_txt = saida / "_frames.txt"
        lista_txt.write_text(
            "\n".join(f"file '{Path(q['arquivo']).resolve()}'" for q in quadros) + "\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lista_txt),
                "-vf",
                f"tile={cols}x{rows}:padding=6:color=black",
                "-frames:v",
                "1",
                str(folha),
            ],
            check=True,
        )
        lista_txt.unlink(missing_ok=True)

    pretos = [] if exigir_alfa else detectar_pretos(mp4)
    alfa_ok = (not exigir_alfa) or meta["tem_alfa"]
    resumo = {
        "arquivo": str(mp4),
        "dimensoes": f"{meta['width']}x{meta['height']}",
        "pix_fmt": meta["pix_fmt"],
        "tem_alfa": meta["tem_alfa"],
        "alfa_ok": alfa_ok,
        "vertical": vertical,
        "duracao_s": round(duracao, 2),
        "zonas_desenhadas": bool(vertical and zonas),
        "quadros_pretos": pretos,
        "folha_qa": str(folha) if quadros else None,
        "quadros": quadros,
    }
    (saida / "qa-resumo.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return resumo


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera folha-qa.png, detecta pretos e checa canal alfa.")
    parser.add_argument("mp4", type=Path, help="Video ou overlay para conferencia")
    parser.add_argument("--plano", type=Path, default=None, help="plano.json opcional para mirar emendas e destaques")
    parser.add_argument("--saida", type=Path, required=True, help="Pasta de saida do QA")
    parser.add_argument("--zonas", action="store_true", help="Desenha zonas seguras de Reels/Shorts/TikTok em videos 9:16")
    parser.add_argument("--exigir-alfa", action="store_true", help="Reprova se o arquivo nao tiver canal alfa (overlays)")
    args = parser.parse_args()

    plano = json.loads(args.plano.read_text(encoding="utf-8")) if args.plano and args.plano.exists() else None
    resumo = extrair_qa(args.mp4, args.saida, plano=plano, zonas=args.zonas, exigir_alfa=args.exigir_alfa)
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    falhou = bool(resumo["quadros_pretos"]) or (not resumo["alfa_ok"])
    return 1 if falhou else 0


if __name__ == "__main__":
    raise SystemExit(main())
