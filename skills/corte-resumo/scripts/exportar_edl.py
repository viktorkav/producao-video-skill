#!/usr/bin/env python3
"""Exporta plano.json para timeline editavel em FCPXML 1.9 e EDL (CMX 3600).

Compativel com DaVinci Resolve, Premiere Pro, Final Cut Pro e editores que
importam FCPXML/EDL, mantendo a midia original intocada (zero re-encode) e
levando marcadores de funcao (GANCHO, CONTEXTO, PROVA, CONCLUSAO) e destaques.

Uso:
  python3 exportar_edl.py work/plano.json --midia fonte.mp4 --saida entrega
"""
from __future__ import annotations

import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path
from typing import Any
from urllib.parse import quote


def ffprobe_meta(midia: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_streams",
        "-show_format",
        "-of",
        "json",
        str(midia),
    ]
    data = json.loads(subprocess.check_output(cmd, text=True))
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fps_str = v.get("r_frame_rate") or v.get("avg_frame_rate") or "30/1"
    fps = Fraction(fps_str)
    if fps <= 0 or fps > 240:
        fps = Fraction(30, 1)
    return {
        "fps": fps,
        "width": int(v.get("width", 1920)),
        "height": int(v.get("height", 1080)),
        "duration": float(data.get("format", {}).get("duration", 0.0)),
        "audio_channels": int(a.get("channels", 2)),
        "audio_rate": int(a.get("sample_rate", 48000)),
    }


