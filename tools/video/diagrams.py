# -*- coding: utf-8 -*-
"""Quick Start「E2E の歴史」5ページ用の説明図を生成する。

使い方（リポジトリ直下で）:
    .venv/bin/python tools/video/diagrams.py

出力: docs/quick/img/e2e/*.png
ページ本文と、1分解説動画（tools/video/scripts.py）の両方で使います。
"""
import math
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/quick/img/e2e"
OUT.mkdir(parents=True, exist_ok=True)

FONT_B = "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc"
FONT_R = "/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc"

W = 1600
GREEN, LGREEN = (46, 125, 50), (232, 245, 233)
ORANGE, LORANGE = (230, 81, 0), (255, 243, 224)
BLUE, LBLUE = (21, 101, 192), (227, 242, 253)
DARK, GRAY, LGRAY = (33, 37, 41), (110, 118, 114), (241, 243, 242)
LINE = (200, 208, 203)


def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def canvas(h):
    im = Image.new("RGB", (W, h), "white")
    return im, ImageDraw.Draw(im)


def fit(d, text, size, width, bold=True, min_size=16):
    f = font(size, bold)
    while size > min_size and d.textlength(text, font=f) > width:
        size -= 1
        f = font(size, bold)
    return f


def label(d, x, y, text, size=30, fill=DARK, bold=True, anchor="lm", width=None):
    f = fit(d, text, size, width, bold) if width else font(size, bold)
    d.text((x, y), text, font=f, fill=fill, anchor=anchor)


def lines_block(d, cx, cy, rows, width):
    """rows: [(text, size, bold, color), ...] を中央揃えで縦に並べる。"""
    fonts = [fit(d, t, s, width, b) for t, s, b, _ in rows]
    heights = [int(f.size * 1.42) for f in fonts]
    y = cy - sum(heights) / 2
    for (t, _, _, c), f, h in zip(rows, fonts, heights):
        d.text((cx, y + h / 2), t, font=f, fill=c, anchor="mm")
        y += h


def box(d, x0, y0, x1, y1, rows, fill=LGREEN, outline=GREEN, radius=18, width=4):
    """rows は文字列（太字1行）か [(text, size, bold, color), ...]。"""
    d.rounded_rectangle((x0, y0, x1, y1), radius, fill=fill, outline=outline, width=width)
    if isinstance(rows, str):
        rows = [(rows, 34, True, DARK)]
    lines_block(d, (x0 + x1) / 2, (y0 + y1) / 2, rows, (x1 - x0) - 32)


def arrow(d, x0, y0, x1, y1, color=GRAY, width=8, head=20):
    ang = math.atan2(y1 - y0, x1 - x0)
    c, s = math.cos(ang), math.sin(ang)
    bx, by = x1 - head * 1.7 * c, y1 - head * 1.7 * s
    d.line((x0, y0, bx, by), fill=color, width=width)
    d.polygon([(x1, y1), (bx + head * s, by - head * c), (bx - head * s, by + head * c)], fill=color)


def save(im, name):
    im.save(OUT / name, optimize=True)
    print("  ", (OUT / name).relative_to(ROOT), im.size)


# ---------------------------------------------------------------- 1. 従来方式と E2E
def e2e_vs_modular():
    im, d = canvas(600)
    label(d, 60, 48, "従来の方式（モジュール型）", 38)
    label(d, 600, 50, "人が処理を分けて、ルールを設計する", 28, GRAY, False)
    xs = [(80, 300), (350, 610), (660, 920), (970, 1230), (1280, 1520)]
    mods = [("認識", "車線や物体を見つける"), ("判断", "走る経路を決める"), ("制御", "ハンドル角を計算する")]
    box(d, xs[0][0], 95, xs[0][1], 235, "カメラ画像", LBLUE, BLUE)
    for (x0, x1), (h, s) in zip(xs[1:4], mods):
        box(d, x0, 95, x1, 235, [(h, 36, True, DARK), (s, 24, False, GRAY)], LGRAY, GRAY)
    box(d, xs[4][0], 95, xs[4][1], 235, "ハンドル操作", LORANGE, ORANGE)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 6, 165, b - 6, 165)

    d.line((60, 296, W - 60, 296), fill=LINE, width=3)

    label(d, 60, 348, "E2E（End to End）方式", 38, GREEN)
    label(d, 530, 350, "入力から出力まで、1つのニューラルネットワークが学ぶ", 28, GRAY, False)
    box(d, 80, 400, 300, 540, "カメラ画像", LBLUE, BLUE)
    box(d, 350, 400, 1230, 540, [("ニューラルネットワーク（CNN）", 38, True, GREEN),
                                 ("人の運転をお手本に、画像からハンドル操作を直接学ぶ", 26, False, DARK)])
    box(d, 1280, 400, 1520, 540, "ハンドル操作", LORANGE, ORANGE)
    arrow(d, 306, 470, 344, 470)
    arrow(d, 1236, 470, 1274, 470)
    save(im, "e2e_vs_modular.png")


