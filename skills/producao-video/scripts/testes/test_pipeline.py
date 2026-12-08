#!/usr/bin/env python3
"""Testes end-to-end dos scripts de corte-resumo usando midia sintetica via ffmpeg."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS_DIR))

import bordas  # noqa: E402
import exportar_edl  # noqa: E402
import montar  # noqa: E402
import qa_quadros  # noqa: E402


def criar_midia_sintetica(destino: Path) -> None:
    """Cria MP4 1280x720 30fps de 8 s com dois blocos de audio (fala) separados por silencio:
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


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = tempfile.TemporaryDirectory(prefix="corte-resumo-test-")
        cls.root = Path(cls.tmp.name)
        cls.midia = cls.root / "fonte.mp4"
        criar_midia_sintetica(cls.midia)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.tmp.cleanup()

    def test_bordas_detecta_e_corrige_cabeca_cauda_e_silencio(self) -> None:
        plano_path = self.root / "plano-bordas.json"
        plano = {
            "slug": "teste-bordas",
            "tese": "Testar bordas por forma de onda",
            "fps": 30,
            "trechos": [
                # Corte propositalmente no meio dos tons: 1.5 (cabeca cortada) e 2.6 (cauda cortada)
                {"id": "T01", "funcao": "GANCHO", "inicio": 1.50, "fim": 2.60, "titulo": "Bloco 1"},
                # Corte com silencio longo demais antes (3.6 -> 4.5 = 0.9 s) e depois (6.5 -> 7.4 = 0.9 s)
                {"id": "T02", "funcao": "CONCLUSAO", "inicio": 3.60, "fim": 7.40, "titulo": "Bloco 2"},
            ],
        }
        plano_path.write_text(json.dumps(plano), encoding="utf-8")

        # 1) Sem corrigir: deve retornar exit 1 (cabeca/cauda cortadas em T01)
        res_check = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "bordas.py"), str(plano_path), "--midia", str(self.midia)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_check.returncode, 1, res_check.stdout + res_check.stderr)
        dados_check = json.loads((self.root / "bordas.json").read_text(encoding="utf-8"))
        estados_t01 = {b["tipo"]: b["antes"]["estado"] for b in dados_check["bordas"] if b["trecho_id"] == "T01"}
        self.assertEqual(estados_t01["in"], "cabeca-cortada")
        self.assertEqual(estados_t01["out"], "cauda-cortada")

        # 2) Com --corrigir: deve ajustar T01 para o silencio fora do tom e aparar silencio longo de T02
        res_fix = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "bordas.py"),
                str(plano_path),
                "--midia",
                str(self.midia),
                "--corrigir",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_fix.returncode, 0, res_fix.stdout + res_fix.stderr)
        corrigido = json.loads(plano_path.read_text(encoding="utf-8"))
        t01, t02 = corrigido["trechos"]
        self.assertLessEqual(t01["inicio"], 1.02)
        self.assertGreaterEqual(t01["fim"], 2.98)
        self.assertGreater(t02["inicio"], 4.20)
        self.assertLess(t02["fim"], 6.80)

        lista = (self.root / "lista-escuta.md").read_text(encoding="utf-8")
        self.assertIn("Lista de escuta", lista)
        self.assertIn("T01", lista)

    def test_montar_srt_e_video_formatos_e_qa_e_edl(self) -> None:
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
                {
                    "trecho_id": "T02",
                    "fonte_s": 5.0,
                    "duracao_s": 1.0,
                    "tipo": "numero",
                    "texto": "100% fechado",
                    "motivo": "Comprova a conclusao.",
                }
            ],
            "correcoes": [
                ["Cloud", "Claude"],
                ["sobra", "", 0.9, 1.2],
            ],
        }
        plano_path.write_text(json.dumps(plano), encoding="utf-8")

        transc_path = self.root / "transcricao.json"
        transc = {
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
        transc_path.write_text(json.dumps(transc), encoding="utf-8")

        # 1) Montar 9x16-enquadrado + SRT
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
        self.assertIsNotNone(out_m["lufs_medido"])
        self.assertAlmostEqual(out_m["lufs_medido"], -14.0, delta=1.5)

        srt = (entrega_v / "legenda.srt").read_text(encoding="utf-8")
        self.assertIn("Claude funciona muito bem.", srt)
        self.assertNotIn("sobra", srt)
        self.assertIn("Resultado pronto no fim.", srt)

        # 2) QA visual com zonas seguras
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

        # 3) Exportacao EDL + FCPXML
        res_edl = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "exportar_edl.py"),
                str(plano_path),
                "--midia",
                str(self.midia),
                "--saida",
                str(entrega_v),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        out_edl = json.loads(res_edl.stdout)
        edl_txt = Path(out_edl["edl"]).read_text(encoding="utf-8")
        self.assertIn("TITLE: teste-final", edl_txt)
        self.assertIn("DESTAQUE [numero]: 100% fechado", edl_txt)

        xml_root = ET.fromstring(Path(out_edl["fcpxml"]).read_text(encoding="utf-8"))
        self.assertEqual(xml_root.tag, "fcpxml")
        clips = xml_root.findall(".//asset-clip")
        self.assertEqual(len(clips), 2)
        markers = xml_root.findall(".//marker")
        self.assertGreaterEqual(len(markers), 3)  # 2 de funcao + 1 de destaque

    def test_crop_9x16_queimar_legenda_e_srt_como_entrada(self) -> None:
        plano_path = self.root / "plano-crop.json"
        plano = {
            "slug": "teste-crop",
            "tese": "Testar crop 9x16 e entrada via SRT",
            "fps": 30,
            "trechos": [
                {"id": "T01", "funcao": "GANCHO", "inicio": 1.0, "fim": 3.0, "titulo": "Bloco unico"},
            ],
        }
        plano_path.write_text(json.dumps(plano), encoding="utf-8")

        srt_in = self.root / "origem.srt"
        srt_in.write_text(
            "1\n00:00:01,000 --> 00:00:02,900\nEssa legenda veio direto do editor de video.\n",
            encoding="utf-8",
        )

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
                "--crop-x",
                "0.5",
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
        self.assertTrue((entrega / "teste-crop.mp4").is_file())
        srt_out = (entrega / "legenda.srt").read_text(encoding="utf-8")
        # Nao deve terminar linha na preposicao fraca "de"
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
            {"t": "de", "i": 3.4, "f": 3.6},
            {"t": "novo", "i": 3.6, "f": 4.0},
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
        self.assertEqual(len(tents), 2)
        self.assertFalse(tents[0]["recomendada"])
        self.assertTrue(tents[1]["recomendada"])
        self.assertAlmostEqual(tents[1]["inicio_s"], 5.0, delta=0.1)

    def test_checar_cobertura_reprova_erros_e_aprova_ritmo_limpo(self) -> None:
        ruim_path = self.root / "cenas-ruim.json"
        ruim = {
            "blocos_proibidos": [{"inicio": 30.0, "fim": 40.0, "motivo": "patrocinio"}],
            "cenas": [
                {"id": "C01", "tipo": "tela-cheia", "layout": "grafico", "inicio": 0.8, "fim": 6.0},
                {"id": "C02", "tipo": "tela-cheia", "layout": "grafico", "inicio": 8.0, "fim": 14.0},
                {"id": "C03", "tipo": "overlay", "layout": "numero", "inicio": 32.0, "fim": 35.0},
            ],
        }
        ruim_path.write_text(json.dumps(ruim), encoding="utf-8")
        res_ruim = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "checar_cobertura.py"), str(ruim_path), "--duracao", "60"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_ruim.returncode, 1)
        rel_ruim = json.loads(res_ruim.stdout)
        regras_err = {e["regra"] for e in rel_ruim["erros"]}
        self.assertIn("primeira_cheia_cedo", regras_err)
        self.assertIn("vao_curto_rosto", regras_err)
        self.assertIn("bloco_proibido", regras_err)
        self.assertTrue(any(a["regra"] == "layout_repetido" for a in rel_ruim["avisos"]))

        bom_path = self.root / "cenas-bom.json"
        bom = {
            "cenas": [
                {"id": "C01", "tipo": "tela-cheia", "layout": "grafico", "inicio": 2.5, "fim": 10.0},
                {"id": "C02", "tipo": "overlay", "layout": "numero", "inicio": 12.0, "fim": 14.0},
                {"id": "C03", "tipo": "tela-cheia", "layout": "comparacao", "inicio": 16.0, "fim": 24.0},
            ]
        }
        bom_path.write_text(json.dumps(bom), encoding="utf-8")
        res_bom = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "checar_cobertura.py"), str(bom_path), "--duracao", "60"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_bom.returncode, 0, res_bom.stdout)

    def test_fcpxml_multifaixa_e_qa_exigir_alfa(self) -> None:
        # Cria um overlay sintetico com canal alfa real (qtrle / rgba) e testa --exigir-alfa
        overlay_mov = self.root / "overlay-alfa.mov"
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
                "color=c=red@0.5:s=640x360:r=30:d=1.5,format=rgba",
                "-c:v",
                "png",
                str(overlay_mov),
            ],
            check=True,
        )

        # MP4 opaco deve reprovar em --exigir-alfa
        res_opaco = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "qa_quadros.py"),
                str(self.midia),
                "--saida",
                str(self.root / "qa-opaco"),
                "--exigir-alfa",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_opaco.returncode, 1)
        self.assertFalse(json.loads(res_opaco.stdout)["alfa_ok"])

        # MOV com alfa deve aprovar em --exigir-alfa
        res_alfa = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "qa_quadros.py"),
                str(overlay_mov),
                "--saida",
                str(self.root / "qa-alfa"),
                "--exigir-alfa",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_alfa.returncode, 0, res_alfa.stdout + res_alfa.stderr)
        self.assertTrue(json.loads(res_alfa.stdout)["alfa_ok"])

        # FCPXML multi-faixa com V1 + V3 (tela-cheia) + V4 (overlay)
        plano_path = self.root / "plano-multi.json"
        plano_path.write_text(
            json.dumps(
                {
                    "slug": "teste-multi",
                    "trechos": [{"id": "T01", "funcao": "PROVA", "inicio": 1.0, "fim": 6.0, "titulo": "Bloco"}],
                }
            ),
            encoding="utf-8",
        )
        apoios_path = self.root / "apoios-multi.json"
        apoios_path.write_text(
            json.dumps(
                {
                    "cenas": [
                        {"id": "C01", "tipo": "tela-cheia", "inicio": 1.0, "fim": 2.5, "arquivo": str(self.midia)},
                        {"id": "C02", "tipo": "overlay", "inicio": 3.0, "fim": 4.2, "arquivo": str(overlay_mov)},
                    ]
                }
            ),
            encoding="utf-8",
        )
        entrega_m = self.root / "entrega-multi"
        res_edl = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "exportar_edl.py"),
                str(plano_path),
                "--midia",
                str(self.midia),
                "--apoios",
                str(apoios_path),
                "--saida",
                str(entrega_m),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        out_edl = json.loads(res_edl.stdout)
        self.assertEqual(out_edl["apoios_conectados"], 2)
        xml_root = ET.fromstring(Path(out_edl["fcpxml"]).read_text(encoding="utf-8"))
        lanes = {el.attrib.get("lane") for el in xml_root.findall(".//asset-clip") if "lane" in el.attrib}
        self.assertEqual(lanes, {"2", "3"})


if __name__ == "__main__":
    unittest.main()
