#!/usr/bin/env python3
"""Portao de bordas pela forma de onda + lista de escuta para producao-video.

Mede o envelope RMS em janelas de 20 ms na midia original ao redor de cada
`inicio` e `fim` de `plano.json`, sem depender de bibliotecas externas alem de
Python 3 padrao e `ffmpeg`/`ffprobe`.

Protecao contra engolir palavra vizinha:
- `--deslocamento-max` (padrao: 0.18 s) limita o maximo que `--corrigir` pode
  estender uma borda para fora ao tentar resolver cabeca/cauda cortada. Se nao
  houver silencio limpo dentro desse limite, a borda permanece onde esta e sobe
  como `ALTO` risco na `lista-escuta.md` em vez de puxar a palavra seguinte.
- Qualquer borda deslocada >= 0.08 s entra como `MEDIO` na lista de escuta para
  conferencia rapida de ouvido.

Uso:
  python3 bordas.py work/plano.json --midia fonte.mp4 [--corrigir]
                    [--perfil ~/.config/producao-video/perfil.md]
                    [--saida work/bordas.json] [--lista work/lista-escuta.md]
                    [--limiar -45] [--respiro 0.08] [--silencio-max 0.35]
                    [--deslocamento-max 0.18]
"""
from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

SR = 16000
JANELA_MS = 20
JANELA_S = JANELA_MS / 1000.0
AMOSTRAS_JANELA = int(SR * JANELA_S)  # 320 amostras a 16 kHz
MARGEM_BUSCA_S = 1.4
SILENCIO_MIN_JANELAS = 3  # 60 ms de silencio continuo


def ler_defaults_perfil(perfil_path: Path | None) -> dict[str, float]:
    defaults: dict[str, float] = {}
    if not perfil_path or not perfil_path.is_file():
        return defaults
    txt = perfil_path.read_text(encoding="utf-8", errors="replace")
    padroes = {
        "respiro": r"Respiro nas bordas:\*\*\s*`?([\d.,]+)",
        "silencio_max": r"Silêncio máximo na borda:\*\*\s*`?([\d.,]+)",
        "deslocamento_max": r"Deslocamento máximo:\*\*\s*`?([\d.,]+)",
    }
    for chave, rx in padroes.items():
        m = re.search(rx, txt, re.I)
        if m:
            try:
                defaults[chave] = float(m.group(1).replace(",", "."))
            except ValueError:
                pass
    return defaults


def ffprobe_duracao(midia: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(midia),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def ler_pcm_janela(midia: Path, inicio_s: float, duracao_s: float) -> list[int]:
    if duracao_s <= 0:
        return []
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{max(0.0, inicio_s):.4f}",
        "-t",
        f"{duracao_s:.4f}",
        "-i",
        str(midia),
        "-map",
        "0:a:0",
        "-ac",
        "1",
        "-ar",
        str(SR),
        "-f",
        "s16le",
        "-",
    ]
    raw = subprocess.check_output(cmd)
    amostras = array.array("h")
    amostras.frombytes(raw[: len(raw) - (len(raw) % 2)])
    if sys.byteorder != "little":
        amostras.byteswap()
    return list(amostras)


def calcular_rms_db(amostras: list[int], janela: int = AMOSTRAS_JANELA) -> list[float]:
    valores: list[float] = []
    n = len(amostras)
    for i in range(0, n - janela + 1, janela):
        bloco = amostras[i : i + janela]
        soma_q = sum(x * x for x in bloco)
        rms = math.sqrt(soma_q / janela) / 32768.0
        db = 20.0 * math.log10(max(rms, 1e-9))
        valores.append(round(db, 1))
    return valores


def percentil(valores: list[float], p: float) -> float:
    if not valores:
        return -60.0
    ord_v = sorted(valores)
    idx = min(len(ord_v) - 1, max(0, int(round((len(ord_v) - 1) * p))))
    return ord_v[idx]


def estimar_limiar(todos_db: list[float]) -> float:
    if not todos_db:
        return -45.0
    piso = percentil(todos_db, 0.10)
    limiar = piso + 12.0
    return round(max(-55.0, min(-40.0, limiar)), 1)