# ---------------------------------------------------------------- 2. DAVE-2 のネットワーク
def dave2_network():
    im, d = canvas(620)
    cy = 290
    box(d, 50, 180, 300, 400, [("カメラ画像", 34, True, DARK), ("66×200 ピクセル", 26, False, DARK),
                               ("（YUV 3チャンネル）", 22, False, GRAY)], LBLUE, BLUE)
    arrow(d, 306, cy, 346, cy)

    # 正規化
    d.rounded_rectangle((352, 170, 412, 410), 10, fill=LGRAY, outline=GRAY, width=4)
    label(d, 382, 118, "正規化", 30, anchor="mm")
    label(d, 382, 446, "1層", 26, GRAY, False, "mm")
    arrow(d, 418, cy, 458, cy)

    # 畳み込み 5 層
    x = 466
    for i, h in enumerate([270, 236, 202, 168, 146]):
        shade = (200 - i * 26, 230 - i * 14, 201 - i * 26)
        d.rounded_rectangle((x, cy - h / 2, x + 72, cy + h / 2), 10, fill=shade, outline=GREEN, width=4)
        x += 72 + 22
    conv_c = (466 + x - 22) / 2
    label(d, conv_c, 104, "畳み込み層 ×5", 34, GREEN, anchor="mm")
    label(d, conv_c, 462, "5×5 を3層 ＋ 3×3 を2層", 26, DARK, False, "mm")
    label(d, conv_c, 498, "画像から「道路の特徴」を取り出す", 24, GRAY, False, "mm")
    arrow(d, x - 14, cy, x + 28, cy)

    # 全結合 3 層
    x += 38
    fx0 = x
    for h in [210, 150, 90]:
        d.rounded_rectangle((x, cy - h / 2, x + 46, cy + h / 2), 10, fill=LORANGE, outline=ORANGE, width=4)
        x += 46 + 26
    fc_c = (fx0 + x - 26) / 2
    label(d, fc_c, 104, "全結合層 ×3", 34, ORANGE, anchor="mm")
    label(d, fc_c, 462, "特徴から", 26, DARK, False, "mm")
    label(d, fc_c, 498, "操作を計算する", 26, DARK, False, "mm")
    arrow(d, x - 18, cy, x + 26, cy)

    box(d, x + 34, 200, 1550, 380, [("出力", 26, False, GRAY), ("ハンドル操作", 36, True, DARK),
                                   ("旋回半径の逆数 1/r", 24, False, GRAY)], LORANGE, ORANGE)

    d.rounded_rectangle((50, 540, 1550, 606), 16, fill=LGREEN)
    label(d, W / 2, 573, "合計 9層　／　パラメータ 約25万個　／　結合 約2,700万", 34, GREEN, anchor="mm")
    save(im, "dave2_network.png")


# ---------------------------------------------------------------- 3. DAVE-2 のデータ収集
def dave2_cameras():
    im, d = canvas(600)
    label(d, 60, 50, "学習するとき（データ集め）", 36)
    ys = [(100, 172), (190, 262), (280, 352), (370, 442)]
    names = [("左カメラ", LORANGE, ORANGE), ("中央カメラ", LGREEN, GREEN), ("右カメラ", LORANGE, ORANGE),
             ("人のハンドル操作", LBLUE, BLUE)]
    for (y0, y1), (t, fl, ol) in zip(ys, names):
        box(d, 60, y0, 360, y1, [(t, 30, True, DARK)], fl, ol)
        arrow(d, 366, (y0 + y1) / 2, 468, 271 + ((y0 + y1) / 2 - 271) * 0.35)
    box(d, 474, 170, 920, 372, [("CNN を学習", 38, True, GREEN), ("約72時間分の走行データ", 26, False, DARK),
                                ("画像 → 人のハンドル操作をまねる", 24, False, GRAY)])
    d.rounded_rectangle((60, 470, 920, 580), 16, fill=LORANGE)
    label(d, 490, 506, "左右のカメラ ＝「コースからずれたとき」の見え方", 28, ORANGE, anchor="mm", width=820)
    label(d, 490, 546, "中央へ戻る操作を正解にして、復帰のしかたも学ばせる", 26, DARK, False, "mm", 820)

    d.line((960, 40, 960, 580), fill=LINE, width=3)

    label(d, 1000, 50, "走るとき", 36)
    box(d, 1030, 100, 1520, 190, "中央カメラ 1台だけ")
    arrow(d, 1275, 196, 1275, 246)
    box(d, 1030, 252, 1520, 372, [("学習した CNN", 36, True, GREEN), ("車載コンピュータで毎秒30フレーム", 24, False, DARK)])
    arrow(d, 1275, 378, 1275, 428)
    box(d, 1030, 434, 1520, 524, "ハンドル操作", LORANGE, ORANGE)
    save(im, "dave2_cameras.png")


