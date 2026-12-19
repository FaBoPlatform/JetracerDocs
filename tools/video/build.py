# -*- coding: utf-8 -*-
"""1分解説動画のビルド。

使い方（リポジトリ直下で）:
    .venv/bin/python tools/video/build.py            # 全部
    .venv/bin/python tools/video/build.py pwm run    # slug を指定

必要なもの: pip install pillow imageio-ffmpeg google-genai
Gemini の API キー: ~/.config/gemini/api_key
音声は tools/video/cache/ にキャッシュされ、台本を変えたシーンだけ再生成されます。
"""
import base64
import hashlib
import io
import pathlib
import re
import subprocess
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from scripts import VIDEOS  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
CACHE = pathlib.Path(__file__).parent / "cache"
CACHE.mkdir(exist_ok=True)

TTS_MODEL = "gemini-3.8-flash-tts"
VOICE = "Kore"
STYLE = "高校生向けの解説動画のナレーション。明るく、はっきりと、聞き取りやすい落ち着いたテンポで。"

W, H, FPS = 1280, 720, 15
RATE = 24000
GAP = 0.35          # シーン間の無音（秒）
TAIL = 0.8          # 最後の余韻
MAX_LEN = 60.0      # これを超えたら少し早送りして収める
FONT_B = "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc"
FONT_R = "/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc"

GREEN, DARK, BG = (46, 125, 50), (33, 37, 41), (244, 247, 245)
ORANGE = (230, 81, 0)

READINGS = {
    "Jetson Orin Nano": "ジェットソン・オリン・ナノ", "Google Colaboratory": "グーグル・コラボラトリー",
    "Googleドライブ": "グーグルドライブ", "JetRacer": "ジェットレーサー", "TensorRT": "テンソル・アールティー",
    "Notebook": "ノートブック", "Jetson": "ジェットソン", "PWM": "ピーダブリューエム", "TRT": "ティーアールティー",
    "RC": "アールシー", "AI": "エーアイ", "LED": "エルイーディー", "SD": "エスディー", "Wi-Fi": "ワイファイ",
    "Record": "レコード", "Stop": "ストップ",
    # 「E2E自動運転の歴史」のページ用
    "Maker Faire Tokyo": "メイカーフェア・トーキョー", "Raspberry Pi": "ラズベリーパイ", "Jetson Nano": "ジェットソン・ナノ",
    "Donkey Car": "ドンキーカー", "BEVFormer": "ベブフォーマー", "Transformer": "トランスフォーマー",
    "nuScenes": "ニューシーンズ", "NVIDIA": "エヌビディア", "JetBot": "ジェットボット", "DAVE-2": "デイブ・ツー",
    "UniAD": "ユニ・エーディー", "FaBo": "ファボ", "CNN": "シーエヌエヌ", "VAD": "ブイ・エー・ディー", "BEV": "ベブ",
    # 「データセット形式」のページ用
    "LiDAR": "ライダー",
    # 「DARPAグランド・チャレンジ」「Waymo と BEV 陣営」のページ用
    "DARPA": "ダーパ", "Stanley": "スタンレー", "Waymo": "ウェイモ", "Tesla": "テスラ", "Google": "グーグル",
}