def julgar_borda(
    env: list[float],
    centro: int,
    tipo: str,
    limiar: float,
    silencio_max_s: float,
) -> dict[str, Any]:
    n = len(env)
    if n < 4 or centro <= 0 or centro >= n:
        return {
            "estado": "ok",
            "risco": "BAIXO",
            "mantido_db": -90.0,
            "fora_db": -90.0,
            "silencio_interno_s": 0.0,
            "fala_encostada": False,
        }

    if tipo == "out":
        mantido = env[centro - 1]
        fora = env[centro]
        lado_fora = env[centro : min(n, centro + 3)]
        sil_janelas = 0
        for j in range(centro - 1, -1, -1):
            if env[j] > limiar:
                break
            sil_janelas += 1
    else:
        mantido = env[centro]
        fora = env[centro - 1]
        lado_fora = env[max(0, centro - 3) : centro]
        sil_janelas = 0
        for j in range(centro, n):
            if env[j] > limiar:
                break
            sil_janelas += 1

    sil_s = round(sil_janelas * JANELA_S, 3)
    fala_encostada = any(v > limiar for v in lado_fora)

    if mantido > limiar and fora > limiar:
        estado = "cauda-cortada" if tipo == "out" else "cabeca-cortada"
        risco = "ALTO"
    elif mantido > limiar and fala_encostada:
        estado = "fala-no-limite"
        risco = "MEDIO"
    elif fala_encostada:
        estado = "fala-encostada"
        risco = "MEDIO"
    elif sil_s > silencio_max_s:
        estado = "silencio-longo"
        risco = "BAIXO"
    else:
        estado = "ok"
        risco = "BAIXO"

    return {
        "estado": estado,
        "risco": risco,
        "mantido_db": mantido,
        "fora_db": fora,
        "silencio_interno_s": sil_s,
        "fala_encostada": fala_encostada,
    }


def sugerir_ajuste(
    env: list[float],
    centro: int,
    tipo: str,
    limiar: float,
    respiro_s: float,
    deslocamento_max_s: float,
    julgamento: dict[str, Any],
) -> tuple[float | None, bool]:
    """Sugere deslocamento em segundos.

    Retorna `(delta_s, dentro_do_limite)`:
    - Para cabeca/cauda cortada, limita a extensao para fora a `deslocamento_max_s`
      para impedir que o corte avance e engula uma palavra vizinha inteira.
    - Para `silencio-longo`, apara somente para dentro (nunca puxa fala externa).
    """
    n = len(env)
    respiro_j = max(1, int(round(respiro_s / JANELA_S)))
    max_j = max(1, int(round(deslocamento_max_s / JANELA_S)))
    estado = julgamento["estado"]

    if estado in ("cauda-cortada", "fala-no-limite") and tipo == "out":
        limite = min(n - centro - SILENCIO_MIN_JANELAS + 1, max_j + 1)
        for d in range(1, max(1, limite)):
            pos = centro + d
            if all(env[pos + k] <= limiar for k in range(SILENCIO_MIN_JANELAS)):
                alvo = min(n - 1, pos + min(respiro_j, SILENCIO_MIN_JANELAS - 1))
                delta = round((alvo - centro) * JANELA_S, 3)
                if delta <= deslocamento_max_s + JANELA_S:
                    return delta, True
        return None, False

    if estado in ("cabeca-cortada", "fala-no-limite") and tipo == "in":
        limite = min(centro - SILENCIO_MIN_JANELAS + 1, max_j + 1)
        for d in range(1, max(1, limite)):
            pos = centro - d
            if all(env[pos - 1 - k] <= limiar for k in range(SILENCIO_MIN_JANELAS)):
                alvo = max(0, pos - min(respiro_j, SILENCIO_MIN_JANELAS - 1))
                delta = round((alvo - centro) * JANELA_S, 3)
                if abs(delta) <= deslocamento_max_s + JANELA_S:
                    return delta, True
        return None, False

    if estado == "silencio-longo":
        sil_j = int(round(julgamento["silencio_interno_s"] / JANELA_S))
        if sil_j > respiro_j + 1:
            apara_j = sil_j - respiro_j
            if tipo == "in":
                return round(apara_j * JANELA_S, 3), True
            return round(-apara_j * JANELA_S, 3), True

    return None, True


def fmt_tc(segundos: float) -> str:
    ms = max(0, int(round(segundos * 1000)))
    h = ms // 3600000
    m = (ms % 3600000) // 60000
    s = (ms % 60000) // 1000
    cs = (ms % 1000) // 10
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}.{cs:02d}"
    return f"{m:02d}:{s:02d}.{cs:02d}"