def _smpte(seg: float, fps_int: int) -> str:
    total_frames = max(0, int(round(seg * fps_int)))
    f = total_frames % fps_int
    total_s = total_frames // fps_int
    s = total_s % 60
    m = (total_s // 60) % 60
    h = total_s // 3600
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def _fcpxml_time(quadros: int, fps: Fraction) -> str:
    # FCPXML usa fracao racional em segundos: quadros / fps = (quadros * fps.denominator) / fps.numerator
    num = quadros * fps.denominator
    den = fps.numerator
    frac = Fraction(num, den)
    return f"{frac.numerator}/{frac.denominator}s"


def gerar_edl(plano: dict[str, Any], midia: Path, meta: dict[str, Any]) -> str:
    slug = plano.get("slug", "corte")
    fps_int = max(1, int(round(float(meta["fps"]))))
    clip_nome = midia.name
    linhas = [f"TITLE: {slug}", "FCM: NON-DROP FRAME", ""]

    # Agrupa destaques por trecho_id para comentarios LOC
    destaques_por_trecho: dict[str, list[dict[str, Any]]] = {}
    for d in plano.get("destaques", []):
        destaques_por_trecho.setdefault(str(d.get("trecho_id", "")), []).append(d)

    rec_cursor = 3600.0  # 01:00:00:00 padrao NLE
    for idx, tr in enumerate(plano.get("trechos", []), start=1):
        ini = float(tr["inicio"])
        fim = float(tr["fim"])
        dur = max(0.0, fim - ini)
        src_in = _smpte(ini, fps_int)
        src_out = _smpte(fim, fps_int)
        rec_in = _smpte(rec_cursor, fps_int)
        rec_out = _smpte(rec_cursor + dur, fps_int)

        linhas.append(f"{idx:03d}  AX       AA/V  C        {src_in} {src_out} {rec_in} {rec_out}")
        linhas.append(f"* FROM CLIP NAME: {clip_nome}")
        func = tr.get("funcao", "TRECHO")
        titulo = tr.get("titulo", tr.get("id", f"T{idx:02d}"))
        linhas.append(f"* COMMENT: [{func}] {titulo}")

        for d in destaques_por_trecho.get(str(tr.get("id", "")), []):
            dt = float(d.get("fonte_s", ini))
            if ini <= dt <= fim:
                loc_tc = _smpte(rec_cursor + (dt - ini), fps_int)
                linhas.append(
                    f"* LOC: {loc_tc} YELLOW DESTAQUE [{d.get('tipo', 'visual')}]: "
                    f"{d.get('texto', '')} ({d.get('motivo', '')})"
                )

        linhas.append("")
        rec_cursor += dur

    return "\n".join(linhas)


def gerar_fcpxml(plano: dict[str, Any], midia: Path, meta: dict[str, Any]) -> str:
    slug = plano.get("slug", "corte")
    fps: Fraction = meta["fps"]
    fps_f = float(fps)
    dur_fonte_q = max(1, int(round(meta["duration"] * fps_f)))
    frame_dur = _fcpxml_time(1, fps)
    uri = "file://" + quote(str(midia.resolve()))

    fcpxml = ET.Element("fcpxml", version="1.9")
    resources = ET.SubElement(fcpxml, "resources")
    ET.SubElement(
        resources,
        "format",
        id="r1",
        name=f"FFVideoFormat{meta['height']}p{int(round(fps_f))}",
        frameDuration=frame_dur,
        width=str(meta["width"]),
        height=str(meta["height"]),
    )
    asset = ET.SubElement(
        resources,
        "asset",
        id="r2",
        name=midia.stem,
        start="0/1s",
        duration=_fcpxml_time(dur_fonte_q, fps),
        hasVideo="1",
        hasAudio="1",
        audioSources="1",
        audioChannels=str(meta["audio_channels"]),
        audioRate=str(meta["audio_rate"]),
        format="r1",
    )
    ET.SubElement(asset, "media-rep", kind="original-media", src=uri)

    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name="Corte Resumo")
    project = ET.SubElement(event, "project", name=f"Corte - {slug}")

    trechos = plano.get("trechos", [])
    total_q = sum(max(1, int(round((float(t["fim"]) - float(t["inicio"])) * fps_f))) for t in trechos)

    sequence = ET.SubElement(
        project,
        "sequence",
        format="r1",
        duration=_fcpxml_time(total_q, fps),
        tcStart="3600/1s",
        tcFormat="NDF",
        audioLayout="stereo",
        audioRate="48k",
    )
    spine = ET.SubElement(sequence, "spine")

    destaques_por_trecho: dict[str, list[dict[str, Any]]] = {}
    for d in plano.get("destaques", []):
        destaques_por_trecho.setdefault(str(d.get("trecho_id", "")), []).append(d)

    offset_q = 0
    for idx, tr in enumerate(trechos, start=1):
        ini = float(tr["inicio"])
        fim = float(tr["fim"])
        start_q = max(0, int(round(ini * fps_f)))
        dur_q = max(1, int(round((fim - ini) * fps_f)))
        func = tr.get("funcao", "TRECHO")
        titulo = tr.get("titulo", tr.get("id", f"T{idx:02d}"))

        clip = ET.SubElement(
            spine,
            "asset-clip",
            ref="r2",
            name=f"[{func}] {titulo}",
            offset=_fcpxml_time(offset_q, fps),
            start=_fcpxml_time(start_q, fps),
            duration=_fcpxml_time(dur_q, fps),
            format="r1",
            tcFormat="NDF",
        )
        # Marcador no inicio do trecho com funcao editorial
        ET.SubElement(
            clip,
            "marker",
            start=_fcpxml_time(start_q, fps),
            duration=frame_dur,
            value=f"[{func}] {titulo}",
            note=str(tr.get("fala", ""))[:200],
        )
        # Marcadores de destaque/B-roll dentro do trecho
        for d in destaques_por_trecho.get(str(tr.get("id", "")), []):
            dt = float(d.get("fonte_s", ini))
            if ini <= dt <= fim:
                ET.SubElement(
                    clip,
                    "marker",
                    start=_fcpxml_time(int(round(dt * fps_f)), fps),
                    duration=frame_dur,
                    value=f"DESTAQUE ({d.get('tipo', 'visual')}): {d.get('texto', '')}",
                    note=str(d.get("motivo", "")),
                )
        offset_q += dur_q

    ET.indent(fcpxml, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + ET.tostring(fcpxml, encoding="unicode") + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Exporta plano.json para FCPXML 1.9 e EDL (CMX 3600).")
    parser.add_argument("plano", type=Path, help="Caminho do plano.json")
    parser.add_argument("--midia", type=Path, required=True, help="Video de origem")
    parser.add_argument("--saida", type=Path, required=True, help="Pasta de entrega")
    args = parser.parse_args()

    plano = json.loads(args.plano.read_text(encoding="utf-8"))
    meta = ffprobe_meta(args.midia)
    slug = plano.get("slug") or "corte"

    args.saida.mkdir(parents=True, exist_ok=True)
    edl_path = args.saida / f"{slug}.edl"
    fcpxml_path = args.saida / f"{slug}.fcpxml"

    edl_path.write_text(gerar_edl(plano, args.midia, meta), encoding="utf-8")
    fcpxml_path.write_text(gerar_fcpxml(plano, args.midia, meta), encoding="utf-8")

    print(
        json.dumps(
            {
                "edl": str(edl_path),
                "fcpxml": str(fcpxml_path),
                "fps": str(meta["fps"]),
                "trechos": len(plano.get("trechos", [])),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
