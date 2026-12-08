#!/usr/bin/env python3
"""Leitor compartilhado de `perfil.md` (YAML frontmatter + ponteiro `perfil_vault`).

Suporta:
- Bloco YAML no topo do arquivo (`--- ... ---`) sem depender de PyYAML.
- Ponteiro `perfil_vault: ~/caminho/para/perfil.md` (segue ate 2 saltos).
- Fallback para regex na prosa caso o arquivo seja de uma versao anterior.
- Sinalizacao explicita (`aviso`) quando `--perfil` foi passado mas nenhum campo
  conhecido foi reconhecido.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

CAMPOS_FLOAT = {
    "respiro_s",
    "silencio_max_s",
    "deslocamento_max_s",
    "abertura_min_s",
    "emenda_max_s",
    "vao_min_s",
    "meta_cobertura_min",
    "meta_cobertura_max",
}

CAMPOS_STR = {"perfil_vault", "python_cmd"}


def _parse_frontmatter(txt: str) -> dict[str, Any]:
    m = re.match(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|\Z)", txt, re.S)
    if not m:
        return {}
    out: dict[str, Any] = {}
    for raw_line in m.group(1).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        chave = k.strip()
        val = v.strip().strip('"').strip("'")
        if chave in CAMPOS_FLOAT and val != "":
            try:
                out[chave] = float(val.replace(",", "."))
            except ValueError:
                pass
        elif chave in CAMPOS_STR:
            out[chave] = val
    return out


def _parse_prosa_fallback(txt: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    # Ponteiro simples na prosa
    mv = re.search(r"^\s*perfil_vault\s*:\s*(.+?)\s*$", txt, re.M)
    if mv:
        out["perfil_vault"] = mv.group(1).strip().strip('"').strip("'")

    padroes = {
        "respiro_s": r"Respiro nas bordas:\*\*\s*`?([\d.,]+)",
        "silencio_max_s": r"Silêncio máximo na borda:\*\*\s*`?([\d.,]+)",
        "deslocamento_max_s": r"Deslocamento máximo:\*\*\s*`?([\d.,]+)",
        "abertura_min_s": r"1ª tela cheia após\s*`?([\d.,]+)\s*s?`?",
        "vao_min_s": r"≥\s*`?([\d.,]+)\s*s?`?\s*de rosto",
        "emenda_max_s": r"emenda colada\s*\(≤\s*`?([\d.,]+)\s*s?`?",
    }
    for chave, rx in padroes.items():
        m = re.search(rx, txt, re.I)
        if m:
            try:
                out[chave] = float(m.group(1).replace(",", "."))
            except ValueError:
                pass
    return out


def carregar_perfil(perfil_path: Path | None) -> tuple[dict[str, Any], Path | None, str | None]:
    """Retorna `(config_dict, caminho_efetivo, aviso_opcional)`."""
    if not perfil_path:
        return {}, None, None

    atual = perfil_path.expanduser()
    if not atual.is_file():
        return {}, atual, f"arquivo de perfil nao encontrado: {atual}"

    visitados: set[Path] = set()
    for _ in range(3):
        resolvido = atual.resolve()
        if resolvido in visitados:
            return {}, resolvido, f"loop de ponteiro perfil_vault detectado em {resolvido}"
        visitados.add(resolvido)

        txt = resolvido.read_text(encoding="utf-8", errors="replace")
        cfg = _parse_frontmatter(txt)
        if not cfg:
            cfg = _parse_prosa_fallback(txt)

        destino_vault = str(cfg.get("perfil_vault") or "").strip()
        if destino_vault:
            prox = Path(destino_vault).expanduser()
            if not prox.is_absolute():
                prox = (resolvido.parent / prox).resolve()
            if not prox.is_file():
                return {}, prox, f"ponteiro perfil_vault aponta para arquivo inexistente: {prox}"
            atual = prox
            continue

        campos_uteis = [k for k in cfg if k != "perfil_vault"]
        aviso = None
        if not campos_uteis:
            aviso = (
                f"nenhum parametro numerico reconhecido em {resolvido}; "
                "usando padroes internos (confira o bloco YAML no topo do perfil.md)."
            )
        return cfg, resolvido, aviso

    return {}, atual, "limite de saltos em perfil_vault atingido"