# ---------------------------------------------------------------- 4. 年表（ページごとに現在地を強調）
TIMELINE = [
    ("1989", "ALVINN", ["ニューラルネットが", "実車を操舵"]),
    ("2004", "DAVE", ["RCカーで", "E2E を実験"]),
    ("2016", "DAVE-2", ["実車の公道走行で", "E2E を実証"]),
    ("2016", "Donkey Car", ["誰でも作れる", "AI RCカー"]),
    ("2019", "JetBot", ["Jetson Nano の", "AI ロボット"]),
    ("2019", "JetRacer", ["高速で走る", "AI レースカー"]),
    ("2022〜", "BEVFormer〜", ["鳥瞰図（BEV）と", "Transformer"]),
]


def timeline(key, highlight):
    im, d = canvas(400)
    xs = [118 + i * 227 for i in range(len(TIMELINE))]
    y = 170
    d.line((xs[0], y, xs[-1] + 60, y), fill=LINE, width=8)
    arrow(d, xs[-1] + 40, y, xs[-1] + 92, y, LINE, 8, 18)
    for i, (x, (year, name, desc)) in enumerate(zip(xs, TIMELINE)):
        on = i in highlight
        if on:
            d.rounded_rectangle((x - 104, 22, x + 104, 384), 20, fill=LGREEN)
            d.ellipse((x - 26, y - 26, x + 26, y + 26), fill=GREEN)
        else:
            d.ellipse((x - 17, y - 17, x + 17, y + 17), fill="white", outline=GRAY, width=6)
        label(d, x, 96, year, 38 if on else 32, GREEN if on else GRAY, anchor="mm")
        label(d, x, 240, name, 34, GREEN if on else DARK, anchor="mm", width=196)
        for k, t in enumerate(desc):
            label(d, x, 296 + k * 36, t, 24, DARK if on else GRAY, False, "mm", 196)
    save(im, f"timeline_{key}.png")


# ---------------------------------------------------------------- 5. Donkey Car の3ステップ
def donkey_loop():
    im, d = canvas(600)
    cards = [("①", "人が運転する", ["カメラ画像と一緒に", "ハンドル・アクセルの", "操作を記録する"]),
             ("②", "AI が学習する", ["「この景色のときは", "この操作」という関係を", "ニューラルネットが覚える"]),
             ("③", "AI が運転する", ["カメラ画像だけを見て", "人と同じように", "ハンドルとアクセルを操作"])]
    xs = [(60, 500), (580, 1020), (1100, 1540)]
    for (x0, x1), (num, head, desc) in zip(xs, cards):
        d.rounded_rectangle((x0, 50, x1, 410), 22, fill=LGREEN, outline=GREEN, width=4)
        d.ellipse((x0 + 26, 76, x0 + 98, 148), fill=GREEN)
        label(d, x0 + 62, 112, num[0], 42, "white", anchor="mm")
        label(d, x0 + 118, 112, head, 38, GREEN, width=x1 - x0 - 140)
        for k, t in enumerate(desc):
            label(d, (x0 + x1) / 2, 226 + k * 52, t, 30, DARK, False, "mm", x1 - x0 - 40)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 10, 230, b - 10, 230, GREEN, 10, 22)
    d.rounded_rectangle((60, 458, 1540, 568), 18, fill=LGRAY)
    label(d, W / 2, 492, "Donkey Car の中身", 26, GRAY, anchor="mm")
    label(d, W / 2, 534, "市販のRCカー ＋ Raspberry Pi ＋ カメラ ＋ サーボドライバ ＋ 3Dプリント部品", 32, DARK,
          anchor="mm", width=1420)
    save(im, "donkey_loop.png")


