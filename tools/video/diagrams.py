# -*- coding: utf-8 -*-
"""「E2E自動運転の歴史」のページ用の説明図を生成する。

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
FONT_M = "/System/Library/Fonts/Menlo.ttc"   # ファイル名・フォルダ構成の表示用（等幅）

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


def mono(size, bold=False):
    return ImageFont.truetype(FONT_M, size, index=1 if bold else 0)


def code(d, x, y, text, size=26, fill=DARK, bold=False):
    """等幅フォントで1行書き、書き終わりの x を返す。"""
    f = mono(size, bold)
    d.text((x, y), text, font=f, fill=fill, anchor="lm")
    return x + d.textlength(text, font=f)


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


# ================================================================ データセット形式のページ用
# ---------------------------------------------------------------- 10. データセットの中身
def dataset_contents():
    im, d = canvas(560)
    label(d, 60, 52, "E2E 自動運転のデータセットに入っているもの", 38)
    cols = [(60, 520, LBLUE, BLUE, "センサーの記録", "AI への入力",
             ["カメラの画像", "LiDAR の点群", "レーダー"]),
            (570, 1030, LORANGE, ORANGE, "お手本になる運転", "AI に出してほしい答え",
             ["ハンドル・アクセルの操作", "車が実際に走った軌跡"]),
            (1080, 1540, LGRAY, GRAY, "そろえるための情報", "記録どうしを結びつける",
             ["時刻（同期）", "センサーの位置と向き", "（キャリブレーション）"])]
    for x0, x1, fl, ol, title, sub, items in cols:
        cx = (x0 + x1) / 2
        d.rounded_rectangle((x0, 100, x1, 420), 22, fill=fl, outline=ol, width=4)
        label(d, cx, 152, title, 38, ol if ol != GRAY else DARK, anchor="mm")
        label(d, cx, 200, sub, 24, GRAY, False, "mm")
        d.line((x0 + 40, 232, x1 - 40, 232), fill=ol, width=3)
        y0 = 290 if len(items) == 3 else 312
        for k, t in enumerate(items):
            label(d, cx, y0 + k * 50, t, 30, DARK, False, "mm", x1 - x0 - 40)
    for x in (545, 1055):
        label(d, x, 262, "＋", 44, GRAY, anchor="mm")
    d.rounded_rectangle((60, 450, 1540, 530), 18, fill=LGREEN)
    label(d, W / 2, 490, "「このとき、こう見えて、こう運転した」を、大量に集めたものがデータセット", 32, GREEN,
          anchor="mm", width=1420)
    save(im, "dataset_contents.png")


# ---------------------------------------------------------------- 11. JetRacer と Donkey Car の保存形式
def dataset_small():
    im, d = canvas(660)
    # --- 左: JetRacer
    x0, x1 = 50, 780
    d.rounded_rectangle((x0, 40, x1, 620), 22, fill="white", outline=GREEN, width=4)
    d.rounded_rectangle((x0, 40, x1, 112), 22, fill=GREEN)
    d.rectangle((x0, 90, x1, 112), fill=GREEN)
    label(d, x0 + 30, 76, "JetRacer", 36, "white")
    label(d, x1 - 30, 78, "画像1枚 ＋ クリックした位置", 26, "white", False, "rm")
    tree = [("recRC/", "データセットの名前"), ("└─ xy/", "ハンドル用のフォルダ"),
            ("   ├─ 104_112_00146.jpg", ""), ("   ├─ 107_112_00058.jpg", ""), ("   └─ …", "")]
    for k, (t, note) in enumerate(tree):
        y = 160 + k * 44
        code(d, x0 + 40, y, t, 26)
        if note:
            label(d, x0 + 330, y, "← " + note, 24, GRAY, False)
    # ファイル名の読み方
    d.rounded_rectangle((x0 + 30, 392, x1 - 30, 540), 16, fill=LGREEN)
    parts = [("104", "X座標"), ("_", ""), ("112", "Y座標"), ("_", ""), ("00146", "連番"), (".jpg", "")]
    f = mono(44, True)
    total = sum(d.textlength(t, font=f) for t, _ in parts)
    x = (x0 + x1) / 2 - total / 2
    for t, cap in parts:
        w = d.textlength(t, font=f)
        d.text((x, 440), t, font=f, fill=DARK if cap else GRAY, anchor="lm")
        if cap:
            d.line((x + 2, 472, x + w - 2, 472), fill=GREEN, width=5)
            label(d, x + w / 2, 504, cap, 26, GREEN, anchor="mm")
        x += w
    label(d, (x0 + x1) / 2, 580, "ファイル名そのものが、お手本（進みたい向き）になる", 28, DARK, anchor="mm", width=x1 - x0 - 50)

    # --- 右: Donkey Car
    x0, x1 = 820, 1550
    d.rounded_rectangle((x0, 40, x1, 620), 22, fill="white", outline=GRAY, width=4)
    d.rounded_rectangle((x0, 40, x1, 112), 22, fill=GRAY)
    d.rectangle((x0, 90, x1, 112), fill=GRAY)
    label(d, x0 + 30, 76, "Donkey Car", 36, "white")
    label(d, x1 - 30, 78, "画像 ＋ 1行ごとの記録", 26, "white", False, "rm")
    tree = [("data/", "Tub（データの入れ物）"), ("├─ images/", "カメラ画像"),
            ("│  └─ 0_cam_image_array_.jpg …", ""),
            ("├─ catalog_0.catalog", "1行に1レコード"), ("└─ manifest.json", "全体の目次")]
    for k, (t, note) in enumerate(tree):
        y = 160 + k * 44
        xe = code(d, x0 + 40, y, t, 26)
        if note:
            label(d, max(xe + 24, x0 + 370), y, "← " + note, 24, GRAY, False)
    d.rounded_rectangle((x0 + 30, 392, x1 - 30, 540), 16, fill=LGRAY)
    rec = ['{"cam/image_array": "0_cam_image_array_.jpg",',
           ' "user/angle": 0.12, "user/throttle": 0.35,',
           ' "user/mode": "user", "_index": 0, …}']
    for k, t in enumerate(rec):
        code(d, x0 + 50, 426 + k * 40, t, 23)
    label(d, (x0 + x1) / 2, 580, "画像の名前と、そのときのハンドル・アクセルを記録", 28, DARK, anchor="mm", width=x1 - x0 - 50)
    save(im, "dataset_small.png")


# ---------------------------------------------------------------- 12. nuScenes のセンサー配置
def dataset_nuscenes_sensors():
    im, d = canvas(730)
    label(d, 60, 50, "nuScenes のセンサー配置", 38)
    label(d, 60, 100, "車を真上から見た図（右が前）", 26, GRAY, False)

    cx, cy = 500, 430
    # カメラの視野（半透明の扇形）
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    cams = [("前", (cx + 150, cy), 0, 32), ("左前", (cx + 110, cy - 80), -55, 32), ("右前", (cx + 110, cy + 80), 55, 32),
            ("左後ろ", (cx - 60, cy - 85), -112, 32), ("右後ろ", (cx - 60, cy + 85), 112, 32),
            ("後ろ", (cx - 185, cy), 180, 52)]
    R = 168
    for _, (ox, oy), th, half in cams:
        od.pieslice((ox - R, oy - R, ox + R, oy + R), th - half, th + half, fill=(46, 125, 50, 62))
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(im)
    for _, (ox, oy), th, half in cams:
        for a in (th - half, th + half):
            d.line((ox, oy, ox + R * math.cos(math.radians(a)), oy + R * math.sin(math.radians(a))), fill=GREEN, width=2)

    # LiDAR のスキャン（同心円）
    for r in (130, 232):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 183, 120), width=3)

    # 車体
    d.rounded_rectangle((cx - 210, cy - 96, cx + 210, cy + 96), 58, fill=(250, 250, 250), outline=DARK, width=5)
    d.rounded_rectangle((cx - 110, cy - 74, cx + 96, cy + 74), 30, fill=LGRAY, outline=GRAY, width=3)
    d.polygon([(cx + 96, cy - 62), (cx + 140, cy - 50), (cx + 140, cy + 50), (cx + 96, cy + 62)], fill=(214, 222, 218))
    d.polygon([(cx - 110, cy - 60), (cx - 150, cy - 50), (cx - 150, cy + 50), (cx - 110, cy + 60)], fill=(214, 222, 218))

    # カメラ（緑の点）とラベル
    for name, (ox, oy), th, _ in cams:
        d.ellipse((ox - 13, oy - 13, ox + 13, oy + 13), fill=GREEN, outline="white", width=3)
        lx = ox + (R + 50) * math.cos(math.radians(th))
        ly = oy + (R + 28) * math.sin(math.radians(th))
        label(d, lx, ly, name, 26, GREEN, anchor="mm")
    # レーダー（青の点）
    for rx, ry in [(cx + 210, cy), (cx + 186, cy - 84), (cx + 186, cy + 84), (cx - 190, cy - 84), (cx - 190, cy + 84)]:
        d.ellipse((rx - 14, ry - 14, rx + 14, ry + 14), fill=BLUE, outline="white", width=3)
    # LiDAR（オレンジ）
    d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=ORANGE, outline="white", width=4)

    # 凡例
    x0, x1 = 1010, 1550
    rows = [(GREEN, "カメラ 6台", "車の全周を写す・1秒に12枚"),
            (ORANGE, "LiDAR 1台", "屋根の上で回転・1秒に20回スキャン"),
            (BLUE, "レーダー 5台", "距離と速度を測る・1秒に13回"),
            (GRAY, "GPS・IMU", "自車の位置と向きを測る")]
    d.rounded_rectangle((x0, 160, x1, 690), 22, fill="white", outline=LINE, width=4)
    for k, (col, t, s2) in enumerate(rows):
        y = 230 + k * 128
        d.ellipse((x0 + 34, y - 22, x0 + 78, y + 22), fill=col)
        label(d, x0 + 104, y - 16, t, 34, DARK)
        label(d, x0 + 104, y + 30, s2, 24, GRAY, False, width=x1 - x0 - 130)
    save(im, "dataset_nuscenes_sensors.png")


# ---------------------------------------------------------------- 13. nuScenes の表のつながり
def dataset_nuscenes_tables():
    im, d = canvas(600)
    label(d, 60, 50, "nuScenes は「表」を ID でつないで記録する", 38)

    def table(x0, y0, x1, y1, name, desc, fl=LBLUE, ol=BLUE):
        d.rounded_rectangle((x0, y0, x1, y1), 18, fill=fl, outline=ol, width=4)
        f = mono(30, True)
        size = 30
        while d.textlength(name, font=f) > (x1 - x0) - 36:
            size -= 1
            f = mono(size, True)
        d.text(((x0 + x1) / 2, (y0 + y1) / 2 - 22), name, font=f, fill=DARK, anchor="mm")
        label(d, (x0 + x1) / 2, (y0 + y1) / 2 + 26, desc, 25, DARK, False, "mm", x1 - x0 - 30)

    table(60, 110, 440, 250, "scene", "20秒のシーン（全部で1,000）")
    table(610, 110, 990, 250, "sample", "0.5秒ごとのキーフレーム")
    table(1160, 110, 1540, 250, "sample_data", "センサーのファイル（画像・点群）")
    table(610, 320, 990, 460, "sample_annotation", "物体を囲む 3D の箱", LORANGE, ORANGE)
    table(1160, 320, 1540, 460, "ego_pose", "その瞬間の自車の位置と向き", LGREEN, GREEN)
    arrow(d, 448, 180, 602, 180)
    arrow(d, 998, 180, 1152, 180)
    arrow(d, 800, 258, 800, 312)
    arrow(d, 1350, 258, 1350, 312)
    label(d, 525, 150, "1 対 多", 22, GRAY, False, "mm")
    label(d, 1075, 150, "1 対 多", 22, GRAY, False, "mm")

    d.rounded_rectangle((60, 320, 440, 460), 18, fill=LGRAY)
    label(d, 250, 366, "表どうしを token（ID）で", 26, DARK, anchor="mm", width=350)
    label(d, 250, 410, "たどっていく", 26, DARK, anchor="mm")

    d.rounded_rectangle((60, 500, 1540, 576), 18, fill=LGREEN)
    label(d, W / 2, 538, "表は JSON ファイル、画像や点群の本体は samples/ と sweeps/ フォルダに保存", 30, GREEN,
          anchor="mm", width=1420)
    save(im, "dataset_nuscenes_tables.png")


# ---------------------------------------------------------------- 14. NVIDIA Physical AI AV Dataset の構成
def dataset_nvidia_layout():
    im, d = canvas(660)
    label(d, 60, 50, "NVIDIA Physical AI AV Dataset の保存のしかた", 38)
    x0, x1 = 50, 930
    d.rounded_rectangle((x0, 100, x1, 630), 22, fill=LGRAY)
    tree = [("camera/", "カメラ7台"),
            ("└─ camera_front_wide_120fov/", ""),
            ("   ├─ camera_front_wide_120fov.chunk_0000.zip", ""),
            ("   └─ …", ""),
            ("lidar/", "LiDAR 1台"),
            ("└─ lidar_top_360fov/", ""),
            ("   └─ lidar_top_360fov.chunk_0000.zip …", ""),
            ("radar/", "レーダー（最大10台）"),
            ("calibration/", "センサーの位置と向き"),
            ("labels/", "自車の動き（egomotion）など"),
            ("metadata/", "収集した国・時間帯など")]
    for k, (t, note) in enumerate(tree):
        y = 144 + k * 44
        top = not t.startswith((" ", "└", "├"))
        xe = code(d, x0 + 36, y, t, 25, DARK, top)
        if note:
            label(d, max(xe + 26, x0 + 300), y, "← " + note, 24, GRAY, False)

    cards = [("カメラ", "MP4 動画（1080p・毎秒30コマ）", LBLUE, BLUE),
             ("LiDAR・レーダー", "点群を Parquet ファイルに保存", LORANGE, ORANGE),
             ("チャンク（zip）", "最大100クリップずつにまとめる", LGREEN, GREEN),
             ("クリップの UUID", "同じ20秒をセンサー間で対応づける", LGREEN, GREEN)]
    cx0, cx1 = 970, 1550
    for k, (t, s2, fl, ol) in enumerate(cards):
        y0 = 100 + k * 135
        d.rounded_rectangle((cx0, y0, cx1, y0 + 115), 18, fill=fl, outline=ol, width=4)
        label(d, (cx0 + cx1) / 2, y0 + 38, t, 32, DARK, anchor="mm")
        label(d, (cx0 + cx1) / 2, y0 + 82, s2, 25, DARK, False, "mm", cx1 - cx0 - 36)
    save(im, "dataset_nvidia_layout.png")


# ---------------------------------------------------------------- 15. 1クリップの容量の内訳（横棒グラフ）
def dataset_clip_size():
    """FaBo が 1クリップ（20秒）を展開して測った容量。単位は MB。
    大きい順の横棒・1色・値は棒の先に直接書く（凡例なし）。"""
    rows = [("LiDAR（1台）", 180.0, "180 MB"),
            ("カメラ（7台の合計）", 135.0, "約 135 MB"),
            ("レーダー（9台の合計）", 6.1, "約 6 MB"),
            ("自車の動き（egomotion）", 0.4, "0.4 MB"),
            ("キャリブレーション", 0.06, "0.06 MB")]
    im, d = canvas(560)
    label(d, 60, 52, "1クリップ（20秒）の容量の内訳", 38)
    label(d, 60, 104, "合計 約 322 MB（カメラ7台・LiDAR 1台・レーダー9台がそろったクリップの例）", 26, GRAY, False)
    bx, scale, th = 470, 5.0, 44          # 棒の起点 x、1MB あたりの px、棒の太さ
    y0, pitch = 190, 72
    for k, (name, mb, txt) in enumerate(rows):
        y = y0 + k * pitch
        label(d, bx - 24, y, name, 28, DARK, False, "rm")
        w = max(mb * scale, 3)
        if w >= 20:
            d.rounded_rectangle((bx, y - th / 2, bx + w, y + th / 2), 8, fill=GREEN)
            d.rectangle((bx, y - th / 2, bx + 10, y + th / 2), fill=GREEN)   # 起点側は角を丸めない
        else:
            d.rectangle((bx, y - th / 2, bx + w, y + th / 2), fill=GREEN)
        label(d, bx + w + 16, y, txt, 28, DARK, True, "lm")
    d.line((bx, y0 - 44, bx, y0 + (len(rows) - 1) * pitch + 44), fill=LINE, width=2)
    save(im, "dataset_clip_size.png")


# ---------------------------------------------------------------- 16. 4つのデータセットの比較
def dataset_ladder():
    im, d = canvas(740)
    cards = [("JetRacer", "RCカー",
              [("センサー", ["カメラ 1台"]), ("量", ["画像 100枚〜"]), ("保存形式", ["ファイル名に座標"])], LGREEN, GREEN),
             ("Donkey Car", "RCカー",
              [("センサー", ["カメラ 1台"]), ("量", ["画像 5,000〜20,000枚"]), ("保存形式", ["画像 ＋ JSON"])], LGRAY, GRAY),
             ("nuScenes", "実車・2019年公開",
              [("センサー", ["カメラ 6台・LiDAR 1台", "レーダー 5台"]), ("量", ["1,000シーン", "（約5.6時間）"]),
               ("保存形式", ["画像・点群", "＋ JSON の表"])], LBLUE, BLUE),
             ("NVIDIA Physical AI AV", "実車・2025年公開",
              [("センサー", ["カメラ 7台・LiDAR 1台", "レーダー 最大10台"]), ("量", ["約30万クリップ", "（約1,700時間）"]),
               ("保存形式", ["MP4 動画", "＋ Parquet"])], LBLUE, BLUE)]
    xs = [(40, 396), (428, 784), (816, 1172), (1204, 1560)]
    for (x0, x1), (name, sub, items, fl, ol) in zip(xs, cards):
        cx = (x0 + x1) / 2
        d.rounded_rectangle((x0, 40, x1, 610), 22, fill=fl, outline=ol, width=4)
        label(d, cx, 96, name, 38, ol if ol != GRAY else DARK, anchor="mm", width=x1 - x0 - 28)
        label(d, cx, 146, sub, 24, GRAY, False, "mm")
        d.line((x0 + 30, 180, x1 - 30, 180), fill=ol, width=3)
        for k, (cap, vals) in enumerate(items):
            y = 222 + k * 130
            label(d, cx, y, cap, 22, GRAY, False, "mm")
            y1 = y + (42 if len(vals) == 2 else 60)
            for n, v in enumerate(vals):
                label(d, cx, y1 + n * 38, v, 28, DARK, True, "mm", x1 - x0 - 24)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 3, 325, b - 3, 325, GRAY, 8, 13)
    d.rounded_rectangle((40, 640, 1560, 712), 18, fill=LGREEN)
    label(d, W / 2, 676, "センサーの数もデータの量も増えるが、「センサーの記録 ＋ お手本」という骨格は同じ", 30, GREEN,
          anchor="mm", width=1460)
    save(im, "dataset_ladder.png")


# ---------------------------------------------------------------- 17. DARPA の3つのレース
def darpa_races():
    im, d = canvas(720)
    cards = [("2004年", "グランド・チャレンジ",
              [("コース", ["砂漠　約228km"]), ("1位の賞金", ["100万ドル"]), ("結果", ["完走 0台", "最長でも 約12km"])], LGRAY, GRAY),
             ("2005年", "グランド・チャレンジ",
              [("コース", ["砂漠　約212km"]), ("1位の賞金", ["200万ドル"]), ("結果", ["完走 5台", "優勝：Stanley"])], LGREEN, GREEN),
             ("2007年", "アーバン・チャレンジ",
              [("コース", ["市街地　約97km"]), ("1位の賞金", ["200万ドル"]), ("結果", ["完走 6台", "優勝：Boss"])], LBLUE, BLUE)]
    xs = [(40, 520), (560, 1040), (1080, 1560)]
    for (x0, x1), (year, name, items, fl, ol) in zip(xs, cards):
        cx = (x0 + x1) / 2
        d.rounded_rectangle((x0, 40, x1, 590), 22, fill=fl, outline=ol, width=4)
        label(d, cx, 98, year, 46, ol if ol != GRAY else DARK, anchor="mm")
        label(d, cx, 154, name, 30, DARK, anchor="mm")
        d.line((x0 + 36, 194, x1 - 36, 194), fill=ol, width=3)
        for k, (cap, vals) in enumerate(items):
            y = 236 + k * 118
            label(d, cx, y, cap, 22, GRAY, False, "mm")
            y1 = y + (44 if len(vals) == 2 else 56)
            for n, v in enumerate(vals):
                label(d, cx, y1 + n * 42, v, 32, DARK, True, "mm", x1 - x0 - 40)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 4, 315, b - 4, 315, GRAY, 8, 13)
    d.rounded_rectangle((40, 620, 1560, 692), 18, fill=LGREEN)
    label(d, W / 2, 656, "4年たらずで、「だれも完走できない」から「街なかを交通ルールを守って走る」へ", 30, GREEN,
          anchor="mm", width=1460)
    save(im, "darpa_races.png")


# ---------------------------------------------------------------- 18. どこまで走れたか（2004年と2005年）
def darpa_progress():
    im, d = canvas(470)
    label(d, 60, 52, "砂漠のコースを、どこまで走れたか", 40)
    label(d, 60, 104, "いちばん遠くまで走った車の距離（同じ縮尺）", 26, GRAY, False)
    x0, px, bh = 300, 1000 / 228.0, 46
    rows = [("2004年", 228, 12, "約12km で止まる（コースの約5%）", "完走 0台"),
            ("2005年", 212, 212, "", "5台が完走")]
    for k, (year, course, dist, tip, note) in enumerate(rows):
        cy = 222 + k * 150
        gx = x0 + course * px
        label(d, 60, cy - 14, year, 36)
        label(d, 60, cy + 28, "コース 約%dkm" % course, 24, GRAY, False)
        # 道（コース全体）とゴール
        road = cy + bh / 2 + 5
        d.line((x0, road, gx, road), fill=LINE, width=6)
        d.line((gx, road + 3, gx, cy - bh / 2 - 34), fill=GRAY, width=5)
        d.polygon([(gx, cy - bh / 2 - 34), (gx + 34, cy - bh / 2 - 22), (gx, cy - bh / 2 - 10)], fill=GRAY)
        label(d, gx - 12, cy - bh / 2 - 22, "ゴール", 24, GRAY, False, "rm")
        # 走った距離
        x1 = x0 + dist * px
        d.rounded_rectangle((x0, cy - bh / 2, x1, cy + bh / 2), 6, fill=GREEN)
        d.rectangle((x0, cy - bh / 2, x0 + 6, cy + bh / 2), fill=GREEN)
        if tip:
            label(d, x1 + 16, cy, tip, 30)
            label(d, gx + 46, cy, note, 30, GRAY)
        else:
            label(d, gx + 46, cy, note, 30)
    save(im, "darpa_progress.png")


# ---------------------------------------------------------------- 19. グランド・チャレンジの車のしくみ
def darpa_pipeline():
    im, d = canvas(560)
    label(d, 60, 50, "グランド・チャレンジの車のしくみ（モジュール型）", 38)
    sens = ["LiDAR（レーザー）", "カメラ", "レーダー", "GPS・慣性センサー"]
    ys = [(104, 174), (190, 260), (276, 346), (362, 432)]
    for (y0, y1), t in zip(ys, sens):
        box(d, 60, y0, 380, y1, [(t, 28, True, DARK)], LBLUE, BLUE)
        arrow(d, 386, (y0 + y1) / 2, 452, 268 + ((y0 + y1) / 2 - 268) * 0.3)
    mods = [("認識", ["地形や障害物を", "見つける"]), ("計画", ["走る経路と速度を", "決める"]), ("制御", ["ハンドル・アクセル・", "ブレーキを動かす"])]
    xs = [(460, 780), (840, 1160), (1220, 1540)]
    for (x0, x1), (h, sub) in zip(xs, mods):
        box(d, x0, 168, x1, 368, [(h, 40, True, DARK)] + [(t, 25, False, GRAY) for t in sub], LGRAY, GRAY)
    for (_, a), (b, _) in zip(xs[:-1], xs[1:]):
        arrow(d, a + 6, 268, b - 6, 268)
    d.rounded_rectangle((60, 462, 1540, 534), 18, fill=LORANGE)
    label(d, W / 2, 498, "処理を分けて、それぞれを人が設計する。機械学習は、その一部で使われた", 30, ORANGE,
          anchor="mm", width=1420)
    save(im, "darpa_pipeline.png")


# ---------------------------------------------------------------- 19b. Stanley の「走りながら学ぶ」カメラ
def stanley_learning():
    im, d = canvas(600)
    label(d, 60, 50, "Stanley は、走りながら「道の色」を学んだ", 40)
    label(d, 60, 100, "近くはレーザーで確かめ、その結果をお手本にして、カメラで遠くの道を見分ける", 26, GRAY, False)
    # 道（左が車、右が遠く）
    x0, x1, x2, x3 = 300, 620, 1540, 1540
    cy = 300
    d.rounded_rectangle((x0, cy - 70, x3, cy + 70), 12, fill=LGRAY)
    # 近く：レーザーで分かる範囲
    d.rounded_rectangle((x0, cy - 70, x1, cy + 70), 12, fill=LORANGE, outline=ORANGE, width=4)
    # 遠く：カメラで見分ける範囲
    d.rounded_rectangle((x1 + 14, cy - 70, x2, cy + 70), 12, fill=LGREEN, outline=GREEN, width=4)
    # 車
    d.rounded_rectangle((70, cy - 52, 270, cy + 52), 22, fill=DARK)
    label(d, 170, cy, "Stanley", 30, "white", anchor="mm")
    label(d, (x0 + x1) / 2, cy - 18, "近く", 30, ORANGE, anchor="mm")
    label(d, (x0 + x1) / 2, cy + 22, "約22m まで", 26, DARK, False, "mm")
    label(d, (x1 + x2) / 2, cy - 18, "遠く", 30, GREEN, anchor="mm")
    label(d, (x1 + x2) / 2, cy + 22, "約70m 先まで", 26, DARK, False, "mm")
    # 説明
    box(d, 300, 420, 620, 560, [("① レーザー", 30, True, ORANGE), ("「ここは走れる」と", 24, False, DARK), ("形で確かめる", 24, False, DARK)],
        "white", ORANGE, 16, 3)
    box(d, 700, 420, 1060, 560, [("② 学習", 30, True, DARK), ("その場所の色を", 24, False, DARK), ("「道の色」として覚える", 24, False, DARK)],
        "white", GRAY, 16, 3)
    box(d, 1140, 420, 1540, 560, [("③ カメラ", 30, True, GREEN), ("同じ色の場所を、遠くまで", 24, False, DARK), ("「道」として見分ける", 24, False, DARK)],
        "white", GREEN, 16, 3)
    arrow(d, 626, 490, 694, 490)
    arrow(d, 1066, 490, 1134, 490)
    save(im, "stanley_learning.png")


# ---------------------------------------------------------------- 19c. レースから産業へ
def darpa_legacy():
    im, d = canvas(640)
    label(d, 60, 50, "レースから、自動運転の産業へ", 40)
    cols = [(60, 520), (570, 1030), (1080, 1540)]
    heads = [("2004〜2007年", "DARPA のレース", LGRAY, GRAY),
             ("2009年", "Google の自動運転プロジェクト", LBLUE, BLUE),
             ("2016年〜", "自動運転の企業", LGREEN, GREEN)]
    for (x0, x1), (yr, name, fl, ol) in zip(cols, heads):
        d.rounded_rectangle((x0, 96, x1, 196), 18, fill=fl, outline=ol, width=4)
        label(d, (x0 + x1) / 2, 128, yr, 26, GRAY, False, "mm")
        label(d, (x0 + x1) / 2, 164, name, 30, DARK, anchor="mm", width=x1 - x0 - 30)
    for (_, a), (b, _) in zip(cols[:-1], cols[1:]):
        arrow(d, a + 6, 146, b - 6, 146)
    rows = [("Stanley（スタンフォード大学）", "2005年 優勝", "Thrun 氏・Montemerlo 氏が参加", "Waymo（2016年に独立）"),
            ("Boss（カーネギーメロン大学）", "2007年 優勝", "Urmson 氏が参加", "Aurora（2017年に創業）"),
            ("Junior（スタンフォード大学）", "2007年 2位", "Dolgov 氏が参加", "Waymo の共同 CEO に")]
    for k, (car, res, mid, co) in enumerate(rows):
        y0 = 226 + k * 112
        y1 = y0 + 94
        cy = (y0 + y1) / 2
        (a0, a1), (b0, b1), (c0, c1) = cols
        d.rounded_rectangle((a0, y0, a1, y1), 14, fill="white", outline=GRAY, width=3)
        label(d, (a0 + a1) / 2, cy - 17, car, 28, DARK, anchor="mm", width=a1 - a0 - 30)
        label(d, (a0 + a1) / 2, cy + 20, res, 24, GRAY, False, "mm")
        d.rounded_rectangle((b0, y0, b1, y1), 14, fill="white", outline=BLUE, width=3)
        label(d, (b0 + b1) / 2, cy, mid, 28, DARK, anchor="mm", width=b1 - b0 - 30)
        d.rounded_rectangle((c0, y0, c1, y1), 14, fill="white", outline=GREEN, width=3)
        label(d, (c0 + c1) / 2, cy, co, 28, DARK, anchor="mm", width=c1 - c0 - 30)
        arrow(d, a1 + 6, cy, b0 - 6, cy, GRAY, 6, 14)
        arrow(d, b1 + 6, cy, c0 - 6, cy, GRAY, 6, 14)
    d.rounded_rectangle((60, 568, 1540, 620), 16, fill=LGREEN)
    label(d, W / 2, 594, "レースで競った研究者たちが、いまのロボタクシーや自動運転トラックの開発を率いている", 28, GREEN,
          anchor="mm", width=1440)
    save(im, "darpa_legacy.png")


# ---------------------------------------------------------------- 20. 2つの進め方（無人から広げる／広く始めて監視を減らす）
def two_roads():
    im, d = canvas(680)
    ox, oy, tx, ty = 330, 560, 1500, 110
    # 軸
    arrow(d, ox, oy, tx + 30, oy, GRAY, 6, 14)
    arrow(d, ox, oy, ox, ty - 40, GRAY, 6, 14)
    label(d, (ox + tx) / 2, oy + 84, "走れる場所", 30, DARK, anchor="mm")
    label(d, ox + 150, oy + 36, "限られた地域", 26, GRAY, False, "mm")
    label(d, tx - 110, oy + 36, "どこでも", 26, GRAY, False, "mm")
    label(d, 60, 44, "人の役割", 30, DARK)
    label(d, ox - 24, ty + 50, "運転者なし", 26, GRAY, False, "rm")
    label(d, ox - 24, ty + 84, "（無人）", 24, GRAY, False, "rm")
    label(d, ox - 24, oy - 96, "運転者が監視", 26, GRAY, False, "rm")
    label(d, ox - 24, oy - 62, "（運転支援）", 24, GRAY, False, "rm")
    # めざす場所
    d.rounded_rectangle((1190, ty - 4, 1530, ty + 124), 18, fill=LORANGE, outline=ORANGE, width=4)
    label(d, 1360, ty + 38, "めざす場所", 24, GRAY, False, "mm")
    label(d, 1360, ty + 82, "どこでも・無人", 34, ORANGE, anchor="mm")
    # Waymo 型：無人で始めて、地域を広げる
    wy = ty + 60
    d.ellipse((ox + 110, wy - 22, ox + 154, wy + 22), fill=BLUE)
    arrow(d, ox + 160, wy, 1170, wy, BLUE, 12, 22)
    label(d, ox + 110, wy + 62, "Waymo など", 34, BLUE)
    label(d, ox + 110, wy + 106, "限られた地域で無人から始めて、地域を広げていく", 27, DARK, False)
    # Tesla 型：広く始めて、人の監視を減らす
    gx = 1360
    gy = oy - 80
    d.ellipse((gx - 22, gy - 22, gx + 22, gy + 22), fill=GREEN)
    arrow(d, gx, gy - 28, gx, ty + 142, GREEN, 12, 22)
    label(d, gx - 50, gy - 60, "Tesla など", 34, GREEN, anchor="rm")
    label(d, gx - 50, gy - 16, "広い地域の運転支援から始めて、", 27, DARK, False, "rm")
    label(d, gx - 50, gy + 22, "人の監視を減らしていく", 27, DARK, False, "rm")
    save(im, "two_roads.png")


# ---------------------------------------------------------------- 21. Waymo と BEV 陣営の比較
WAYMO_VS_BEV = [
    ("センサー", "カメラ ＋ LiDAR ＋ レーダー", "カメラが中心（Tesla はカメラだけ）"),
    ("地図", "走る地域を、先にくわしく地図にする", "道路の形を、カメラの映像から読みとる"),
    ("上から見た図", "LiDAR と地図から、直接手に入る", "カメラの映像から、AI が作る（BEV）"),
    ("始め方", "限られた地域の、無人運転から", "市販車の、運転支援から"),
    ("広げ方", "走る都市を、1つずつ増やす", "多くの市販車のデータで、AI を育てる"),
]


def waymo_vs_bev():
    rows = WAYMO_VS_BEV
    rh = 92
    im, d = canvas(190 + rh * len(rows) + 20)
    lx0, lx1, mx0, mx1, rx0, rx1 = 60, 680, 700, 900, 920, 1540
    box(d, lx0, 30, lx1, 160, [("Waymo", 44, True, BLUE), ("運転者のいないロボタクシー", 26, False, DARK)], LBLUE, BLUE)
    box(d, rx0, 30, rx1, 160, [("Tesla など BEV 陣営", 40, True, GREEN), ("カメラと AI で、どこでも走ることをめざす", 26, False, DARK)])
    for k, (cap, a, b) in enumerate(rows):
        y0 = 184 + k * rh
        y1 = y0 + rh - 14
        cy = (y0 + y1) / 2
        d.rounded_rectangle((lx0, y0, lx1, y1), 14, fill="white", outline=BLUE, width=3)
        d.rounded_rectangle((rx0, y0, rx1, y1), 14, fill="white", outline=GREEN, width=3)
        d.rounded_rectangle((mx0, y0 + 8, mx1, y1 - 8), 30, fill=LGRAY)
        label(d, (mx0 + mx1) / 2, cy, cap, 28, DARK, anchor="mm", width=mx1 - mx0 - 20)
        label(d, (lx0 + lx1) / 2, cy, a, 30, DARK, anchor="mm", width=lx1 - lx0 - 36)
        label(d, (rx0 + rx1) / 2, cy, b, 30, DARK, anchor="mm", width=rx1 - rx0 - 36)
    save(im, "waymo_vs_bev.png")


# ---------------------------------------------------------------- 22. センサーの数（1個を1つの丸で表す）
SENSOR_COUNTS = [
    ("Waymo（第6世代）", BLUE, [("カメラ", 13), ("LiDAR", 4), ("レーダー", 6)]),
    ("Tesla（FSD が使うセンサー）", GREEN, [("カメラ", 8), ("LiDAR", 0), ("レーダー", 0)]),
]
SENSOR_COLORS = {"カメラ": (46, 125, 50), "LiDAR": (230, 81, 0), "レーダー": (21, 101, 192)}


def sensor_counts():
    im, d = canvas(430)
    panels = [(60, 780), (820, 1540)]
    for (x0, x1), (name, col, items) in zip(panels, SENSOR_COUNTS):
        d.rounded_rectangle((x0, 30, x1, 400), 22, fill="white", outline=col, width=4)
        label(d, x0 + 36, 82, name, 36, col)
        for k, (cap, n) in enumerate(items):
            cy = 166 + k * 86
            label(d, x0 + 36, cy, cap, 30, DARK)
            c = SENSOR_COLORS[cap]
            for i in range(n):
                cx = x0 + 196 + i * 31
                d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=c)
            if n:
                label(d, x0 + 196 + n * 31 + 2, cy, "%d台" % n, 30, DARK)
            else:
                label(d, x0 + 184, cy, "使わない", 30, GRAY, False)
    save(im, "sensor_counts.png")


# ---------------------------------------------------------------- 23. 上から見た世界を、何から作るか
def bev_icon(d, x0, y0, size, col):
    """上から見た図の小さなアイコン（マス目・車線・自分の車・まわりの車）。"""
    n = 6
    cell = size / n
    d.rounded_rectangle((x0, y0, x0 + size, y0 + size), 12, fill="white", outline=col, width=4)
    for i in range(1, n):
        d.line((x0 + i * cell, y0 + 4, x0 + i * cell, y0 + size - 4), fill=LINE, width=2)
        d.line((x0 + 4, y0 + i * cell, x0 + size - 4, y0 + i * cell), fill=LINE, width=2)
    for gx in (2, 4):                                   # 車線の境界
        d.line((x0 + gx * cell, y0 + 6, x0 + gx * cell, y0 + size - 6), fill=GRAY, width=4)
    cx, cy = x0 + size / 2, y0 + size * 0.62
    d.rounded_rectangle((cx - cell * .32, cy - cell * .6, cx + cell * .32, cy + cell * .6), 6, fill=col)
    for gx, gy in [(1.0, 1.4), (3.0, 1.1), (5.0, 3.3)]:  # まわりの車
        px, py = x0 + gx * cell, y0 + gy * cell
        d.rounded_rectangle((px - cell * .3, py - cell * .55, px + cell * .3, py + cell * .55), 6, fill=ORANGE)


def bev_sources():
    im, d = canvas(640)
    # 左：Waymo
    lx0, lx1 = 60, 780
    d.rounded_rectangle((lx0, 30, lx1, 520), 22, fill="white", outline=BLUE, width=4)
    label(d, lx0 + 36, 78, "Waymo", 38, BLUE)
    label(d, lx0 + 36, 124, "距離を測り、先に作った地図と合わせる", 26, DARK, False)
    items = [("LiDAR", "距離を直接はかる"), ("カメラ", "色・信号・標識を見る"), ("レーダー", "速度をはかる"), ("地図", "先に作っておく")]
    for k, (a, b) in enumerate(items):
        y0 = 168 + k * 82
        d.rounded_rectangle((lx0 + 36, y0, lx0 + 436, y0 + 66), 14, fill=LBLUE, outline=BLUE, width=3)
        label(d, lx0 + 56, y0 + 33, a, 27, BLUE)
        label(d, lx0 + 176, y0 + 33, b, 24, DARK, False, width=250)
    arrow(d, lx0 + 450, 332, lx0 + 516, 332, BLUE, 10, 18)
    bev_icon(d, lx0 + 528, 240, 164, BLUE)
    label(d, lx0 + 610, 438, "上から見た世界", 26, DARK, anchor="mm")
    # 右：BEV 陣営
    rx0, rx1 = 820, 1540
    d.rounded_rectangle((rx0, 30, rx1, 520), 22, fill="white", outline=GREEN, width=4)
    label(d, rx0 + 36, 78, "Tesla など BEV 陣営", 38, GREEN)
    label(d, rx0 + 36, 124, "カメラの映像から、AI が作る", 26, DARK, False)
    box(d, rx0 + 30, 250, rx0 + 226, 414, [("車の全周の", 26, True, DARK), ("カメラ", 30, True, GREEN), ("（映像は平面）", 22, False, GRAY)], LGREEN, GREEN, 14, 3)
    arrow(d, rx0 + 236, 332, rx0 + 282, 332, GREEN, 10, 18)
    box(d, rx0 + 292, 250, rx0 + 468, 414, [("AI", 34, True, GREEN), ("Transformer", 22, False, DARK), ("など", 22, False, GRAY)], LGREEN, GREEN, 14, 3)
    arrow(d, rx0 + 478, 332, rx0 + 514, 332, GREEN, 10, 18)
    bev_icon(d, rx0 + 524, 250, 164, GREEN)
    label(d, rx0 + 606, 448, "上から見た世界", 26, DARK, anchor="mm")
    label(d, rx0 + 606, 482, "（BEV 特徴量）", 22, GRAY, False, "mm")
    # まとめ
    d.rounded_rectangle((60, 548, 1540, 610), 16, fill=LGRAY)
    label(d, W / 2, 579, "作り方はちがっても、「車のまわりを上から見た形でとらえて、走る経路を決める」ことは同じ", 28, DARK,
          anchor="mm", width=1440)
    save(im, "bev_sources.png")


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
    dataset_contents()
    dataset_small()
    dataset_nuscenes_sensors()
    dataset_nuscenes_tables()
    dataset_nvidia_layout()
    dataset_clip_size()
    dataset_ladder()
    darpa_races()
    darpa_progress()
    darpa_pipeline()
    stanley_learning()
    darpa_legacy()
    two_roads()
    waymo_vs_bev()
    sensor_counts()
    bev_sources()
