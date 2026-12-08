#!/usr/bin/env python3
"""Monta o corte em MP4 (com micro-fades e normalizacao LUFS) e gera legenda.srt inteligente.

Usa apenas Python 3 padrao + `ffmpeg`/`ffprobe`.

Uso:
  python3 montar.py work/plano.json --midia fonte.mp4 --saida entrega
                    [--transcricao kit/transcricao.json]
                    [--formato 16x9|9x16-crop|9x16-enquadrado] [--crop-x 0.5]
                    [--lufs -14] [--queimar-legenda] [--so-legenda]
                    [--encoder auto|software|videotoolbox|nvenc]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

PALAVRAS_FRACAS = set(
    "a as o os e em de da do das dos uma um uns umas com que pra para "
    "pelo pela pelos pelas por no na nos nas ou ao aos se mas nem".split()
)
PONTUACAO = ".,?!:;"


def run(cmd: list[str], capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, capture_output=capture, text=True)


def ffprobe_info(midia: Path) -> dict[str, Any]:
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
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    return {"video": v_stream, "audio": a_stream, "format": data.get("format", {})}


def tem_filtro(nome: str) -> bool:
    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-filters"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        return False
    return bool(re.search(rf"\s{re.escape(nome)}\s+[AVN|]+->[AVN|]+", out))


def detectar_encoder(preferido: str = "auto") -> list[str]:
    if preferido == "software":
        return ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]
    if preferido == "videotoolbox":
        return ["-c:v", "h264_videotoolbox", "-b:v", "10M", "-pix_fmt", "yuv420p"]
    if preferido == "nvenc":
        return ["-c:v", "h264_nvenc", "-cq", "20", "-preset", "p4", "-pix_fmt", "yuv420p"]

    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True, stderr=subprocess.DEVNULL)
    except Exception:
        out = ""
    if "h264_videotoolbox" in out and os.uname().sysname == "Darwin":
        return ["-c:v", "h264_videotoolbox", "-b:v", "10M", "-pix_fmt", "yuv420p"]
    if "h264_nvenc" in out:
        return ["-c:v", "h264_nvenc", "-cq", "20", "-preset", "p4", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]


def _parse_srt_tempo(tc: str) -> float:
    m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)", tc.strip())
    if not m:
        return 0.0
    h, mi, s, ms = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ms / 1000.0


def carregar_palavras(caminho: Path) -> list[dict[str, Any]]:
    """Carrega palavras com tempos (i, f, t) de JSON Whisper/generico ou SRT."""
    if caminho.suffix.lower() == ".srt":
        texto = caminho.read_text(encoding="utf-8", errors="replace")
        palavras: list[dict[str, Any]] = []
        blocos = re.split(r"\r?\n\r?\n+", texto.strip())
        for bloco in blocos:
            linhas = [ln.strip() for ln in bloco.splitlines() if ln.strip()]
            if len(linhas) < 2:
                continue
            m = re.search(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)", linhas[1] if "-->" in linhas[1] else linhas[0])
            if not m:
                continue
            ini = _parse_srt_tempo(m.group(1))
            fim = _parse_srt_tempo(m.group(2))
            corpo = " ".join(linhas[2:] if "-->" in linhas[1] else linhas[1:])
            tokens = corpo.split()
            if not tokens:
                continue
            passo = max(0.05, (fim - ini) / len(tokens))
            for k, tok in enumerate(tokens):
                palavras.append({"t": tok, "i": ini + k * passo, "f": ini + (k + 1) * passo})
        return palavras

    dados = json.loads(caminho.read_text(encoding="utf-8"))
    brutas: list[dict[str, Any]] = []
    if isinstance(dados, list):
        brutas = dados
    elif isinstance(dados, dict):
        if "palavras" in dados:
            brutas = dados["palavras"]
        elif "words" in dados:
            brutas = dados["words"]
        elif "segments" in dados:
            for seg in dados["segments"]:
                if seg.get("words"):
                    brutas.extend(seg["words"])
                elif seg.get("text"):
                    tokens = str(seg["text"]).strip().split()
                    if tokens:
                        ini = float(seg.get("start", 0.0))
                        fim = float(seg.get("end", ini + 0.5))
                        passo = max(0.05, (fim - ini) / len(tokens))
                        for k, tok in enumerate(tokens):
                            brutas.append({"word": tok, "start": ini + k * passo, "end": ini + (k + 1) * passo})

    normalizadas: list[dict[str, Any]] = []
    for w in brutas:
        t = str(w.get("t") or w.get("word") or w.get("text") or "").strip()
        if not t:
            continue
        i = float(w["i"] if "i" in w else w.get("start", 0.0))
        f = float(w["f"] if "f" in w else w.get("end", i + 0.1))
        normalizadas.append({"t": t, "i": i, "f": max(i + 0.02, f)})
    return normalizadas


def aplicar_correcoes(token: str, instante_fonte: float, correcoes: list[list[Any]]) -> str | None:
    tok = token.strip()
    nucleo = tok.rstrip(PONTUACAO)
    pont = tok[len(nucleo) :]
    for regra in correcoes:
        if len(regra) < 2:
            continue
        de, para = str(regra[0]), str(regra[1])
        if len(regra) >= 4:
            ini, fim = float(regra[2]), float(regra[3])
            if not (ini <= instante_fonte < fim):
                continue
        if tok == de:
            return para or None
        if nucleo == de:
            return (para + pont) if para else None
    return tok


def agrupar_frases(palavras: list[dict[str, Any]], max_chars: int = 42) -> list[list[dict[str, Any]]]:
    """Agrupa palavras em legendas curtas quebrando em pausa/pontuacao, evitando palavra fraca no fim."""
    grupos: list[list[dict[str, Any]]] = []
    inicio = 0
    n = len(palavras)
    while inicio < n:
        candidatos: list[tuple[int, int]] = []
        for fim in range(inicio + 1, min(n, inicio + 10) + 1):
            texto = " ".join(w["t"] for w in palavras[inicio:fim])
            if len(texto) > max_chars:
                break
            pausa = fim == n or (palavras[fim]["i"] - palavras[fim - 1]["f"]) >= 0.38
            fim_frase = texto.endswith((".", "?", "!"))
            ultima = palavras[fim - 1]["t"].rstrip(PONTUACAO).casefold()
            penalidade = 18 if ultima in PALAVRAS_FRACAS else 0
            bonus_virgula = 10 if texto.endswith(",") else 0
            score = len(texto) - penalidade + bonus_virgula
            candidatos.append((score, fim))
            if pausa or fim_frase:
                candidatos = [(score, fim)]
                break
        if not candidatos:
            candidatos = [(0, inicio + 1)]
        _, escolhido = max(candidatos)
        grupos.append(palavras[inicio:escolhido])
        inicio = escolhido
    return grupos


def fmt_srt(seg: float) -> str:
    ms = max(0, int(round(seg * 1000)))
    return f"{ms // 3600000:02d}:{(ms // 60000) % 60:02d}:{(ms // 1000) % 60:02d},{ms % 1000:03d}"


def gerar_srt(
    plano: dict[str, Any],
    transcricao_path: Path | None,
    destino_srt: Path,
    max_chars: int = 42,
) -> int:
    correcoes = plano.get("correcoes", [])
    palavras_fonte = carregar_palavras(transcricao_path) if transcricao_path and transcricao_path.exists() else []
    palavras_tl: list[dict[str, Any]] = []
    cursor = 0.0

    for tr in plano.get("trechos", []):
        ini = float(tr["inicio"])
        fim = float(tr["fim"])
        dur = max(0.0, fim - ini)

        # Seleciona palavras cujo centro cai dentro do trecho
        no_trecho = [w for w in palavras_fonte if ini <= ((w["i"] + w["f"]) / 2.0) <= fim]
        if not no_trecho and tr.get("fala"):
            # Fallback para o texto do plano quando nao ha transcricao
            tokens = str(tr["fala"]).split()
            passo = dur / max(1, len(tokens))
            for k, tok in enumerate(tokens):
                no_trecho.append({"t": tok, "i": ini + k * passo, "f": ini + (k + 1) * passo})

        for w in no_trecho:
            corrigida = aplicar_correcoes(w["t"], w["i"], correcoes)
            if not corrigida:
                continue
            wi = max(0.0, w["i"] - ini) + cursor
            wf = min(dur, max(w["i"] - ini + 0.05, w["f"] - ini)) + cursor
            palavras_tl.append({"t": corrigida, "i": wi, "f": wf})

        cursor += dur

    grupos = agrupar_frases(palavras_tl, max_chars=max_chars)
    blocos: list[str] = []
    for idx, g in enumerate(grupos, start=1):
        texto = " ".join(w["t"] for w in g)
        t0 = g[0]["i"]
        t1 = max(t0 + 0.25, g[-1]["f"])
        blocos.append(f"{idx}\n{fmt_srt(t0)} --> {fmt_srt(t1)}\n{texto}\n")

    destino_srt.parent.mkdir(parents=True, exist_ok=True)
    destino_srt.write_text("\n".join(blocos), encoding="utf-8")
    return len(grupos)


def _filtro_formato(formato: str, crop_x: float) -> str:
    crop_x = max(0.0, min(1.0, crop_x))
    if formato == "9x16-crop":
        # Recorta 9:16 da altura total e centraliza horizontalmente em crop_x
        return (
            f"crop='min(iw,ih*9/16)':ih:'(iw-min(iw,ih*9/16))*{crop_x:.4f}':0,"
            "scale=1080:1920:flags=lanczos,setsar=1"
        )
    if formato == "9x16-enquadrado":
        # Fundo escuro desfocado 1080x1920 + video 16:9 nitido centralizado na zona segura
        return (
            "split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=25:5,eq=brightness=-0.22:saturation=0.8[bgf];"
            "[fg]scale=1080:-2:flags=lanczos[fgf];"
            "[bgf][fgf]overlay=(W-w)/2:(H-h)/2,setsar=1"
        )
    # 16x9: mantem proporcao com dimensoes pares
    return "scale='trunc(iw/2)*2':'trunc(ih/2)*2',setsar=1"


def _escapar_caminho_subtitles(caminho: Path) -> str:
    s = str(caminho.resolve()).replace("\\", "/")
    return s.replace(":", "\\:").replace("'", "\\'")


def medir_loudnorm(audio_wav: Path, alvo_lufs: float) -> dict[str, str] | None:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(audio_wav),
        "-af",
        f"loudnorm=I={alvo_lufs}:TP=-1.0:LRA=11:print_format=json",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    if not m:
        return None
    return json.loads(m.group(0))


def medir_lufs_final(mp4: Path) -> float | None:
    cmd = ["ffmpeg", "-hide_banner", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    m = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", res.stderr)
    return float(m[-1]) if m else None


def montar_video(
    plano: dict[str, Any],
    midia: Path,
    destino_mp4: Path,
    formato: str = "16x9",
    crop_x: float = 0.5,
    fade_in: float = 0.02,
    fade_out: float = 0.04,
    alvo_lufs: float | None = -14.0,
    queimar_srt: Path | None = None,
    encoder: str = "auto",
) -> dict[str, Any]:
    trechos = plano.get("trechos", [])
    if not trechos:
        raise ValueError("plano.json sem trechos.")

    info = ffprobe_info(midia)
    tem_video = info["video"] is not None
    if not tem_video:
        raise ValueError(f"Midia sem faixa de video: {midia}")

    destino_mp4.parent.mkdir(parents=True, exist_ok=True)
    enc_args = detectar_encoder(encoder)

    with tempfile.TemporaryDirectory(prefix="corte-resumo-") as tmpdir:
        tmp = Path(tmpdir)
        # 1) Concatena audio bruto dos trechos com micro-fades para medir loudnorm com exatidao
        a_parts: list[str] = []
        a_labels: list[str] = []
        for idx, tr in enumerate(trechos):
            ini = float(tr["inicio"])
            fim = float(tr["fim"])
            dur = max(0.05, fim - ini)
            fi = min(fade_in, dur / 4.0)
            fo = min(fade_out, dur / 4.0)
            fo_st = max(0.0, dur - fo)
            a_parts.append(
                f"[0:a:0]atrim=start={ini:.4f}:end={fim:.4f},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={fi:.4f},afade=t=out:st={fo_st:.4f}:d={fo:.4f}[a{idx}]"
            )
            a_labels.append(f"[a{idx}]")
        a_concat = f"{''.join(a_labels)}concat=n={len(trechos)}:v=0:a=1[aout]"
        audio_bruto = tmp / "audio-bruto.wav"
        run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(midia),
                "-filter_complex",
                ";".join(a_parts + [a_concat]),
                "-map",
                "[aout]",
                "-c:a",
                "pcm_s16le",
                "-ar",
                "48000",
                str(audio_bruto),
            ]
        )

        # 2) Normaliza audio em 2 passadas (quando alvo_lufs definido)
        audio_final = tmp / "audio-final.wav"
        if alvo_lufs is not None:
            stats = medir_loudnorm(audio_bruto, alvo_lufs)
            if stats and stats.get("input_i") != "-inf":
                ln_filter = (
                    f"loudnorm=I={alvo_lufs}:TP=-1.0:LRA=11:"
                    f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
                    f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
                    f"offset={stats['target_offset']}:linear=true"
                )
            else:
                ln_filter = f"loudnorm=I={alvo_lufs}:TP=-1.0:LRA=11"
            run(
                [
                    "ffmpeg",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(audio_bruto),
                    "-af",
                    ln_filter,
                    "-c:a",
                    "pcm_s16le",
                    "-ar",
                    "48000",
                    str(audio_final),
                ]
            )
        else:
            audio_final = audio_bruto

        # 3) Monta video concatenado + formato + legenda queimada opcional
        v_parts: list[str] = []
        v_labels: list[str] = []
        for idx, tr in enumerate(trechos):
            ini = float(tr["inicio"])
            fim = float(tr["fim"])
            v_parts.append(f"[0:v:0]trim=start={ini:.4f}:end={fim:.4f},setpts=PTS-STARTPTS[v{idx}]")
            v_labels.append(f"[v{idx}]")

        v_parts.append(f"{''.join(v_labels)}concat=n={len(trechos)}:v=1:a=0[vcat]")
        fmt_chain = _filtro_formato(formato, crop_x)
        if formato == "9x16-enquadrado":
            v_parts.append(f"[vcat]{fmt_chain}[vfmt]")
        else:
            v_parts.append(f"[vcat]{fmt_chain}[vfmt]")

        ultimo_label = "[vfmt]"
        aviso_legenda: str | None = None
        if queimar_srt and queimar_srt.exists():
            if tem_filtro("subtitles"):
                esc = _escapar_caminho_subtitles(queimar_srt)
                margin_v = 260 if formato.startswith("9x16") else 48
                font_size = 18 if formato.startswith("9x16") else 22
                estilo = (
                    f"FontName=Arial,FontSize={font_size},PrimaryColour=&H00FFFFFF,"
                    f"OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,"
                    f"Alignment=2,MarginV={margin_v},MarginL=70,MarginR=110"
                )
                v_parts.append(f"{ultimo_label}subtitles='{esc}':force_style='{estilo}'[vsub]")
                ultimo_label = "[vsub]"
            else:
                aviso_legenda = (
                    "ffmpeg local compilado sem filtro subtitles/libass; "
                    "video gerado sem legenda queimada e legenda.srt entregue separado."
                )

        run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(midia),
                "-i",
                str(audio_final),
                "-filter_complex",
                ";".join(v_parts),
                "-map",
                ultimo_label,
                "-map",
                "1:a:0",
                *enc_args,
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                "-shortest",
                str(destino_mp4),
            ]
        )

    out_info = ffprobe_info(destino_mp4)
    lufs = medir_lufs_final(destino_mp4)
    resultado: dict[str, Any] = {
        "mp4": str(destino_mp4),
        "duracao_s": round(float(out_info["format"].get("duration", 0.0)), 2),
        "largura": out_info["video"].get("width") if out_info["video"] else None,
        "altura": out_info["video"].get("height") if out_info["video"] else None,
        "lufs_medido": lufs,
    }
    if aviso_legenda:
        resultado["aviso_legenda"] = aviso_legenda
    return resultado


def main() -> int:
    parser = argparse.ArgumentParser(description="Monta corte MP4 com micro-fades/LUFS e legenda.srt.")
    parser.add_argument("plano", type=Path, help="Caminho do plano.json")
    parser.add_argument("--midia", type=Path, required=True, help="Video de origem")
    parser.add_argument("--transcricao", type=Path, default=None, help="JSON ou SRT de transcricao da origem")
    parser.add_argument("--saida", type=Path, required=True, help="Pasta de entrega")
    parser.add_argument(
        "--formato",
        choices=("16x9", "9x16-crop", "9x16-enquadrado"),
        default="16x9",
        help="Formato de saida do video (padrao: 16x9)",
    )
    parser.add_argument("--crop-x", type=float, default=0.5, help="Centro horizontal do crop 9x16 (0.0 a 1.0)")
    parser.add_argument("--fade-in", type=float, default=0.02, help="Micro-fade de entrada em s (padrao: 0.02)")
    parser.add_argument("--fade-out", type=float, default=0.04, help="Micro-fade de saida em s (padrao: 0.04)")
    parser.add_argument("--lufs", type=float, default=-14.0, help="Alvo LUFS (padrao: -14)")
    parser.add_argument("--sem-loudnorm", action="store_true", help="Desliga normalizacao LUFS")
    parser.add_argument("--max-chars", type=int, default=42, help="Limite de caracteres por legenda (padrao: 42)")
    parser.add_argument("--queimar-legenda", action="store_true", help="Queima legenda.srt no video")
    parser.add_argument("--so-legenda", action="store_true", help="Gera apenas legenda.srt")
    parser.add_argument(
        "--encoder",
        choices=("auto", "software", "videotoolbox", "nvenc"),
        default="auto",
        help="Encoder H.264 (padrao: auto)",
    )
    args = parser.parse_args()

    plano = json.loads(args.plano.read_text(encoding="utf-8"))
    slug = plano.get("slug") or "corte"
    srt_path = args.saida / "legenda.srt"
    qtd_legendas = gerar_srt(plano, args.transcricao, srt_path, max_chars=args.max_chars)

    resumo: dict[str, Any] = {"legenda_srt": str(srt_path), "blocos_legenda": qtd_legendas}
    if not args.so_legenda:
        mp4_path = args.saida / f"{slug}.mp4"
        resumo.update(
            montar_video(
                plano,
                args.midia,
                mp4_path,
                formato=args.formato,
                crop_x=args.crop_x,
                fade_in=args.fade_in,
                fade_out=args.fade_out,
                alvo_lufs=None if args.sem_loudnorm else args.lufs,
                queimar_srt=srt_path if args.queimar_legenda else None,
                encoder=args.encoder,
            )
        )

    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