# ---------------------------------------------------------------- 6. JetBot の衝突回避
def jetbot_collision():
    im, d = canvas(600)
    box(d, 60, 170, 330, 330, [("カメラ画像", 36, True, DARK), ("JetBot の目", 24, False, GRAY)], LBLUE, BLUE)
    arrow(d, 336, 250, 392, 250)
    box(d, 398, 150, 830, 350, [("CNN で画像を分類", 36, True, GREEN), ("（AlexNet を再学習）", 26, False, DARK),
                                ("「進める」か「進めない」か", 26, False, GRAY)])
    arrow(d, 836, 215, 916, 140)
    arrow(d, 836, 285, 916, 360)
    box(d, 922, 70, 1220, 200, [("free", 30, True, GREEN), ("進める", 32, True, DARK)])
    box(d, 922, 300, 1220, 430, [("blocked", 30, True, ORANGE), ("進めない", 32, True, DARK)], LORANGE, ORANGE)
    arrow(d, 1226, 135, 1282, 135)
    arrow(d, 1226, 365, 1282, 365)
    box(d, 1288, 70, 1540, 200, "まっすぐ進む", LGRAY, GRAY)
    box(d, 1288, 300, 1540, 430, "向きを変える", LGRAY, GRAY)
    d.rounded_rectangle((60, 478, 1540, 574), 18, fill=LGREEN)
    label(d, W / 2, 526, "自分で撮った「進める場所」「進めない場所」の写真を学習させると、ぶつからずに走れる",
          30, GREEN, anchor="mm", width=1420)
    save(im, "jetbot_collision.png")


# ---------------------------------------------------------------- 7. BEV 特徴量
def bev_concept():
    im, d = canvas(620)
    label(d, 290, 52, "6台のカメラ画像（車のまわり 360°）", 30, anchor="mm", width=500)
    names = [["前左", "前", "前右"], ["後左", "後", "後右"]]
    for r in range(2):
        for c in range(3):
            x0, y0 = 50 + c * 164, 96 + r * 190
            d.rounded_rectangle((x0, y0, x0 + 150, y0 + 170), 12, fill=LBLUE, outline=BLUE, width=4)
            # 簡単な「道路の絵」
            d.polygon([(x0 + 60, y0 + 60), (x0 + 90, y0 + 60), (x0 + 130, y0 + 120), (x0 + 20, y0 + 120)],
                      fill=(187, 222, 251))
            label(d, x0 + 75, y0 + 34, names[r][c], 30, BLUE, anchor="mm")
            label(d, x0 + 75, y0 + 146, "カメラ", 22, GRAY, False, "mm")
    arrow(d, 548, 290, 600, 290)
    box(d, 606, 180, 930, 400, [("Transformer", 38, True, GREEN), ("（BEVFormer）", 28, True, DARK),
                                ("画像の特徴を、真上から", 23, False, GRAY), ("見た位置に集める", 23, False, GRAY)])
    arrow(d, 936, 290, 988, 290)

    # BEV グリッド
    gx, gy, gs = 996, 96, 380
    d.rectangle((gx, gy, gx + gs, gy + gs), fill=(250, 252, 251), outline=GREEN, width=4)
    for k in range(1, 10):
        p = gx + gs * k / 10
        d.line((p, gy, p, gy + gs), fill=(222, 232, 225), width=2)
        q = gy + gs * k / 10
        d.line((gx, q, gx + gs, q), fill=(222, 232, 225), width=2)
    cx, cy = gx + gs / 2, gy + gs / 2
    for dx in (-70, 0, 70):                         # 車線
        d.line((cx + dx, gy + 8, cx + dx, gy + gs - 8), fill=BLUE, width=5)
    d.rounded_rectangle((cx + 18, cy - 30, cx + 52, cy + 30), 8, fill=GREEN)                   # 自分の車
    for ox, oy in [(-52, -120), (18, -150), (-52, 90)]:                                         # 周りの車
        d.rounded_rectangle((cx + ox, cy + oy - 28, cx + ox + 34, cy + oy + 28), 8, fill=ORANGE)
    d.ellipse((cx + 120, cy - 60, cx + 140, cy - 40), fill=(142, 36, 170))                      # 歩行者
    label(d, cx, 52, "BEV 特徴量（鳥瞰図）", 32, GREEN, anchor="mm")
    label(d, 1392, 150, "200×200 マス", 24, DARK, True, "lm")
    label(d, 1392, 190, "前後左右", 22, GRAY, False, "lm")
    label(d, 1392, 222, "約51m", 22, GRAY, False, "lm")
    for k, (col, t) in enumerate([(GREEN, "自分の車"), (ORANGE, "他の車"), (BLUE, "車線"), ((142, 36, 170), "歩行者")]):
        d.rounded_rectangle((1392, 290 + k * 42, 1416, 314 + k * 42), 5, fill=col)
        label(d, 1426, 302 + k * 42, t, 22, DARK, False, "lm")

    d.rounded_rectangle((50, 520, 1550, 604), 18, fill=LGREEN)
    label(d, W / 2, 562, "ばらばらのカメラ画像を、1枚の「上から見た地図」のような特徴にまとめる", 32, GREEN,
          anchor="mm", width=1440)
    save(im, "bev_concept.png")