def analisar_plano(
    plano: dict[str, Any],
    midia: Path,
    limiar_forcado: float | None = None,
    respiro_s: float = 0.08,
    silencio_max_s: float = 0.35,
    deslocamento_max_s: float = 0.18,
    corrigir: bool = False,
) -> tuple[dict[str, Any], bool]:
    duracao_midia = ffprobe_duracao(midia)
    trechos = plano.get("trechos", [])
    if not trechos:
        raise ValueError("plano.json nao contem trechos.")

    janelas_cache: list[dict[str, Any]] = []
    todos_db: list[float] = []

    for idx, tr in enumerate(trechos):
        for tipo, campo in (("in", "inicio"), ("out", "fim")):
            t = float(tr[campo])
            w0 = max(0.0, t - MARGEM_BUSCA_S)
            w1 = min(duracao_midia, t + MARGEM_BUSCA_S)
            amostras = ler_pcm_janela(midia, w0, w1 - w0)
            env = calcular_rms_db(amostras)
            centro = int(round((t - w0) / JANELA_S))
            centro = max(0, min(len(env) - 1, centro)) if env else 0
            todos_db.extend(env)
            janelas_cache.append(
                {
                    "idx": idx,
                    "id": tr.get("id", f"T{idx + 1:02d}"),
                    "tipo": tipo,
                    "campo": campo,
                    "tempo": t,
                    "w0": w0,
                    "env": env,
                    "centro": centro,
                }
            )

    limiar = limiar_forcado if limiar_forcado is not None else estimar_limiar(todos_db)

    alterou_plano = False
    resultados: list[dict[str, Any]] = []

    for item in janelas_cache:
        idx = item["idx"]
        tr = trechos[idx]
        tipo = item["tipo"]
        env = item["env"]
        centro = item["centro"]
        t_orig = item["tempo"]

        julg = julgar_borda(env, centro, tipo, limiar, silencio_max_s)
        delta, dentro_limite = sugerir_ajuste(
            env, centro, tipo, limiar, respiro_s, deslocamento_max_s, julg
        )

        t_novo = t_orig
        julg_final = dict(julg)
        aplicado = False
        nota = ""

        if corrigir and delta is not None and abs(delta) >= JANELA_S:
            candidato = round(max(0.0, min(duracao_midia, t_orig + delta)), 3)
            if tipo == "in" and candidato < float(tr["fim"]) - 0.15:
                tr["inicio"] = candidato
                t_novo = candidato
                aplicado = True
            elif tipo == "out" and candidato > float(tr["inicio"]) + 0.15:
                tr["fim"] = candidato
                t_novo = candidato
                aplicado = True

            if aplicado:
                alterou_plano = True
                novo_centro = int(round((t_novo - item["w0"]) / JANELA_S))
                novo_centro = max(0, min(len(env) - 1, novo_centro))
                julg_final = julgar_borda(env, novo_centro, tipo, limiar, silencio_max_s)
                # Extensao externa relevante sobe para MEDIO para conferencia de ouvido
                extensao_externa = (tipo == "in" and delta < 0) or (tipo == "out" and delta > 0)
                if extensao_externa and abs(delta) >= 0.08 and julg_final["risco"] == "BAIXO":
                    julg_final["risco"] = "MEDIO"
                    julg_final["estado"] = "ajustada-conferir"
                    nota = "borda estendida para fora — ouvir para confirmar que nao vazou palavra vizinha"
        elif not dentro_limite and julg["estado"] in ("cabeca-cortada", "cauda-cortada"):
            julg_final["estado"] = f"{julg['estado']}-sem-silencio"
            julg_final["risco"] = "ALTO"
            nota = (
                f"sem silencio limpo em ±{deslocamento_max_s:.2f}s "
                "(nao estendida para evitar engolir palavra vizinha; conferir de ouvido)"
            )

        resultados.append(
            {
                "trecho_id": item["id"],
                "trecho_idx": idx,
                "tipo": tipo,
                "fonte_original_s": round(t_orig, 3),
                "fonte_final_s": round(t_novo, 3),
                "ajuste_s": round(t_novo - t_orig, 3),
                "aplicado": aplicado,
                "sugestao_s": delta,
                "nota": nota,
                "antes": julg,
                "depois": julg_final,
            }
        )

    cursor = 0.0
    tc_por_trecho: list[tuple[float, float]] = []
    for tr in trechos:
        dur = max(0.0, float(tr["fim"]) - float(tr["inicio"]))
        tc_por_trecho.append((cursor, cursor + dur))
        cursor += dur

    for r in resultados:
        t0, t1 = tc_por_trecho[r["trecho_idx"]]
        r["timeline_s"] = round(t0 if r["tipo"] == "in" else t1, 3)
        r["timeline_tc"] = fmt_tc(r["timeline_s"])

    reprovadas = [r for r in resultados if r["depois"]["risco"] == "ALTO"]
    relatorio = {
        "midia": str(midia),
        "duracao_midia_s": round(duracao_midia, 3),
        "duracao_corte_s": round(cursor, 3),
        "limiar_db": limiar,
        "respiro_s": respiro_s,
        "silencio_max_s": silencio_max_s,
        "deslocamento_max_s": deslocamento_max_s,
        "total_bordas": len(resultados),
        "reprovadas_alto_risco": len(reprovadas),
        "bordas": resultados,
    }
    return relatorio, alterou_plano


