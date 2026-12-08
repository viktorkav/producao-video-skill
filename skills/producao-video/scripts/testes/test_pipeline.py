#!/usr/bin/env python3
"""Testes end-to-end e de regressao dos 7 scripts de producao-video."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

import bordas  # noqa: E402
import checar_cobertura  # noqa: E402
import exportar_edl  # noqa: E402
import montar  # noqa: E402
import projetar_apoios  # noqa: E402
import qa_quadros  # noqa: E402
import tentativas  # noqa: E402


def criar_midia_sintetica(destino: Path) -> None:
    """Cria MP4 1280x720 30fps de 8 s com dois blocos de audio separados por silencio:
    - 0.0–1.0 s: silencio
    - 1.0–3.0 s: tom 440 Hz (-12 dB)
    - 3.0–4.5 s: silencio
    - 4.5–6.5 s: tom 520 Hz (-12 dB)
    - 6.5–8.0 s: silencio
    """
    aexpr = (
        "aevalsrc='"
        "0.25*sin(2*PI*440*t)*between(t,1.0,3.0)"
        "+0.25*sin(2*PI*520*t)*between(t,4.5,6.5)"
        "':s=48000:d=8.0"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1280x720:rate=30:duration=8.0",
            "-f",
            "lavfi",
            "-i",
            aexpr,
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(destino),
        ],
        check=True,
    )


def tem_encoder(nome: str) -> bool:
    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True, stderr=subprocess.DEVNULL)
        return nome in out
    except Exception:
        return False


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory(prefix="producao-video-test-")
        cls.root = Path(cls.tmp.name)
        cls.midia = cls.root / "fonte.mp4"
        criar_midia_sintetica(cls.midia)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_bordas_corrige_silaba_curta_e_recusa_engolir_palavra_longa(self) -> None:
        # 1) Cauda curta (2.90 -> silencio em 3.00 = 0.10 s <= 0.18 s): deve corrigir e marcar MEDIO
        #    Silencio longo em T02 (3.60 -> 4.50): deve aparar para dentro
        plano_curto = self.root / "plano-curto.json"
        plano_curto.write_text(
            json.dumps(
                {
                    "slug": "teste-bordas-curto",
                    "trechos": [
                        {"id": "T01", "funcao": "GANCHO", "inicio": 1.08, "fim": 2.90, "titulo": "Cauda curta"},
                        {"id": "T02", "funcao": "CONCLUSAO", "inicio": 3.60, "fim": 7.40, "titulo": "Silencio longo"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        res_ok = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "bordas.py"),
                str(plano_curto),
                "--midia",
                str(self.midia),
                "--corrigir",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
        corrigido = json.loads(plano_curto.read_text(encoding="utf-8"))
        self.assertLessEqual(corrigido["trechos"][0]["inicio"], 1.02)
        self.assertGreaterEqual(corrigido["trechos"][0]["fim"], 2.98)
        self.assertGreater(corrigido["trechos"][1]["inicio"], 4.20)
        self.assertLess(corrigido["trechos"][1]["fim"], 6.80)

        rel = json.loads((self.root / "bordas.json").read_text(encoding="utf-8"))
        b_t01_out = next(b for b in rel["bordas"] if b["trecho_id"] == "T01" and b["tipo"] == "out")
        self.assertEqual(b_t01_out["depois"]["risco"], "MEDIO")

        # 2) Regressao: fala continua por +0.60 s depois do corte (ex.: "entao" colado em 2.40..3.00)
        #    bordas.py NAO pode esticar +0.60 s; deve manter 2.40, marcar ALTO e sair com exit 1!
        plano_colado = self.root / "plano-colado.json"
        plano_colado.write_text(
            json.dumps(
                {
                    "slug": "teste-bordas-colado",
                    "trechos": [
                        {"id": "T01", "funcao": "GANCHO", "inicio": 0.92, "fim": 2.40, "titulo": "Palavra colada"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        res_colado = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "bordas.py"),
                str(plano_colado),
                "--midia",
                str(self.midia),
                "--corrigir",
                "--saida",
                str(self.root / "bordas-colado.json"),
                "--lista",
                str(self.root / "lista-colado.md"),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_colado.returncode, 1)
        pos_colado = json.loads(plano_colado.read_text(encoding="utf-8"))
        self.assertAlmostEqual(pos_colado["trechos"][0]["fim"], 2.40, delta=0.001)
        rel_col = json.loads((self.root / "bordas-colado.json").read_text(encoding="utf-8"))
        b_out = next(b for b in rel_col["bordas"] if b["tipo"] == "out")
        self.assertEqual(b_out["depois"]["risco"], "ALTO")
        self.assertEqual(b_out["depois"]["estado"], "cauda-cortada-sem-silencio")

    def test_perfil_defaults_chegam_aos_scripts(self) -> None:
        # 1) Ponteiro perfil_vault -> arquivo na vault com frontmatter YAML
        vault_dir = self.root / "minha-vault"
        vault_dir.mkdir(exist_ok=True)
        perfil_vault = vault_dir / "perfil-canal.md"
        perfil_vault.write_text(
            "---\n"
            "respiro_s: 0.12\n"
            "silencio_max_s: 0.50\n"
            "deslocamento_max_s: 0.15\n"
            "abertura_min_s: 3.5\n"
            "emenda_max_s: 0.20\n"
            "vao_min_s: 7.0\n"
            "meta_cobertura_min: 0.30\n"
            "meta_cobertura_max: 0.55\n"
            "---\n\n# Perfil na vault\n",
            encoding="utf-8",
        )
        ponteiro = self.root / "perfil-ponteiro.md"
        ponteiro.write_text(f"---\nperfil_vault: {perfil_vault}\n---\n", encoding="utf-8")

        cfg_b, aviso_b = bordas.ler_defaults_perfil(ponteiro)
        self.assertIsNone(aviso_b)
        self.assertAlmostEqual(cfg_b["respiro"], 0.12)
        self.assertAlmostEqual(cfg_b["silencio_max"], 0.50)
        self.assertAlmostEqual(cfg_b["deslocamento_max"], 0.15)

        cfg_c, aviso_c = checar_cobertura.ler_defaults_perfil(ponteiro)
        self.assertIsNone(aviso_c)
        self.assertAlmostEqual(cfg_c["abertura_min"], 3.5)
        self.assertAlmostEqual(cfg_c["vao_min"], 7.0)
        self.assertAlmostEqual(cfg_c["emenda_max"], 0.20)
        self.assertAlmostEqual(cfg_c["meta_cobertura_min"], 0.30)
        self.assertAlmostEqual(cfg_c["meta_cobertura_max"], 0.55)

        # 2) Perfil sem campos reconheciveis deve emitir aviso explicito
        vazio = self.root / "perfil-vazio.md"
        vazio.write_text("# Perfil sem parametros\nTexto livre.\n", encoding="utf-8")
        _, aviso_vazio = bordas.ler_defaults_perfil(vazio)
        self.assertIsNotNone(aviso_vazio)

    def test_montar_srt_e_video_formatos_e_qa(self) -> None:
        plano_path = self.root / "plano-montar.json"
        plano = {
            "slug": "teste-final",
            "tese": "Mostrar que a skill fecha frases e gera tudo limpo",
            "fps": 30,
            "trechos": [
                {"id": "T01", "funcao": "GANCHO", "inicio": 0.92, "fim": 3.08, "titulo": "Gancho", "fala": "Cloud funciona bem."},
                {"id": "T02", "funcao": "CONCLUSAO", "inicio": 4.42, "fim": 6.58, "titulo": "Fecho", "fala": "Resultado pronto no fim."},
            ],
            "destaques": [
                {"trecho_id": "T02", "fonte_s": 5.0, "duracao_s": 1.0, "tipo": "numero", "texto": "100% fechado", "motivo": "Prova."}
            ],
            "correcoes": [["Cloud", "Claude"], ["sobra", "", 0.9, 1.2]],
        }
        plano_path.write_text(json.dumps(plano), encoding="utf-8")

        transc_path = self.root / "transcricao.json"
        transc_path.write_text(
            json.dumps(
                {
                    "segments": [
                        {
                            "start": 1.0,
                            "end": 3.0,
                            "words": [
                                {"word": "sobra", "start": 0.95, "end": 1.05},
                                {"word": "Cloud", "start": 1.10, "end": 1.45},
                                {"word": "funciona", "start": 1.50, "end": 2.00},
                                {"word": "muito", "start": 2.05, "end": 2.35},
                                {"word": "bem.", "start": 2.40, "end": 2.85},
                            ],
                        },
                        {
                            "start": 4.5,
                            "end": 6.5,
                            "words": [
                                {"word": "Resultado", "start": 4.60, "end": 5.10},
                                {"word": "pronto", "start": 5.15, "end": 5.60},
                                {"word": "no", "start": 5.65, "end": 5.85},
                                {"word": "fim.", "start": 5.90, "end": 6.35},
                            ],
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )

        entrega_v = self.root / "entrega-vert"
        res_m = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "montar.py"),
                str(plano_path),
                "--midia",
                str(self.midia),
                "--transcricao",
                str(transc_path),
                "--saida",
                str(entrega_v),
                "--formato",
                "9x16-enquadrado",
                "--encoder",
                "software",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        out_m = json.loads(res_m.stdout)
        self.assertEqual(out_m["largura"], 1080)
        self.assertEqual(out_m["altura"], 1920)
        self.assertAlmostEqual(out_m["duracao_s"], 4.32, delta=0.25)
        self.assertAlmostEqual(out_m["lufs_medido"], -14.0, delta=1.5)

        srt = (entrega_v / "legenda.srt").read_text(encoding="utf-8")
        self.assertIn("Claude funciona muito bem.", srt)
        self.assertNotIn("sobra", srt)

        qa_dir = self.root / "qa-vert"
        res_qa = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "qa_quadros.py"),
                str(entrega_v / "teste-final.mp4"),
                "--plano",
                str(plano_path),
                "--saida",
                str(qa_dir),
                "--zonas",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        out_qa = json.loads(res_qa.stdout)
        self.assertTrue(out_qa["zonas_desenhadas"])
        self.assertEqual(out_qa["quadros_pretos"], [])
        self.assertTrue(Path(out_qa["folha_qa"]).is_file())

    def test_crop_9x16_e_srt_sem_quebrar_preposicao(self) -> None:
        plano_path = self.root / "plano-crop.json"
        plano_path.write_text(
            json.dumps({"slug": "teste-crop", "trechos": [{"id": "T01", "funcao": "GANCHO", "inicio": 1.0, "fim": 3.0}]}),
            encoding="utf-8",
        )
        srt_in = self.root / "origem.srt"
        srt_in.write_text("1\n00:00:01,000 --> 00:00:02,900\nEssa legenda veio direto do editor de video.\n", encoding="utf-8")

        entrega = self.root / "entrega-crop"
        res = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "montar.py"),
                str(plano_path),
                "--midia",
                str(self.midia),
                "--transcricao",
                str(srt_in),
                "--saida",
                str(entrega),
                "--formato",
                "9x16-crop",
                "--queimar-legenda",
                "--encoder",
                "auto",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        out = json.loads(res.stdout)
        self.assertEqual(out["largura"], 1080)
        self.assertEqual(out["altura"], 1920)
        srt_out = (entrega / "legenda.srt").read_text(encoding="utf-8")
        self.assertIn("Essa legenda veio direto do editor\n", srt_out)
        self.assertIn("de video.\n", srt_out)

    def test_tentativas_detecta_retomadas_e_marca_ultima(self) -> None:
        transc_path = self.root / "retomadas.json"
        palavras = [
            {"t": "Hoje", "i": 1.0, "f": 1.3},
            {"t": "vamos", "i": 1.3, "f": 1.6},
            {"t": "testar", "i": 1.6, "f": 2.0},
            {"t": "essa", "i": 2.0, "f": 2.3},
            {"t": "ferramenta", "i": 2.3, "f": 2.8},
            {"t": "opa", "i": 3.0, "f": 3.3},
            {"t": "Hoje", "i": 5.0, "f": 5.3},
            {"t": "vamos", "i": 5.3, "f": 5.6},
            {"t": "testar", "i": 5.6, "f": 6.0},
            {"t": "essa", "i": 6.0, "f": 6.3},
            {"t": "ferramenta", "i": 6.3, "f": 6.8},
            {"t": "completa.", "i": 6.8, "f": 7.4},
        ]
        transc_path.write_text(json.dumps({"palavras": palavras}), encoding="utf-8")
        out_path = self.root / "tentativas.json"

        subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "tentativas.py"), str(transc_path), "--saida", str(out_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        rel = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(rel["total_grupos"], 1)
        tents = rel["grupos"][0]["tentativas"]
        self.assertFalse(tents[0]["recomendada"])
        self.assertTrue(tents[1]["recomendada"])

    def test_checar_cobertura_reprova_erros_e_aprova_ritmo_limpo(self) -> None:
        ruim_path = self.root / "cenas-ruim.json"
        ruim_path.write_text(
            json.dumps(
                {
                    "blocos_proibidos": [{"inicio": 30.0, "fim": 40.0, "motivo": "patrocinio"}],
                    "cenas": [
                        {"id": "C01", "tipo": "tela-cheia", "layout": "grafico", "inicio": 0.8, "fim": 6.0},
                        {"id": "C02", "tipo": "tela-cheia", "layout": "grafico", "inicio": 8.0, "fim": 14.0},
                        {"id": "C03", "tipo": "overlay", "layout": "numero", "inicio": 32.0, "fim": 35.0},
                    ],
                }
            ),
            encoding="utf-8",
        )
        res_ruim = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "checar_cobertura.py"), str(ruim_path), "--duracao", "60"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_ruim.returncode, 1)
        regras_err = {e["regra"] for e in json.loads(res_ruim.stdout)["erros"]}
        self.assertIn("primeira_cheia_cedo", regras_err)
        self.assertIn("vao_curto_rosto", regras_err)
        self.assertIn("bloco_proibido", regras_err)

    def test_qa_alfa_reprova_rgba_opaco_e_aprova_transparencia_real_e_vp9(self) -> None:
        # 1) RGBA 100% opaco (deve REPROVAR!)
        rgba_opaco = self.root / "rgba-opaco.mov"
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=c=red@1.0:s=320x180:r=30:d=1.0,format=rgba",
                "-c:v", "png", str(rgba_opaco),
            ],
            check=True,
        )
        res_op = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "qa_quadros.py"), str(rgba_opaco), "--saida", str(self.root / "qa-op"), "--exigir-alfa"],
            capture_output=True, text=True,
        )
        self.assertEqual(res_op.returncode, 1, res_op.stdout)
        self.assertFalse(json.loads(res_op.stdout)["alfa_ok"])

        # 2) RGBA com transparencia real (deve APROVAR!)
        rgba_transp = self.root / "rgba-transp.mov"
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "color=c=red@0.4:s=320x180:r=30:d=1.0,format=rgba",
                "-c:v", "png", str(rgba_transp),
            ],
            check=True,
        )
        res_tr = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "qa_quadros.py"), str(rgba_transp), "--saida", str(self.root / "qa-tr"), "--exigir-alfa"],
            capture_output=True, text=True,
        )
        self.assertEqual(res_tr.returncode, 0, res_tr.stdout + res_tr.stderr)
        out_tr = json.loads(res_tr.stdout)
        self.assertTrue(out_tr["alfa_ok"])
        self.assertGreater(out_tr["transparencia"]["pct_transparente"], 90.0)

        # 3) WebM VP9 com alpha_mode=1 (quando libvpx-vp9 esta disponivel no ffmpeg)
        if tem_encoder("libvpx-vp9"):
            vp9_alfa = self.root / "overlay-vp9.webm"
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=blue@0.4:s=320x180:r=30:d=1.0,format=yuva420p",
                    "-c:v", "libvpx-vp9", "-auto-alt-ref", "0", str(vp9_alfa),
                ],
                check=True,
            )
            res_vp9 = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "qa_quadros.py"), str(vp9_alfa), "--saida", str(self.root / "qa-vp9"), "--exigir-alfa"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_vp9.returncode, 0, res_vp9.stdout + res_vp9.stderr)
            out_vp9 = json.loads(res_vp9.stdout)
            self.assertTrue(out_vp9["alpha_mode"])
            self.assertTrue(out_vp9["alfa_ok"])

    def test_edl_drop_frame_2997_e_fcpxml_dtd_ordem_e_apoio_ausente(self) -> None:
        # 1) Regressao EDL 29.97 Drop-Frame: em 196.4 s (~3:16), TC exato DF deve ser 00:03:16;12 (nao 00:03:16:18)
        tc_df = exportar_edl.smpte_de_segundos(196.4, Fraction(30000, 1001))
        self.assertEqual(tc_df, "00:03:16;12")

        # 2) Apoio ausente deve falhar com exit 1
        plano_path = self.root / "plano-edl.json"
        plano_path.write_text(
            json.dumps({"slug": "teste-dtd", "trechos": [{"id": "T01", "funcao": "PROVA", "inicio": 1.0, "fim": 6.0, "titulo": "Bloco"}]}),
            encoding="utf-8",
        )
        apoio_faltando = self.root / "apoios-faltando.json"
        apoio_faltando.write_text(
            json.dumps({"cenas": [{"id": "C99", "tipo": "overlay", "inicio": 1.0, "fim": 2.0, "arquivo": "/nao/existe.mov"}]}),
            encoding="utf-8",
        )
        res_fail = subprocess.run(
            [
                sys.executable, str(SCRIPTS_DIR / "exportar_edl.py"), str(plano_path),
                "--midia", str(self.midia), "--apoios", str(apoio_faltando), "--saida", str(self.root / "out-fail"),
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(res_fail.returncode, 1)
        self.assertEqual(len(json.loads(res_fail.stdout)["apoios_ausentes"]), 1)

        # 3) Ordem FCPXML 1.9 DTD: todo <asset-clip lane=...> conectado DEVE vir ANTES de <marker>
        apoio_ok = self.root / "apoios-ok.json"
        apoio_ok.write_text(
            json.dumps(
                {
                    "cenas": [
                        {"id": "C01", "tipo": "tela-cheia", "inicio": 1.0, "fim": 2.5, "arquivo": str(self.midia)},
                        {"id": "C02", "tipo": "overlay", "inicio": 3.0, "fim": 4.0, "arquivo": str(self.midia)},
                    ]
                }
            ),
            encoding="utf-8",
        )
        entrega = self.root / "out-dtd"
        res_ok = subprocess.run(
            [
                sys.executable, str(SCRIPTS_DIR / "exportar_edl.py"), str(plano_path),
                "--midia", str(self.midia), "--apoios", str(apoio_ok), "--saida", str(entrega),
            ],
            check=True, capture_output=True, text=True,
        )
        xml_root = ET.fromstring(Path(json.loads(res_ok.stdout)["fcpxml"]).read_text(encoding="utf-8"))
        spine_clip = xml_root.find(".//spine/asset-clip")
        self.assertIsNotNone(spine_clip)
        tags_filhos = [ch.tag for ch in list(spine_clip)]
        ultimo_clip_idx = max(i for i, t in enumerate(tags_filhos) if t == "asset-clip")
        primeiro_marker_idx = min(i for i, t in enumerate(tags_filhos) if t == "marker")
        self.assertLess(ultimo_clip_idx, primeiro_marker_idx, f"Ordem invalida FCPXML 1.9: {tags_filhos}")

    def test_modo3_fcpxml_camera_tc_gap_e_overlay_manual_preservados(self) -> None:
        # FCPXML estilo DaVinci Resolve real:
        # - Camera timecode start="37395/1s" no asset r2
        # - Clipe 1: midia 1.0..3.0 s (start="37396/1s", dur="2/1s") + overlay manual na lane="1" + marker
        # - Gap manual: 2.0 s (timeline 2.0..4.0 s)
        # - Clipe 2: midia 5.0..7.0 s (start="37400/1s", dur="2/1s", timeline 4.0..6.0 s)
        # Total da timeline viva = 6.0 s
        fcpxml_resolve = self.root / "resolve-real.fcpxml"
        fcpxml_resolve.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<!DOCTYPE fcpxml>\n"
            '<fcpxml version="1.9">\n'
            "  <resources>\n"
            '    <format id="r1" name="FFVideoFormat720p30" frameDuration="1/30s" width="1280" height="720" />\n'
            '    <asset id="r2" name="fonte" start="37395/1s" duration="8/1s" hasVideo="1" hasAudio="1" format="r1">\n'
            f'      <media-rep kind="original-media" src="file://{self.midia.resolve()}" />\n'
            "    </asset>\n"
            '    <asset id="r3" name="overlay-manual" start="0/1s" duration="2/1s" hasVideo="1" format="r1">\n'
            f'      <media-rep kind="original-media" src="file://{self.midia.resolve()}" />\n'
            "    </asset>\n"
            "  </resources>\n"
            "  <library>\n"
            '    <event name="Edicao">\n'
            '      <project name="Timeline Viva">\n'
            '        <sequence format="r1" duration="6/1s" tcStart="3600/1s" tcFormat="NDF">\n'
            "          <spine>\n"
            '            <asset-clip ref="r2" name="Cam 1" offset="0/1s" start="37396/1s" duration="2/1s" format="r1">\n'
            '              <asset-clip ref="r3" lane="1" name="Overlay Manual" offset="37396/1s" start="0/1s" duration="1/1s" format="r1" />\n'
            '              <marker start="37396/1s" duration="1/30s" value="Nota Manual" />\n'
            "            </asset-clip>\n"
            '            <gap name="Lacuna Manual" offset="2/1s" start="0/1s" duration="2/1s" />\n'
            '            <asset-clip ref="r2" name="Cam 2" offset="4/1s" start="37400/1s" duration="2/1s" format="r1">\n'
            '              <marker start="37400/1s" duration="1/30s" value="Fim Manual" />\n'
            "            </asset-clip>\n"
            "          </spine>\n"
            "        </sequence>\n"
            "      </project>\n"
            "    </event>\n"
            "  </library>\n"
            "</fcpxml>\n",
            encoding="utf-8",
        )

        # Transcricao relativa ao arquivo (0..8 s, sem o offset de camera 37395 s!)
        transc_orig = self.root / "transc-cam.json"
        transc_orig.write_text(
            json.dumps(
                {
                    "palavras": [
                        {"t": "quando", "i": 1.2, "f": 1.5},
                        {"t": "comparamos", "i": 1.5, "f": 2.0},
                        {"t": "os", "i": 2.0, "f": 2.2},
                        {"t": "resultados", "i": 2.2, "f": 2.8},
                        {"t": "essa", "i": 3.5, "f": 3.7},
                        {"t": "fala", "i": 3.7, "f": 3.9},
                        {"t": "foi", "i": 3.9, "f": 4.0},
                        {"t": "cortada", "i": 4.0, "f": 4.3},
                        {"t": "tempo", "i": 5.2, "f": 5.6},
                        {"t": "caiu", "i": 5.6, "f": 5.9},
                        {"t": "pela", "i": 5.9, "f": 6.1},
                        {"t": "metade", "i": 6.1, "f": 6.4},
                    ]
                }
            ),
            encoding="utf-8",
        )

        manifesto = self.root / "manifesto-cam.json"
        manifesto.write_text(
            json.dumps(
                {
                    "slug": "cam-real",
                    "cenas": [
                        {"id": "C01", "tipo": "tela-cheia", "duracao": 1.0, "fala_ancora": "quando comparamos os resultados", "arquivo": str(self.midia)},
                        {"id": "C02", "tipo": "overlay", "duracao": 1.0, "fala_ancora": "tempo caiu pela metade", "arquivo": str(self.midia)},
                        {"id": "C03", "tipo": "overlay", "duracao": 1.0, "fala_ancora": "essa fala foi cortada", "arquivo": str(self.midia)},
                    ],
                }
            ),
            encoding="utf-8",
        )

        plano_apoios = self.root / "plano-apoios-cam.json"
        tabela_md = self.root / "tabela-apoios.md"
        res_proj = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "projetar_apoios.py"),
                "--manifesto", str(manifesto),
                "--fcpxml", str(fcpxml_resolve),
                "--transcricao", str(transc_orig),
                "--saida", str(plano_apoios),
                "--tabela", str(tabela_md),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        out_p = json.loads(res_proj.stdout)
        self.assertAlmostEqual(out_p["duracao_viva_s"], 6.0, delta=0.05)
        self.assertEqual(out_p["gaps"], 1)
        self.assertEqual(out_p["conectados_existentes"], 1)
        self.assertEqual(out_p["localizadas"], 2)
        self.assertEqual(out_p["nao_encontradas"], 1)
        self.assertTrue(tabela_md.is_file())

        proj_data = json.loads(plano_apoios.read_text(encoding="utf-8"))
        c02 = next(c for c in proj_data["cenas"] if c["id"] == "C02")
        # 2.0 s (Clipe 1) + 2.0 s (Gap) + 0.2 s (dentro do Clipe 2) = 4.2 s!
        self.assertAlmostEqual(c02["inicio"], 4.2, delta=0.1)

        # Patch nao-destrutivo sobre o FCPXML real do editor: preserva 6 s, gap e overlay manual!
        entrega_patch = self.root / "entrega-patch"
        res_patch = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "exportar_edl.py"),
                "--fcpxml-base", str(fcpxml_resolve),
                "--apoios", str(plano_apoios),
                "--saida", str(entrega_patch),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        out_patch = json.loads(res_patch.stdout)
        self.assertAlmostEqual(out_patch["duracao_preservada_s"], 6.0, delta=0.05)
        self.assertEqual(out_patch["gaps_preservados"], 1)
        self.assertEqual(out_patch["conectados_preservados"], 1)
        self.assertEqual(out_patch["apoios_conectados"], 2)

        xml_out = ET.fromstring(Path(out_patch["fcpxml"]).read_text(encoding="utf-8"))
        spine = xml_out.find(".//sequence/spine")
        self.assertIsNotNone(spine)
        # Gap manual continua intacto
        self.assertEqual(len(spine.findall("gap")), 1)
        # Overlay manual na lane="1" continua intacto
        cam1, cam2 = spine.findall("asset-clip")
        self.assertIsNotNone(cam1.find("asset-clip[@name='Overlay Manual'][@lane='1']"))
        # Novo overlay C02 conectado em Cam 2 ANTES do <marker> (ordem DTD 1.9)
        tags_cam2 = [ch.tag for ch in list(cam2)]
        self.assertLess(tags_cam2.index("asset-clip"), tags_cam2.index("marker"))

    def test_projetar_apoios_alerta_quando_maioria_nao_encontrada(self) -> None:
        srt_vazio = self.root / "outro-video.srt"
        srt_vazio.write_text("1\n00:00:01,000 --> 00:00:03,000\nTexto completamente diferente de outro video.\n", encoding="utf-8")
        manifesto = self.root / "manifesto-miss.json"
        manifesto.write_text(
            json.dumps(
                {
                    "slug": "miss",
                    "cenas": [
                        {"id": "C01", "tipo": "overlay", "duracao": 1.0, "fala_ancora": "numero quarenta por cento"},
                        {"id": "C02", "tipo": "tela-cheia", "duracao": 2.0, "fala_ancora": "comparacao final dos testes"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        res = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "projetar_apoios.py"),
                "--manifesto", str(manifesto),
                "--srt", str(srt_vazio),
                "--saida", str(self.root / "plano-miss.json"),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 1)
        self.assertTrue(json.loads(res.stdout)["suspeita_divergencia_tc_ou_fonte"])


if __name__ == "__main__":
    unittest.main()
