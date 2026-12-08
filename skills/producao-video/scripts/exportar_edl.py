#!/usr/bin/env python3
"""Exporta plano.json (+ apoios/animacoes opcionais) para FCPXML 1.9 valido e EDL (CMX 3600).

Correcoes garantidas:
- Ordem DTD FCPXML 1.9: clipes conectados (`asset-clip lane=...`) sempre vem
  ANTES de `<marker>` dentro do clipe pai da spine.
- Falha explicita (exit 1) se algum arquivo de apoio listado em `--apoios` nao
  existir no disco (use `--ignorar-ausentes` para seguir mesmo assim).
- Contagem de quadros exata na taxa real (`29.97` usa SMPTE Drop-Frame no EDL
  para evitar deriva de ~3.6 s/hora; `23.976` conta quadros pela taxa real).

Uso:
  python3 exportar_edl.py work/plano.json --midia fonte.mp4 --saida entrega
                          [--apoios work/plano-apoios.json] [--ignorar-ausentes]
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
        "has_audio": bool(a),
    }


def _eh_drop_frame_2997(fps: Fraction) -> bool:
    return abs(float(fps) - (30000.0 / 1001.0)) < 0.005


def smpte_de_quadros(total_frames: int, fps: Fraction) -> str:
    """Formata contagem exata de quadros em SMPTE (Drop-Frame para 29.97, NDF nos demais)."""
    total_frames = max(0, total_frames)
    nominal = max(1, int(round(float(fps))))

    if _eh_drop_frame_2997(fps):
        # SMPTE 29.97 Drop-Frame: 17982 quadros por bloco de 10 minutos; 1798 nos minutos 1..9
        d, m = divmod(total_frames, 17982)
        if m >= 2:
            drop_frames = 18 * d + 2 * ((m - 2) // 1798)
        else:
            drop_frames = 18 * d
        adj = total_frames + drop_frames
        f = adj % 30
        total_s = adj // 30
        s = total_s % 60
        mi = (total_s // 60) % 60
        h = total_s // 3600
        return f"{h:02d}:{mi:02d}:{s:02d};{f:02d}"

    f = total_frames % nominal
    total_s = total_frames // nominal
    s = total_s % 60
    mi = (total_s // 60) % 60
    h = total_s // 3600
    return f"{h:02d}:{mi:02d}:{s:02d}:{f:02d}"


def smpte_de_segundos(seg: float, fps: Fraction) -> str:
    quadros = max(0, int(round(seg * float(fps))))
    return smpte_de_quadros(quadros, fps)


def _fcpxml_time(quadros: int, fps: Fraction) -> str:
    frac = Fraction(quadros * fps.denominator, fps.numerator)
    return f"{frac.numerator}/{frac.denominator}s"


def _carregar_apoios(apoios_path: Path | None) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    if not apoios_path:
        return [], []
    if not apoios_path.exists():
        raise FileNotFoundError(f"Arquivo de apoios nao encontrado: {apoios_path}")
    dados = json.loads(apoios_path.read_text(encoding="utf-8"))
    lista = dados.get("cenas") or dados.get("apoios") or []
    base = apoios_path.parent
    validos: list[dict[str, Any]] = []
    ausentes: list[dict[str, str]] = []
    for item in lista:
        copia = dict(item)
        arq = copia.get("arquivo")
        if not arq:
            ausentes.append({"id": str(copia.get("id", "?")), "arquivo": "(campo arquivo vazio)"})
            continue
        p = Path(arq)
        if not p.is_absolute() and not p.exists():
            cand = base / p
            if cand.exists():
                p = cand
        if not p.is_file():
            ausentes.append({"id": str(copia.get("id", "?")), "arquivo": str(arq)})
            continue
        copia["_path"] = p
        validos.append(copia)
    return validos, ausentes


def gerar_edl(plano: dict[str, Any], midia: Path, meta: dict[str, Any], apoios: list[dict[str, Any]]) -> str:
    slug = plano.get("slug", "corte")
    fps: Fraction = meta["fps"]
    fps_f = float(fps)
    df = _eh_drop_frame_2997(fps)
    clip_nome = midia.name
    linhas = [
        f"TITLE: {slug}",
        "FCM: DROP FRAME" if df else "FCM: NON-DROP FRAME",
        "",
    ]

    destaques_por_trecho: dict[str, list[dict[str, Any]]] = {}
    for d in plano.get("destaques", []):
        destaques_por_trecho.setdefault(str(d.get("trecho_id", "")), []).append(d)

    # 01:00:00:00 (ou 01:00:00;00 em DF): 107892 quadros em 29.97 DF, 3600*nominal em NDF
    rec_q = 107892 if df else 3600 * max(1, int(round(fps_f)))

    for idx, tr in enumerate(plano.get("trechos", []), start=1):
        ini = float(tr["inicio"])
        fim = float(tr["fim"])
        src_in_q = max(0, int(round(ini * fps_f)))
        src_out_q = max(src_in_q + 1, int(round(fim * fps_f)))
        dur_q = src_out_q - src_in_q

        src_in = smpte_de_quadros(src_in_q, fps)
        src_out = smpte_de_quadros(src_out_q, fps)
        rec_in = smpte_de_quadros(rec_q, fps)
        rec_out = smpte_de_quadros(rec_q + dur_q, fps)

        linhas.append(f"{idx:03d}  AX       AA/V  C        {src_in} {src_out} {rec_in} {rec_out}")
        linhas.append(f"* FROM CLIP NAME: {clip_nome}")
        func = tr.get("funcao", "TRECHO")
        titulo = tr.get("titulo", tr.get("id", f"T{idx:02d}"))
        linhas.append(f"* COMMENT: [{func}] {titulo}")

        for d in destaques_por_trecho.get(str(tr.get("id", "")), []):
            dt = float(d.get("fonte_s", ini))
            if ini <= dt <= fim:
                delta_q = max(0, int(round((dt - ini) * fps_f)))
                loc_tc = smpte_de_quadros(rec_q + delta_q, fps)
                linhas.append(
                    f"* LOC: {loc_tc} YELLOW DESTAQUE [{d.get('tipo', 'visual')}]: "
                    f"{d.get('texto', '')} ({d.get('motivo', '')})"
                )

        linhas.append("")
        rec_q += dur_q

    if apoios:
        linhas.append("* --- APOIOS / ANIMACOES (referencia; para faixas automaticas importe o .fcpxml) ---")
        base_q = 107892 if df else 3600 * max(1, int(round(fps_f)))
        for ap in apoios:
            ap_in_q = base_q + max(0, int(round(float(ap["inicio"]) * fps_f)))
            ap_out_q = base_q + max(0, int(round(float(ap["fim"]) * fps_f)))
            tipo = ap.get("tipo", "tela-cheia")
            arq = ap.get("arquivo", "(sem arquivo)")
            linhas.append(
                f"* APOIO {ap.get('id', '?')} [{tipo}] "
                f"{smpte_de_quadros(ap_in_q, fps)}-{smpte_de_quadros(ap_out_q, fps)} -> {arq}"
            )
        linhas.append("")

    return "\n".join(linhas)


def gerar_fcpxml(plano: dict[str, Any], midia: Path, meta: dict[str, Any], apoios: list[dict[str, Any]]) -> str:
    slug = plano.get("slug", "corte")
    fps: Fraction = meta["fps"]
    fps_f = float(fps)
    df = _eh_drop_frame_2997(fps)
    tc_fmt = "DF" if df else "NDF"
    dur_fonte_q = max(1, int(round(meta["duration"] * fps_f)))
    frame_dur = _fcpxml_time(1, fps)
    uri = "file://" + quote(str(midia.resolve()))

    fcpxml = ET.Element("fcpxml", version="1.9")
    resources = ET.SubElement(fcpxml, "resources")
    ET.SubElement(
        resources,
        "format",
        id="r1",
        name=f"FFVideoFormat{meta['height']}p{round(fps_f, 2):g}",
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
        hasAudio="1" if meta["has_audio"] else "0",
        audioSources="1" if meta["has_audio"] else "0",
        audioChannels=str(meta["audio_channels"]),
        audioRate=str(meta["audio_rate"]),
        format="r1",
    )
    ET.SubElement(asset, "media-rep", kind="original-media", src=uri)

    apoio_refs: dict[str, str] = {}
    prox_id = 3
    for ap in apoios:
        p: Path = ap["_path"]
        chave = str(p.resolve())
        if chave in apoio_refs:
            continue
        rid = f"r{prox_id}"
        prox_id += 1
        apoio_refs[chave] = rid
        ap_meta = ffprobe_meta(p)
        ap_dur_q = max(1, int(round(ap_meta["duration"] * fps_f)))
        ap_el = ET.SubElement(
            resources,
            "asset",
            id=rid,
            name=p.stem,
            start="0/1s",
            duration=_fcpxml_time(ap_dur_q, fps),
            hasVideo="1",
            hasAudio="1" if ap_meta["has_audio"] else "0",
            format="r1",
        )
        ET.SubElement(ap_el, "media-rep", kind="original-media", src="file://" + quote(chave))

    library = ET.SubElement(fcpxml, "library")
    event = ET.SubElement(library, "event", name="Producao de Video")
    project = ET.SubElement(event, "project", name=f"Timeline - {slug}")

    trechos = plano.get("trechos", [])
    total_q = sum(max(1, int(round((float(t["fim"]) - float(t["inicio"])) * fps_f))) for t in trechos)

    sequence = ET.SubElement(
        project,
        "sequence",
        format="r1",
        duration=_fcpxml_time(total_q, fps),
        tcStart="3600/1s",
        tcFormat=tc_fmt,
        audioLayout="stereo",
        audioRate="48k",
    )
    spine = ET.SubElement(sequence, "spine")

    destaques_por_trecho: dict[str, list[dict[str, Any]]] = {}
    for d in plano.get("destaques", []):
        destaques_por_trecho.setdefault(str(d.get("trecho_id", "")), []).append(d)

    # 1) Cria todos os clipes da spine (V1), adiando <marker> para DEPOIS dos clipes conectados (exigencia DTD 1.9)
    clips_info: list[tuple[ET.Element, int, int, int, list[dict[str, str]]]] = []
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
            tcFormat=tc_fmt,
        )
        marcadores: list[dict[str, str]] = [
            {
                "start": _fcpxml_time(start_q, fps),
                "duration": frame_dur,
                "value": f"[{func}] {titulo}",
                "note": str(tr.get("fala", ""))[:200],
            }
        ]
        for d in destaques_por_trecho.get(str(tr.get("id", "")), []):
            dt = float(d.get("fonte_s", ini))
            if ini <= dt <= fim:
                marcadores.append(
                    {
                        "start": _fcpxml_time(int(round(dt * fps_f)), fps),
                        "duration": frame_dur,
                        "value": f"DESTAQUE ({d.get('tipo', 'visual')}): {d.get('texto', '')}",
                        "note": str(d.get("motivo", "")),
                    }
                )
        clips_info.append((clip, offset_q, offset_q + dur_q, start_q, marcadores))
        offset_q += dur_q

    # 2) Conecta os apoios/animacoes (lane 2 = telas cheias, lane 3 = overlays) ANTES dos marcadores
    for ap in apoios:
        p: Path = ap["_path"]
        rid = apoio_refs[str(p.resolve())]
        if not clips_info:
            continue
        ap_ini_q = max(0, int(round(float(ap["inicio"]) * fps_f)))
        ap_dur_q = max(1, int(round((float(ap["fim"]) - float(ap["inicio"])) * fps_f)))
        lane = "3" if str(ap.get("tipo", "")).lower() == "overlay" else "2"

        alvo_clip, c_off, _, c_start, _ = next(
            (ci for ci in clips_info if ci[1] <= ap_ini_q < ci[2]),
            clips_info[-1],
        )
        rel_offset_q = c_start + (ap_ini_q - c_off)
        ET.SubElement(
            alvo_clip,
            "asset-clip",
            ref=rid,
            lane=lane,
            name=f"[{ap.get('tipo', 'apoio').upper()}] {ap.get('id', p.stem)}",
            offset=_fcpxml_time(rel_offset_q, fps),
            start="0/1s",
            duration=_fcpxml_time(ap_dur_q, fps),
            format="r1",
            tcFormat=tc_fmt,
        )

    # 3) Agora adiciona os <marker> ao final de cada clipe (ordem valida pelo FCPXML 1.9 DTD)
    for clip, _, _, _, marcadores in clips_info:
        for mk in marcadores:
            ET.SubElement(clip, "marker", **mk)

    ET.indent(fcpxml, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n' + ET.tostring(fcpxml, encoding="unicode") + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Exporta plano.json (+ apoios opcionais) para FCPXML 1.9 e EDL.")
    parser.add_argument("plano", type=Path, help="Caminho do plano.json")
    parser.add_argument("--midia", type=Path, required=True, help="Video de origem (A-roll)")
    parser.add_argument("--apoios", type=Path, default=None, help="JSON opcional de cenas/apoios (Modo 2/3)")
    parser.add_argument(
        "--ignorar-ausentes",
        action="store_true",
        help="Permite exportar mesmo quando algum arquivo de apoio nao existe no disco",
    )
    parser.add_argument("--saida", type=Path, required=True, help="Pasta de entrega")
    args = parser.parse_args()

    plano = json.loads(args.plano.read_text(encoding="utf-8"))
    apoios, ausentes = _carregar_apoios(args.apoios)
    meta = ffprobe_meta(args.midia)
    slug = plano.get("slug") or "corte"

    if ausentes and not args.ignorar_ausentes:
        print(
            json.dumps(
                {
                    "erro": "apoios_ausentes",
                    "mensagem": "Arquivos de apoio ausentes no disco; corrija os caminhos ou passe --ignorar-ausentes.",
                    "apoios_ausentes": ausentes,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    args.saida.mkdir(parents=True, exist_ok=True)
    edl_path = args.saida / f"{slug}.edl"
    fcpxml_path = args.saida / f"{slug}.fcpxml"

    edl_path.write_text(gerar_edl(plano, args.midia, meta, apoios), encoding="utf-8")
    fcpxml_path.write_text(gerar_fcpxml(plano, args.midia, meta, apoios), encoding="utf-8")

    print(
        json.dumps(
            {
                "edl": str(edl_path),
                "fcpxml": str(fcpxml_path),
                "fps": str(meta["fps"]),
                "drop_frame_edl": _eh_drop_frame_2997(meta["fps"]),
                "trechos": len(plano.get("trechos", [])),
                "apoios_conectados": len(apoios),
                "apoios_ausentes": ausentes,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
