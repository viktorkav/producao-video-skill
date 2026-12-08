#!/usr/bin/env python3
"""Detector de frases repetidas e retomadas em gravacoes brutas (Modo 1 - Decupagem).

Encontra grupos de tentativas repetidas na transcricao (JSON do Whisper/generico
ou SRT) usando janelas de n-gramas normalizados, marcando a ultima ocorrencia
como recomendada ("a ultima tentativa completa vence").

Usa apenas Python 3 padrao.

Uso:
  python3 tentativas.py kit/transcricao.json [--saida work/tentativas.json]
                        [--n 4] [--janela 75]
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


def normalizar(palavra: str) -> str:
    sem_acento = "".join(
        ch for ch in unicodedata.normalize("NFKD", palavra) if not unicodedata.combining(ch)
    )
    limpa = re.sub(r"[^a-z0-9]+", "", sem_acento.casefold())
    return limpa


def _parse_srt_tempo(tc: str) -> float:
    m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)", tc.strip())
    if not m:
        return 0.0
    h, mi, s, ms = map(int, m.groups())
    return h * 3600 + mi * 60 + s + ms / 1000.0


def carregar_palavras(caminho: Path) -> list[dict[str, Any]]:
    if caminho.suffix.lower() == ".srt":
        texto = caminho.read_text(encoding="utf-8", errors="replace")
        palavras: list[dict[str, Any]] = []
        for bloco in re.split(r"\r?\n\r?\n+", texto.strip()):
            linhas = [ln.strip() for ln in bloco.splitlines() if ln.strip()]
            if len(linhas) < 2:
                continue
            m = re.search(
                r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)",
                linhas[1] if "-->" in linhas[1] else linhas[0],
            )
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

    out: list[dict[str, Any]] = []
    for w in brutas:
        t = str(w.get("t") or w.get("word") or w.get("text") or "").strip()
        if not t:
            continue
        i = float(w["i"] if "i" in w else w.get("start", 0.0))
        f = float(w["f"] if "f" in w else w.get("end", i + 0.1))
        out.append({"t": t, "i": i, "f": max(i + 0.02, f)})
    return out


def detectar_tentativas(
    palavras: list[dict[str, Any]],
    n_gram: int = 4,
    janela_s: float = 75.0,
) -> list[dict[str, Any]]:
    norm = [normalizar(w["t"]) for w in palavras]
    indices_validos = [idx for idx, tok in enumerate(norm) if tok]
    if len(indices_validos) < n_gram * 2:
        return []

    # Indexa ocorrencias de cada n-grama sobre palavras validas
    ocorrencias: dict[tuple[str, ...], list[int]] = {}
    for pos in range(len(indices_validos) - n_gram + 1):
        chave = tuple(norm[indices_validos[pos + k]] for k in range(n_gram))
        # Ignora n-gramas feitos da mesma palavra repetida ("eh eh eh eh")
        if len(set(chave)) <= 1:
            continue
        ocorrencias.setdefault(chave, []).append(pos)

    # Encontra pares repetidos dentro da janela de tempo e agrupa sobreposicoes
    grupos_brutos: list[dict[str, Any]] = []
    visitados: set[tuple[int, int]] = set()

    for chave, posicoes in ocorrencias.items():
        if len(posicoes) < 2:
            continue
        # Separa em cadeias onde ocorrencias consecutivas ficam dentro de janela_s e sem sobrepor
        cadeia: list[int] = [posicoes[0]]
        for p in posicoes[1:]:
            anterior = cadeia[-1]
            idx_ant = indices_validos[anterior]
            idx_cur = indices_validos[p]
            if p >= anterior + n_gram and (palavras[idx_cur]["i"] - palavras[idx_ant]["i"]) <= janela_s:
                cadeia.append(p)
            else:
                if len(cadeia) >= 2:
                    grupos_brutos.append({"chave": chave, "posicoes": list(cadeia)})
                cadeia = [p]
        if len(cadeia) >= 2:
            grupos_brutos.append({"chave": chave, "posicoes": list(cadeia)})

    # Ordena por inicio da primeira ocorrencia e remove sub-grupos contidos em um grupo anterior
    grupos_brutos.sort(key=lambda g: (g["posicoes"][0], -len(g["posicoes"])))
    grupos_finais: list[dict[str, Any]] = []

    for g in grupos_brutos:
        posicoes = g["posicoes"]
        assinatura = (posicoes[0] // 2, posicoes[-1] // 2)
        if assinatura in visitados:
            continue
        # Evita duplicar n-gramas deslocados por 1–3 palavras da mesma frase repetida
        ja_coberto = False
        for existente in grupos_finais:
            if abs(existente["_p0"] - posicoes[0]) <= n_gram and abs(existente["_plast"] - posicoes[-1]) <= n_gram:
                ja_coberto = True
                break
        if ja_coberto:
            continue
        visitados.add(assinatura)

        tentativas: list[dict[str, Any]] = []
        for k, p in enumerate(posicoes):
            w_ini = indices_validos[p]
            w_fim = indices_validos[min(len(indices_validos) - 1, p + n_gram - 1)]
            ctx_ini = max(0, w_ini - 3)
            ctx_fim = min(len(palavras), w_fim + 9)
            tentativas.append(
                {
                    "ordem": k + 1,
                    "inicio_s": round(palavras[w_ini]["i"], 2),
                    "fim_ancora_s": round(palavras[w_fim]["f"], 2),
                    "trecho": " ".join(w["t"] for w in palavras[ctx_ini:ctx_fim]),
                    "recomendada": k == len(posicoes) - 1,
                }
            )

        grupos_finais.append(
            {
                "id": f"G{len(grupos_finais) + 1:02d}",
                "ancora": " ".join(g["chave"]),
                "ocorrencias": len(tentativas),
                "tentativas": tentativas,
                "_p0": posicoes[0],
                "_plast": posicoes[-1],
            }
        )

    for gf in grupos_finais:
        gf.pop("_p0", None)
        gf.pop("_plast", None)
    return grupos_finais


def main() -> int:
    parser = argparse.ArgumentParser(description="Detecta frases repetidas/retomadas em uma transcricao.")
    parser.add_argument("transcricao", type=Path, help="Caminho do transcricao.json ou .srt")
    parser.add_argument("--saida", type=Path, default=None, help="Arquivo JSON de saida")
    parser.add_argument("--n", type=int, default=4, help="Numero minimo de palavras repetidas (padrao: 4)")
    parser.add_argument("--janela", type=float, default=75.0, help="Janela maxima em segundos entre retomadas (padrao: 75)")
    args = parser.parse_args()

    palavras = carregar_palavras(args.transcricao)
    grupos = detectar_tentativas(palavras, n_gram=max(2, args.n), janela_s=args.janela)
    relatorio = {
        "transcricao": str(args.transcricao),
        "total_palavras": len(palavras),
        "n_gram": args.n,
        "janela_s": args.janela,
        "total_grupos": len(grupos),
        "grupos": grupos,
    }
    if args.saida:
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        args.saida.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {"total_palavras": len(palavras), "total_grupos": len(grupos), "saida": str(args.saida) if args.saida else None},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