# ---------------------------------------------------------------- 8. BEVFormer → UniAD → VAD
def bev_models():
    im, d = canvas(620)
    cards = [("2022年 ／ ECCV 2022", "BEVFormer", ["複数カメラの画像から", "BEV 特徴量を作る", "→ 物体検出・地図の認識"]),
             ("2022〜23年 ／ CVPR 2023 最優秀論文", "UniAD", ["認識・予測・計画を", "1つのネットワークに統合", "→「計画」をゴールに学習"]),
             ("2023年 ／ ICCV 2023", "VAD", ["シーンを点と線（ベクトル）", "で表現して軽量化", "→ UniAD の 2.5〜9.3倍速"])]
    xs = [(50, 500), (575, 1025), (1100, 1550)]
    for (x0, x1), (tag, name, desc) in zip(xs, cards):
        d.rounded_rectangle((x0, 40, x1, 440), 22, fill=LGREEN, outline=GREEN, width=4)
        d.rounded_rectangle((x0, 40, x1, 104), 22, fill=GREEN)
        d.rectangle((x0, 80, x1, 104), fill=GREEN)
        label(d, (x0 + x1) / 2, 72, tag, 26, "white", anchor="mm", width=x1 - x0 - 30)
        label(d, (x0 + x1) / 2, 168, name, 54, GREEN, anchor="mm")
        for k, t in enumerate(desc):
            label(d, (x0 + x1) / 2, 256 + k * 54, t, 30, DARK, k == 2, "mm", x1 - x0 - 36)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 8, 240, b - 8, 240, GREEN, 10, 22)
    d.rounded_rectangle((50, 486, 1550, 596), 18, fill=LBLUE)
    label(d, W / 2, 520, "3つとも同じデータセットで評価", 26, BLUE, anchor="mm")
    label(d, W / 2, 562, "nuScenes：カメラ6台・1,000シーン（ボストンとシンガポールで収集）", 32, DARK, anchor="mm", width=1440)
    save(im, "bev_models.png")


# ---------------------------------------------------------------- 9. 3つの AI カーの比較
def car_family():
    im, d = canvas(600)
    cols = [("Donkey Car", "2016年〜", ["Raspberry Pi", "人の運転を記録して学習", "学習はPCやクラウドで"], LGRAY, GRAY, DARK),
            ("JetBot", "2019年3月", ["Jetson Nano（GPU）", "ぶつからない・追いかける", "AI の入門用ロボット"], LBLUE, BLUE, BLUE),
            ("JetRacer", "2019年6月〜", ["Jetson Nano（GPU）", "画像をクリックして教える", "TensorRT で高速に走る"], LGREEN, GREEN, GREEN)]
    xs = [(50, 500), (575, 1025), (1100, 1550)]
    for (x0, x1), (name, year, desc, fl, ol, col) in zip(xs, cols):
        d.rounded_rectangle((x0, 40, x1, 560), 22, fill=fl, outline=ol, width=4)
        label(d, (x0 + x1) / 2, 110, name, 52, col, anchor="mm")
        label(d, (x0 + x1) / 2, 178, year, 30, GRAY, False, "mm")
        d.line((x0 + 40, 222, x1 - 40, 222), fill=ol, width=3)
        for k, t in enumerate(desc):
            label(d, (x0 + x1) / 2, 290 + k * 86, t, 32, DARK, k == 0, "mm", x1 - x0 - 40)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 8, 300, b - 8, 300, GRAY, 10, 22)
    save(im, "car_family.png")


if __name__ == "__main__":
    print("説明図を生成します")
    e2e_vs_modular()
    dave2_network()
    dave2_cameras()
    timeline("dave2", {0, 1, 2})
    timeline("donkeycar", {3})
    timeline("jetbot", {4})
    timeline("jetracer", {5})
    timeline("bev", {6})
    donkey_loop()
    jetbot_collision()
    bev_concept()
    bev_models()
    car_family()