def font(size, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def split_markup(text):
    """{表示|よみ} を (字幕, 読み) に分ける。"""
    show = re.sub(r"\{([^|}]*)\|([^}]*)\}", r"\1", text)
    say = re.sub(r"\{([^|}]*)\|([^}]*)\}", r"\2", text)
    for k in sorted(READINGS, key=len, reverse=True):
        say = say.replace(k, READINGS[k])
    return show, say


def sentences(text):
    return [s for s in re.findall(r"[^。]+。?", text) if s.strip()]


# ---------------------------------------------------------------- 音声
_client = None


def client():
    global _client
    if _client is None:
        from google import genai
        key = (pathlib.Path.home() / ".config/gemini/api_key").read_text().strip()
        _client = genai.Client(api_key=key, http_options={"api_version": "v1beta"})
    return _client


def tts(say):
    """読み上げ PCM (16bit mono 24kHz) を返す。キャッシュあり。"""
    h = hashlib.sha1(f"{TTS_MODEL}|{VOICE}|{STYLE}|{say}".encode()).hexdigest()[:16]
    path = CACHE / f"{h}.wav"
    if not path.exists():
        for attempt in range(5):
            try:
                r = client().interactions.create(
                    model=TTS_MODEL,
                    input=[{"type": "user_input", "content": [{
                        "type": "text", "text": say,
                        "annotations": [{"type": "speech_metadata", "style": STYLE}]}]}],
                    response_format={"type": "audio"},
                    generation_config={"speech_config": [{"voice": VOICE}]},
                )
                d = r.output_audio.data
                path.write_bytes(base64.b64decode(d) if isinstance(d, str) else d)
                break
            except Exception as e:  # noqa: BLE001
                if attempt == 4:
                    raise
                print("  TTS retry:", str(e)[:100])
                time.sleep(3 * (attempt + 1))
    with wave.open(str(path)) as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1 and w.getsampwidth() == 2
        return trim(w.readframes(w.getnframes()))


def trim(pcm, thresh=350, pad=0.06):
    """前後の無音を削る。"""
    import array
    a = array.array("h", pcm)
    n = len(a)
    i = 0
    while i < n and abs(a[i]) < thresh:
        i += 1
    j = n - 1
    while j > i and abs(a[j]) < thresh:
        j -= 1
    p = int(pad * RATE)
    return a[max(0, i - p):min(n, j + p)].tobytes()


# ---------------------------------------------------------------- 描画
def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=fnt) > width and cur:
            if ch in "、。）」ー・":            # 行頭禁則
                cur += ch
                continue
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def fit_font(draw, text, size, width, bold=True, min_size=22):
    while size > min_size and draw.textlength(text, font=font(size, bold)) > width:
        size -= 2
    return font(size, bold)


BOX = (40, 150, 1240, 572)   # 画像・カードの表示領域


