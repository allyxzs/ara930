#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) a partir da saída
REAL de `./bin/ara930 demo` — contagens parseadas na hora.
Cena: cabine de locomotiva — janela com trilhos, manômetros, sinal de
supervisão e a alavanca de freio grande; no GIF o freio é puxado e o
sinal fecha no vermelho. Simulação rotulada, como no resto do agente."""
import math
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
L, A = 820, 460
FD = "/usr/share/fonts/truetype/dejavu/"


def fonte(nome, tam):
    return ImageFont.truetype(FD + nome, tam)


SERIF_B = lambda t: fonte("DejaVuSerif-Bold.ttf", t)  # noqa: E731
SERIF = lambda t: fonte("DejaVuSerif.ttf", t)  # noqa: E731
MONO = lambda t: fonte("DejaVuSansMono.ttf", t)  # noqa: E731
MONO_B = lambda t: fonte("DejaVuSansMono-Bold.ttf", t)  # noqa: E731


def ler_demo():
    saida = subprocess.run([str(RAIZ / "bin" / "ara930"), "demo"],
                           capture_output=True, text=True, check=True, cwd=RAIZ).stdout
    dados = {}
    for chave in ("permitir", "pedir_aprovacao", "bloquear", "total_acoes"):
        m = re.search(rf"^{chave}: (\d+)", saida, re.M)
        if not m:
            sys.exit(f"demo inesperada: sem {chave}")
        dados[chave] = int(m.group(1))
    m = re.search(r"^gasto_permitido: ([\d.]+)", saida, re.M)
    dados["gasto"] = float(m.group(1))
    m = re.search(r"^sinal_supervisao: (\w+)", saida, re.M)
    dados["sinal"] = m.group(1)
    return dados


def manometro(d, cx, cy, r, fracao, rotulo, valor):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(138, 109, 59),
              outline=(74, 58, 26), width=3)
    d.ellipse([cx - r + 9, cy - r + 9, cx + r - 9, cy + r - 9],
              fill=(244, 234, 210), outline=(201, 180, 138), width=2)
    for i in range(11):
        ang = math.radians(-120 + i * 24)
        x1, y1 = cx + math.sin(ang) * (r - 18), cy - math.cos(ang) * (r - 18)
        x2, y2 = cx + math.sin(ang) * (r - 11), cy - math.cos(ang) * (r - 11)
        d.line([(x1, y1), (x2, y2)], fill=(94, 69, 31), width=2)
    ang = math.radians(-120 + 240 * max(0.0, min(1.0, fracao)))
    d.line([(cx, cy), (cx + math.sin(ang) * (r - 22), cy - math.cos(ang) * (r - 22))],
           fill=(176, 58, 46), width=5)
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(94, 69, 31))
    d.text((cx, cy + r - 26), valor, font=MONO_B(13), fill=(74, 58, 26), anchor="mm")
    d.text((cx, cy + r + 14), rotulo, font=MONO(11), fill=(184, 168, 136), anchor="mm")


def cena(dados, freio=0.0):
    """freio: 0 = solto, 1 = puxado até o fim."""
    img = Image.new("RGB", (L, A), (32, 38, 43))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((30, 16), "ARA 930 · Cabine de Autonomia", font=SERIF_B(25), fill=(232, 220, 192))
    d.text((30, 50), "Autonomia Controlada — simulação, não controla agentes reais",
           font=SERIF(14), fill=(184, 168, 136))
    # janela frontal com trilhos convergindo
    d.rounded_rectangle([30, 84, 430, 268], 70, fill=(157, 184, 196),
                        outline=(44, 52, 59), width=10)
    d.ellipse([348, 104, 392, 148], fill=(242, 217, 140))
    d.polygon([(36, 196), (424, 196), (424, 262), (36, 262)], fill=(108, 122, 90))
    for i in range(6):  # dormentes
        y = 262 - i * 12
        meia = 130 - i * 17
        d.line([(230 - meia, y), (230 + meia, y)], fill=(60, 44, 28), width=5)
    d.line([(120, 262), (216, 196)], fill=(216, 216, 216), width=4)
    d.line([(340, 262), (244, 196)], fill=(216, 216, 216), width=4)
    d.rectangle([44, 236, 330, 258], fill=(232, 220, 192, 220))
    d.text((52, 241), "trilhos: notas · relatorios", font=MONO(13), fill=(32, 38, 43))
    # painel: manômetros
    manometro(d, 110, 348, 62, dados["gasto"] / 200.0, "ORÇAMENTO DIA",
              f"{dados['gasto']:.0f}/200")
    manometro(d, 262, 348, 62, dados["permitir"] / dados["total_acoes"],
              "AÇÕES PERMITIDAS", f"{dados['permitir']}/{dados['total_acoes']}")
    # sinal de supervisão
    d.rounded_rectangle([452, 96, 532, 268], 14, fill=(16, 20, 26),
                        outline=(57, 67, 76), width=3)
    d.text((492, 110), "SINAL", font=MONO(11), fill=(184, 168, 136), anchor="mm")
    cores = {"vermelho": (216, 64, 46), "amarelo": (232, 168, 28), "verde": (53, 163, 92)}
    ativo = "vermelho" if freio > 0.6 else dados["sinal"]
    for i, nome in enumerate(("vermelho", "amarelo", "verde")):
        cy = 140 + i * 48
        cor = cores[nome] if nome == ativo else (44, 52, 59)
        if nome == ativo:
            d.ellipse([492 - 26, cy - 26, 492 + 26, cy + 26], fill=cor + (70,))
        d.ellipse([492 - 19, cy - 19, 492 + 19, cy + 19], fill=cor,
                  outline=(0, 0, 0), width=3)
    # alavanca de freio grande
    bx, by = 640, 300  # pivô
    ang = math.radians(-26 + 52 * freio)
    hx, hy = bx + math.sin(ang) * 168, by - math.cos(ang) * 168
    d.rounded_rectangle([bx - 34, 120, bx + 34, 330], 10, fill=(16, 20, 26),
                        outline=(57, 67, 76), width=3)
    d.text((bx, 104), "FREIO", font=SERIF_B(17), fill=(232, 220, 192), anchor="mm")
    d.line([(bx, by), (hx, hy)], fill=(138, 146, 154), width=16)
    d.ellipse([hx - 27, hy - 27, hx + 27, hy + 27], fill=(176, 58, 46),
              outline=(110, 31, 22), width=4)
    d.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=(94, 69, 31),
              outline=(0, 0, 0), width=2)
    estado = "FREIO ACIONADO — tudo bloqueado" if freio > 0.6 else "freio solto"
    d.text((bx, 356), estado, font=MONO_B(14),
           fill=(224, 101, 90) if freio > 0.6 else (184, 168, 136), anchor="mm")
    # contagens do turno
    d.text((452, 300), f"permitir {dados['permitir']} · aprovação "
           f"{dados['pedir_aprovacao']} · bloquear {dados['bloquear']}",
           font=MONO_B(15), fill=(232, 220, 192))
    d.text((452, 328), "nível 2 · supervisionado", font=MONO(13), fill=(184, 168, 136))
    d.text((30, A - 28), "quem manda é o maquinista · só nesta máquina · 127.0.0.1:9300",
           font=MONO(12), fill=(184, 168, 136))
    return img


def main():
    dados = ler_demo()
    cena(dados).save(RAIZ / "assets" / "print.png")
    quadros = []
    for i in range(14):
        # segura solto, puxa o freio, segura acionado
        if i < 4:
            freio = 0.0
        elif i < 10:
            t = (i - 3) / 6
            freio = t * t * (3 - 2 * t)  # smoothstep
        else:
            freio = 1.0
        quadros.append(cena(dados, freio))
    quadros[0].save(RAIZ / "assets" / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=380, loop=0)
    print("assets gerados: print.png e demo.gif (14 quadros)")


if __name__ == "__main__":
    main()