def gerar_lista_escuta(relatorio: dict[str, Any], plano: dict[str, Any]) -> str:
    ordem_risco = {"ALTO": 0, "MEDIO": 1, "BAIXO": 2}
    bordas = sorted(
        relatorio["bordas"],
        key=lambda r: (
            ordem_risco.get(r["depois"]["risco"], 3),
            -abs(r["ajuste_s"]),
            r["timeline_s"],
        ),
    )

    linhas = [
        f"# Lista de escuta — {plano.get('slug', 'corte')}",
        "",
        f"- **Duração estimada do corte:** `{fmt_tc(relatorio['duracao_corte_s'])}` ({relatorio['duracao_corte_s']:.1f} s)",
        f"- **Limiar de silêncio usado:** `{relatorio['limiar_db']} dB` (janelas de {JANELA_MS} ms · deslocamento máx. `±{relatorio['deslocamento_max_s']:.2f} s`)",
        f"- **Bordas em ALTO risco:** `{relatorio['reprovadas_alto_risco']}`",
        "",
        "> Ouça primeiro os itens **ALTO** e **MÉDIO** nos timecodes abaixo. Itens **BAIXO** já caíram em silêncio limpo sem extensão arriscada.",
        "",
        "| Risco | Timeline | Trecho | Borda | Estado | Ajuste | Observação |",
        "|---|---|---|---|---|---|---|",
    ]
    for b in bordas:
        d = b["depois"]
        ajuste_str = f"{b['ajuste_s']:+.2f} s" if b["aplicado"] else "—"
        obs = b["nota"] or f"{d['mantido_db']} / {d['fora_db']} dB"
        linhas.append(
            f"| **{d['risco']}** | `{b['timeline_tc']}` | {b['trecho_id']} | `{b['tipo']}` | "
            f"`{d['estado']}` | {ajuste_str} | {obs} |"
        )
    linhas.append("")
    return "\n".join(linhas)


def salvar_atomico(caminho: Path, conteudo: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    tmp.write_text(conteudo, encoding="utf-8")
    os.replace(tmp, caminho)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Mede bordas pela forma de onda (RMS 20 ms), corrige cortes dentro de um limite seguro e gera lista-escuta.md."
    )
    parser.add_argument("plano", type=Path, help="Caminho do plano.json")
    parser.add_argument("--midia", type=Path, required=True, help="Video ou audio de origem")
    parser.add_argument("--perfil", type=Path, default=None, help="perfil.md opcional para carregar respiro/silencio-max")
    parser.add_argument("--corrigir", action="store_true", help="Ajusta bordas diretamente no plano.json")
    parser.add_argument("--saida", type=Path, help="Caminho do JSON de relatorio (padrao: ao lado do plano)")
    parser.add_argument("--lista", type=Path, help="Caminho da lista-escuta.md (padrao: ao lado do plano)")
    parser.add_argument("--limiar", type=float, default=None, help="Limiar fixo em dB (padrao: adaptativo)")
    parser.add_argument("--respiro", type=float, default=None, help="Respiro desejado em s (padrao: perfil ou 0.08)")
    parser.add_argument("--silencio-max", type=float, default=None, help="Silencio maximo na borda em s (padrao: perfil ou 0.35)")
    parser.add_argument(
        "--deslocamento-max",
        type=float,
        default=None,
        help="Limite maximo de extensao externa em s para nao engolir palavra vizinha (padrao: perfil ou 0.18)",
    )
    args = parser.parse_args()

    cfg = ler_defaults_perfil(args.perfil)
    respiro = args.respiro if args.respiro is not None else cfg.get("respiro", 0.08)
    silencio_max = args.silencio_max if args.silencio_max is not None else cfg.get("silencio_max", 0.35)
    deslocamento_max = (
        args.deslocamento_max if args.deslocamento_max is not None else cfg.get("deslocamento_max", 0.18)
    )

    plano = json.loads(args.plano.read_text(encoding="utf-8"))
    relatorio, alterou = analisar_plano(
        plano,
        args.midia,
        limiar_forcado=args.limiar,
        respiro_s=respiro,
        silencio_max_s=silencio_max,
        deslocamento_max_s=deslocamento_max,
        corrigir=args.corrigir,
    )

    if alterou:
        salvar_atomico(args.plano, json.dumps(plano, ensure_ascii=False, indent=2) + "\n")

    saida_json = args.saida or (args.plano.parent / "bordas.json")
    saida_lista = args.lista or (args.plano.parent / "lista-escuta.md")
    salvar_atomico(saida_json, json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n")
    salvar_atomico(saida_lista, gerar_lista_escuta(relatorio, plano))

    resumo = {
        "alterou_plano": alterou,
        "duracao_corte_s": relatorio["duracao_corte_s"],
        "limiar_db": relatorio["limiar_db"],
        "deslocamento_max_s": deslocamento_max,
        "reprovadas_alto_risco": relatorio["reprovadas_alto_risco"],
        "saida_json": str(saida_json),
        "lista_escuta": str(saida_lista),
    }
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 1 if relatorio["reprovadas_alto_risco"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