def base_frame(video, idx, scene):
    """シーンごとに変わらない部分（ヘッダー・要点・カード）を描く。"""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    accent = ORANGE if scene.get("warn") else GREEN
    d.rectangle((0, 0, W, 66), fill=GREEN)
    d.text((40, 33), "FaBo JetRacer", font=font(24), fill=(200, 230, 201), anchor="lm")
    d.text((250, 33), video["title"], font=font(30), fill="white", anchor="lm")
    n = len(video["scenes"])
    d.text((W - 40, 33), f"{idx + 1} / {n}", font=font(24), fill="white", anchor="rm")
    # 要点
    d.rectangle((40, 86, 48, 134), fill=accent)
    hf = fit_font(d, scene["head"], 40, W - 110)
    d.text((64, 110), scene["head"], font=hf, fill=accent if scene.get("warn") else DARK, anchor="lm")
    # 表示領域
    d.rounded_rectangle((BOX[0] + 3, BOX[1] + 4, BOX[2] + 3, BOX[3] + 4), 14, fill=(215, 222, 217))
    d.rounded_rectangle(BOX, 14, fill="white", outline=accent if scene.get("warn") else (210, 218, 212), width=3)
    if "card" in scene:
        lines = scene["card"]
        size = 58 if len(lines) <= 3 else 46
        f = font(size)
        while max(d.textlength(t, font=f) for t in lines) > (BOX[2] - BOX[0] - 120):
            size -= 2
            f = font(size)
        step = int(size * 1.55)
        y = (BOX[1] + BOX[3]) // 2 - step * (len(lines) - 1) // 2
        left = len(lines) > 3 or all(re.match(r"^[0-9①-⑨]", t) for t in lines)
        x0 = (W - max(d.textlength(t, font=f) for t in lines)) // 2
        for t in lines:
            if left:
                d.text((x0, y), t, font=f, fill=DARK, anchor="lm")
            else:
                d.text((W // 2, y), t, font=f, fill=DARK, anchor="mm")
            y += step
    elif scene.get("diagram") == "pwm":
        draw_pwm(d)
    # 字幕帯
    d.rectangle((0, 590, W, H), fill=(24, 28, 26))
    return im


def draw_pwm(d):
    """パルス幅の違いを示す図。"""
    rows = [("短い", 0.25, "片側へ動く"), ("中くらい", 0.5, "中央・停止"), ("長い", 0.75, "反対側へ動く")]
    f, fs = font(30), font(26, False)
    for r, (label, duty, mean) in enumerate(rows):
        y0 = BOX[1] + 50 + r * 125
        hi, lo = y0, y0 + 60
        d.text((90, y0 + 30), f"オンが{label}", font=f, fill=DARK, anchor="lm")
        x = 360
        pts = [(x, lo)]
        for _ in range(3):
            wd = 190
            pts += [(x, hi), (x + wd * duty, hi), (x + wd * duty, lo), (x + wd, lo)]
            d.rectangle((x, hi, x + wd * duty, lo), fill=(200, 230, 201))
            x += wd
        d.line(pts, fill=GREEN, width=5)
        d.text((960, y0 + 30), "→ " + mean, font=fs, fill=DARK, anchor="lm")
    d.text((W // 2, BOX[3] - 26), "※ どの長さがどの動きになるかは車体ごとに違うので、調整が必要です",
           font=font(22, False), fill=(90, 98, 94), anchor="mm")


def load_scene_image(scene):
    if "img" not in scene:
        return None
    p = DOCS / scene["img"]
    im = Image.open(p).convert("RGB")
    bw, bh = BOX[2] - BOX[0] - 24, BOX[3] - BOX[1] - 24
    s = min(bw / im.width, bh / im.height)
    s = min(s, 2.2)  # 小さな画像を拡大しすぎない
    # ズーム分の余裕を持って一度だけ高品質に縮小
    return im.resize((max(1, int(im.width * s * 1.06)), max(1, int(im.height * s * 1.06))), Image.LANCZOS)


def paste_zoomed(frame, simg, t):
    """t: 0..1。ゆっくり 1.00→1.06 にズーム。"""
    z = (1.0 + 0.06 * t) / 1.06
    w, h = max(1, int(simg.width * z)), max(1, int(simg.height * z))
    im = simg.resize((w, h), Image.BILINEAR)
    bw, bh = BOX[2] - BOX[0] - 24, BOX[3] - BOX[1] - 24
    if w > bw or h > bh:
        l, tp = max(0, (w - bw) // 2), max(0, (h - bh) // 2)
        im = im.crop((l, tp, l + min(w, bw), tp + min(h, bh)))
    cx, cy = (BOX[0] + BOX[2]) // 2, (BOX[1] + BOX[3]) // 2
    frame.paste(im, (cx - im.width // 2, cy - im.height // 2))


def split_two(d, text, f, width):
    """字幕を読みやすい位置で2行に分ける（英単語の途中や行頭の句読点を避ける）。"""
    if d.textlength(text, font=f) <= width:
        return [text]
    best = None
    for k in range(2, len(text) - 1):
        a, b = text[:k], text[k:]
        if b[0] in "、。）」ー・ゃゅょっャュョッ" or a[-1] in "（「":
            continue
        if a[-1].isascii() and b[0].isascii() and a[-1] not in " _" and b[0] != " ":
            continue
        la, lb = d.textlength(a, font=f), d.textlength(b, font=f)
        if la > width or lb > width:
            continue
        score = abs(la - lb) - (260 if a[-1] == "、" else 0)
        if best is None or score < best[0]:
            best = (score, [a, b.strip()])
    return best[1] if best else None


def draw_subtitle(frame, text):
    d = ImageDraw.Draw(frame)
    size = 38
    while True:
        f = font(size)
        lines = split_two(d, text, f, W - 120)
        if lines or size <= 26:
            break
        size -= 2
    lines = lines or wrap(d, text, f, W - 120)
    step = int(size * 1.45)
    y = 648 - step * (len(lines) - 1) // 2
    for ln in lines:
        d.text((W // 2, y), ln, font=f, fill="white", anchor="mm")
        y += step


# ---------------------------------------------------------------- 組み立て
def build(video):
    slug = video["slug"]
    outdir = (DOCS / video["page"]).parent / "video"
    outdir.mkdir(exist_ok=True)
    scenes = video["scenes"]
    for s in scenes:
        if "img" in s:
            assert (DOCS / s["img"]).exists(), s["img"]

    parts = [split_markup(s["text"]) for s in scenes]
    client()  # スレッドに入る前に初期化
    with ThreadPoolExecutor(4) as ex:
        pcms = list(ex.map(tts, [say for _, say in parts]))

    raw_total = sum(len(p) / 2 / RATE for p in pcms) + GAP * (len(pcms) - 1) + TAIL
    tempo = max(1.0, raw_total / MAX_LEN)
    if tempo > 1.12:
        print(f"  !! {slug}: {raw_total:.1f}s は長すぎます。台本を短くしてください (tempo {tempo:.2f})")

    # 音声トラック（無音を挟んで連結）
    audio = b""
    timeline = []   # (scene_idx, start, end, [(sub, s, e)])
    t = 0.0
    for i, pcm in enumerate(pcms):
        dur = len(pcm) / 2 / RATE
        subs_show, subs_say = sentences(parts[i][0]), sentences(parts[i][1])
        if len(subs_show) != len(subs_say):
            subs_show, subs_say = [parts[i][0]], [parts[i][1]]
        tot = sum(len(x) for x in subs_say)
        cues, c = [], t
        for sh, sy in zip(subs_show, subs_say):
            dd = dur * len(sy) / tot
            cues.append((sh.strip(), c, c + dd))
            c += dd
        pad = TAIL if i == len(pcms) - 1 else GAP
        audio += pcm + b"\0\0" * int(pad * RATE)
        timeline.append((i, t, t + dur + pad, cues))
        t += dur + pad
    total = t
    wav = CACHE / f"_{slug}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(audio)

    out = outdir / f"{slug}.mp4"
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ff, "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(wav),
           "-filter_complex", f"[0:v]setpts=PTS/{tempo}[v];[1:a]atempo={tempo}[a]", "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "slow", "-crf", "24", "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "96k", "-ar", "48000", "-movflags", "+faststart", "-shortest", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nframes = int(total * FPS)
    cur, base, simg = -1, None, None
    poster = None
    for fi in range(nframes):
        tt = fi / FPS
        idx, s0, s1, cues = next(x for x in timeline if x[1] <= tt < x[2] or x is timeline[-1])
        if idx != cur:
            cur = idx
            base = base_frame(video, idx, scenes[idx])
            simg = load_scene_image(scenes[idx])
        fr = base.copy()
        if simg is not None:
            paste_zoomed(fr, simg, min(1.0, (tt - s0) / max(0.1, s1 - s0)))
        sub = next((c[0] for c in cues if c[1] <= tt < c[2]), cues[-1][0] if tt >= cues[-1][1] else "")
        if tt < cues[-1][2] + 0.25 and sub:
            draw_subtitle(fr, sub)
        d = ImageDraw.Draw(fr)
        d.rectangle((0, H - 6, int(W * tt / total), H), fill=(102, 187, 106))
        if poster is None and tt >= 0.5:
            poster = fr.copy()
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed: " + slug)
    poster.save(outdir / f"{slug}.jpg", quality=82)
    wav.unlink()
    print(f"  {slug}: {total / tempo:5.1f}s (原音声 {raw_total:.1f}s, tempo {tempo:.2f}) "
          f"{out.stat().st_size / 1e6:.1f}MB -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    want = set(sys.argv[1:])
    for v in VIDEOS:
        if not want or v["slug"] in want:
            build(v)
