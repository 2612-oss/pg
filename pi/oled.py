"""
oled.py — OLED(SSD1306, 128x64) 상태 표시 (기획서 4번)
============================================================
화면 종류 4가지 (가사는 가사가 없으면 상태 화면으로 바뀜)

  1) 곡 (song)    2) 지금 상황 (mode)  3) 가사 (lyrics)      가사가 없으면 → 상태 (status)
     지금 상황 = 시각 · 사람 | 보통 / 인식만 / DJ 모드 (DJ 는 반전) | 자리 비움 · 대신 트는 플랫폼 · 시간대 장르
     (예전 시계 화면은 "clock" 으로 그대로 쓸 수 있어요)
  ┌──────────┐   ┌──────────┐      ┌──────────┐
  │[락]     ▶│   │  14:32   │      │지금 부르는 │
  │곡 제목    │   │11월 16일 (월)│   │가사 한 줄  │
  │가수       │   │▶ 곡 제목  │      │·········· │
  │> rock    │   │          │      │다음 가사   │
  │▓▓▓░░░░░░ │   │          │      │          │
  └──────────┘   └──────────┘      └──────────┘
  가사는 맥 노치가 찾은 것(LRCLIB)을 /lyrics 로 받아서, 곡 진행 위치에 맞는 줄을 보여줘요.
    · 지금 줄은 잘리지 않는 가장 큰 글씨(22 → 12px, 나눔스퀘어 굵게)로, 줄 길이를 고르게 나눠 가운데에
    · 가는 선 = 지금 줄이 얼마나 지났는지 (채워진 만큼), 그 아래 다음 줄은 작게
    · 지금 줄이 아주 길면 다음 줄을 빼고 화면 전체를 써요
    · 전주·간주는 큰 ♪, 다음 가사 3초 전부터 점 3개가 하나씩 꺼져요 (언제 시작하는지 보이게)
  곡 화면: 맥이 DJ 모드면 장르 칸에 "DJ 장르", 인식만 모드면 제스처 줄에 "인식만 > 동작"

  상태 (status)
  ┌──────────┐   ┌──────────┐      ┌──────────┐
  │[락]     ▶│   │  14:32   │      │CPU  72°C │
  │곡 제목    │   │11월 16일 (월)│   │팬   켜짐  │
  │가수       │   │▶ 곡 제목  │      │인식 5.4fps│
  │> rock    │   │          │      │사람 보임  │
  │▓▓▓░░░░░░ │   │          │      │          │
  └──────────┘   └──────────┘      └──────────┘

OLED 를 몇 개 꽂았는지에 따라
  · 2개 이상 : 하나에 한 화면씩 고정 (config.json 의 "oled_screens" 순서대로: 곡 / 지금 상황 / 가사)
  · 1개     : 곡 → 지금 상황 → 가사 3장을 PAGE_SECONDS(8초)마다 넘김. 오른쪽 끝 점 3개가 지금 몇 번째 화면인지.
             동작을 유지하는 중이거나 제스처를 방금 보냈으면 곡 화면에 머무름 (게이지가 보이게)

OLED 3개 연결 (banner/oled3-wiring.png 도면)
  SSD1306 은 주소가 거의 다 0x3C 로 같아서, 한 I2C 선에 여러 개를 달 수 없어요.
  그래서 화면마다 다른 I2C 선(버스)에 달아요. 이 파이엔 /boot/firmware/config.txt 에 이미 선 2개가 더 켜져 있어요.
    1번 화면 (곡)   I2C 1 : SDA 3번 핀 (GPIO2),  SCL 5번 핀 (GPIO3)   (원래 쓰던 것)
    2번 화면 (상황) I2C 3 : SDA 11번 핀 (GPIO17), SCL 13번 핀 (GPIO27)  ← dtoverlay=i2c-gpio,bus=3,i2c_gpio_sda=17,i2c_gpio_scl=27
    3번 화면 (가사) I2C 5 : SDA 29번 핀 (GPIO5),  SCL 31번 핀 (GPIO6)   ← dtoverlay=i2c-gpio,bus=5,i2c_gpio_sda=5,i2c_gpio_scl=6
  "oled_screens": [{"bus": 1, "page": "song"}, {"bus": 3, "page": "mode"}, {"bus": 5, "page": "lyrics"}]
  안 꽂힌 화면은 15초마다 옆 스레드에서 다시 찾아봐요 (켜 둔 채로 꽂아도 됨).
  3·5번 선은 소프트웨어 I2C 라서, 화면이 없으면 찾는 데 1초쯤 걸려요 → 그래서 그리기와 따로 찾아요.

화면 출력 확인
  꽂혀 있든 아니든 화면마다 "지금 보여줄 그림"을 만들어 둬요 (screens[i].image).
  web.py 의 /api/oled 가 그 그림을 맥 설정 화면으로 보내서, OLED 를 안 봐도 무엇이 나오는지 확인할 수 있어요.
  identify() : 각 화면에 큰 번호(1, 2, 3)를 몇 초 띄움 → 어느 선이 어느 화면인지 확인

한글 글꼴: 나눔고딕을 써요 (setup.sh 가 sudo apt install fonts-nanum 으로 깔아줌).
  없으면 기본 글꼴로 바뀌는데, 그러면 한글(장르 이름, 한글 제목)이 안 보여요.
I2C 켜기: sudo raspi-config → Interface → I2C  (Ubuntu 는 /boot/firmware/config.txt 에 dtparam=i2c_arm=on)
  /dev/i2c-* 를 쓰려면 계정이 i2c 그룹에 있어야 해요: sudo usermod -aG i2c $USER

화면이 바뀔 때만 다시 그려요 (OLED 로 한 화면 보내는 데 시간이 걸려서).

효과 (oled_fx.py)
  · 3화면 이어 쓰기 : 곡·장르가 바뀌면 세 화면을 384x64 한 장처럼 — 빛줄기가 쓸고 지나가며 큰 글씨·앨범 그림
  · 켤 때 로고      : 1번에 Snaptune 아이콘이 솟고 점이 '탁' → 2·3번에 Snap | tune
  · 스냅 모션       : 제스처를 보낼 때마다 2번 가운데 아이콘이 톡, 양옆으로 빛줄기
"""

import threading
import time

from oled_fx import Wide

FONTS = [  # 앞에서부터 있는 걸 씀
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",  # 맥 (화면 출력 확인용 그림)
]
# 가사는 큰 글씨가 또렷한 나눔스퀘어 굵게를 먼저 (setup.sh 의 fonts-nanum 에 들어 있음)
LYRIC_FONTS = [
    "/usr/share/fonts/truetype/nanum/NanumSquareB.ttf",
    "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf",
] + FONTS
FONT_SIZE = 12
BIG_SIZE = 30  # 시계 숫자
LYRIC_SIZES = (22, 19, 16, 14, 12)  # 지금 가사: 이 중 "잘리지 않고 들어가는 가장 큰 글씨"
LYRIC_SIZES_FULL = (16, 14, 12)  # 다음 줄을 빼고 화면 전체를 써야 할 만큼 긴 줄
NEXT_SIZE = 12  # 다음 가사 (작게)
LYRIC_AREA = 48  # 다음 줄을 보여줄 때 지금 줄이 쓰는 높이 (그 아래: 진행 선 + 다음 줄)
LYRIC_STEPS = 12  # 진행 선을 몇 칸으로 나눠 그릴지 (칸이 바뀔 때만 다시 그림)
LINE = 14  # 한 줄 높이
PAGES = ["song", "mode", "lyrics", "status", "clock"]  # 화면 종류 (lyrics 는 가사가 없으면 status 로 바뀜)
ROTATE = ["song", "mode", "lyrics"]  # OLED 가 1개일 때 넘기는 순서
PAGE_NAMES = {"song": "곡", "mode": "상황", "lyrics": "가사", "status": "상태", "clock": "시계"}
DEFAULT_SCREENS = [{"bus": 1, "page": "song"}, {"bus": 3, "page": "mode"}, {"bus": 5, "page": "lyrics"}]
MODE_NAME = {"normal": "보통", "watch": "인식만", "dj": "DJ"}
MODE_DETAIL = {"normal": "제스처로 조작", "watch": "알아보기만 해요", "dj": "알아서 트는 중"}
LYRIC_LEAD = 250  # 가사를 살짝 먼저 보여줘야 노래와 맞아 보임 (ms, 노치와 같음)
RETRY = 15.0  # 안 꽂힌 화면을 다시 찾는 간격 (초)
PAGE_SECONDS = 8.0
HOLD_SONG = 4.0  # 제스처를 보낸 뒤 이만큼(초)은 곡 화면에 머무름
DOTS_W = 5  # 오른쪽 끝 화면 표시 점 자리
WEEK = "월화수목금토일"
ART = 44  # 곡 화면 왼쪽 위 앨범 그림 (정사각형, 글자 3줄 높이)
# 4x4 규칙 점 (Bayer) — 44px 에선 무작위로 흩뿌리는 것보다 또렷하고, 노치의 하프톤 느낌과 맞음
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def art_bitmap(png, size=ART):
    """앨범 그림(PNG 바이트) → OLED 용 흑백 점 그림 (size x size, PIL "1"). 못 읽으면 None"""
    import io

    from PIL import Image, ImageOps

    try:
        g = Image.open(io.BytesIO(png)).convert("L").resize((size, size), Image.LANCZOS)
    except Exception:
        return None
    g = ImageOps.autocontrast(g, cutoff=2)  # 어두운 앨범도 점이 보이게 명암을 넓힘
    out = Image.new("1", (size, size), 0)
    px, src = out.load(), g.load()
    for y in range(size):
        row = BAYER[y % 4]
        for x in range(size):
            if src[x, y] > (row[x % 4] + 0.5) * 16:  # 밝을수록 점이 많이 켜짐
                px[x, y] = 1
    return out


def load_font(size=FONT_SIZE):
    from PIL import ImageFont

    for path in FONTS:
        try:
            return ImageFont.truetype(path, size), True
        except OSError:
            pass
    return ImageFont.load_default(), False


def fit(draw, text, font, width):
    """글자가 width 를 넘으면 뒤를 잘라 .. 을 붙임"""
    text = text or ""
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "..", font=font) > width:
        text = text[:-1]
    return text + ".."


def draw_dots(draw, size, index, count):
    """오른쪽 끝에 세로로 점: 지금 화면은 채운 점, 나머지는 빈 점 (128x32 는 자리가 없어서 안 그림)"""
    w, h = size
    if count < 2 or h < 64:
        return
    top = h // 2 - (count * 6 - 2) // 2
    for i in range(count):
        y = top + i * 6
        box = (w - 4, y, w - 1, y + 3)
        if i == index:
            draw.rectangle(box, fill="white")
        else:
            draw.rectangle(box, outline="white")


def render(draw, font, size, now, last, candidate, hold, song, room=0):
    """곡 화면. draw 는 PIL 의 ImageDraw (OLED 가 없어도 그림 파일로 시험할 수 있게 따로 뺌)
    now: 맥의 /now 응답, last: 마지막 제스처, candidate/hold: 유지 중인 동작과 진행(0~1), song: 곡 진행(0~1)
    room: 오른쪽에 비워 둘 폭 (화면 표시 점 자리)"""
    w, h = size
    tw = w - room  # 글자를 쓸 수 있는 폭
    genre = now.get("genre") or "-"
    mode = now.get("mode")  # 맥의 모드: normal / watch(인식만) / dj
    if mode == "dj":
        genre = f"DJ {genre}" if now.get("genre") else "DJ"
    playing = bool(now.get("isPlaying"))
    small = h < 64  # 128x32 짜리: 제목 한 줄만
    # 앨범 그림이 있으면 왼쪽 위에 → 장르·제목·가수는 그 오른쪽으로 (제스처 줄·진행 바는 전체 폭 그대로)
    art = None if small else now.get("_art")
    ax = ART + 4 if art is not None else 0
    if art is not None:
        draw.bitmap((0, 0), art, fill="white")

    # 1줄: 장르 칸 (흰 바탕에 검은 글씨) + 재생 상태
    genre = fit(draw, genre, font, tw - ax - 22)
    gw = int(draw.textlength(genre, font=font)) + 10
    draw.rectangle((ax, 0, ax + gw, LINE), fill="white")
    draw.text((ax + 5, 0), genre, font=font, fill="black")
    if playing:
        draw.polygon([(w - 9, 2), (w - 9, 12), (w - 1, 7)], fill="white")  # ▶
    else:
        draw.rectangle((w - 9, 2, w - 7, 12), fill="white")  # Ⅱ
        draw.rectangle((w - 4, 2, w - 2, 12), fill="white")

    y = LINE + (0 if small else 2)
    holding = bool(candidate) and hold > 0

    if not small:
        draw.text((ax, y), fit(draw, now.get("title") or "", font, tw - ax), font=font, fill="white")
        draw.text((ax, y + LINE), fit(draw, now.get("artist") or "", font, tw - ax), font=font, fill="white")
        y += LINE * 2

    # 제스처 줄: 유지 중이면 게이지, 아니면 마지막 제스처 (작은 화면에선 평소에 제목)
    if holding:
        name = fit(draw, candidate, font, 54)
        draw.text((0, y), name, font=font, fill="white")
        x0 = 60
        draw.rectangle((x0, y + 2, tw - 1, y + 11), outline="white")
        draw.rectangle((x0, y + 2, x0 + int((tw - 1 - x0) * min(1.0, hold)), y + 11), fill="white")
    elif small:
        draw.text((0, y), fit(draw, now.get("title") or "", font, tw), font=font, fill="white")
    else:
        mark = "인식만 > " if mode == "watch" else "> "  # 인식만 모드: 알아보기만 하고 맥이 조작은 안 함
        draw.text((0, y), fit(draw, f"{mark}{last or '-'}", font, tw), font=font, fill="white")

    # 맨 아래: 곡 진행 바
    top = h - (2 if small else 5)
    draw.rectangle((0, top, w - 1, h - 1), outline="white")
    if song > 0:
        draw.rectangle((0, top, int((w - 1) * min(1.0, song)), h - 1), fill="white")


def render_clock(draw, font, big, size, now, clock, room=0):
    """시계 화면: 큰 시각, 날짜, (재생 중이면) 곡 제목"""
    w, h = size
    tw = w - room
    hhmm = time.strftime("%H:%M", clock)
    small = h < 64
    if small:  # 128x32: 시각 + 날짜 한 줄
        draw.text((0, 0), hhmm, font=big, fill="white")
        draw.text((int(draw.textlength(hhmm, font=big)) + 6, 9), f"{clock.tm_mon}/{clock.tm_mday}", font=font, fill="white")
        return
    x = (tw - draw.textlength(hhmm, font=big)) / 2
    draw.text((x, 0), hhmm, font=big, fill="white")
    date = f"{clock.tm_mon}월 {clock.tm_mday}일 ({WEEK[clock.tm_wday]})"
    draw.text(((tw - draw.textlength(date, font=font)) / 2, 34), date, font=font, fill="white")
    if now.get("title"):
        mark = "▶ " if now.get("isPlaying") else "Ⅱ "
        line = fit(draw, mark + now["title"], font, tw)
        draw.text(((tw - draw.textlength(line, font=font)) / 2, 50), line, font=font, fill="white")


SHORT_VIA = {"Apple Music": "Apple", "YouTube Music": "YT Music", "YouTube": "YouTube", "Spotify": "Spotify", "멜론": "멜론"}


def draw_logo(draw, cx, base, tick=0, live=True):
    """가운데 움직이는 Snaptune 아이콘 (작게): 막대 5개 + 점 + 빛살
    live (재생 중) 이면 막대가 출렁이고 빛살이 깜빡, 멈춤이면 가만히, 빛살 없음"""
    import math

    bw, gap = 4, 3
    heights = (12, 19, 26, 17, 10)
    x0 = cx - (5 * bw + 4 * gap) // 2
    for i, hgt in enumerate(heights):
        if live:
            hgt = max(4, round(hgt * (0.65 + 0.35 * abs(math.sin(tick * 0.9 + i * 1.3)))))
        bx = x0 + i * (bw + gap)
        draw.rectangle((bx, base - hgt, bx + bw - 1, base), fill="white")
    dy = base - heights[2] - 7  # 점은 가운데 막대 꼭대기(가장 클 때) 위에 고정
    draw.ellipse((cx - 2, dy - 2, cx + 2, dy + 2), fill="white")
    if live and tick % 4 != 3:
        r = 2 if tick % 2 else 0
        for vx, vy in ((-1, -0.55), (0, -1), (1, -0.55)):
            draw.line((cx + vx * 5, dy + vy * 5, cx + vx * (8 + r), dy + vy * (8 + r)), fill="white", width=2)


def mode_line(now):
    """양옆에 쓸 글자: (왼쪽 아래 줄, 오른쪽 가운데 줄, 오른쪽 아래 줄)"""
    left = "연습 중" if now.get("practice") else ""  # 평소엔 비워 둠 (모드 이름만으로 충분)
    via = now.get("via") or ""
    right = SHORT_VIA.get(via, via)
    sub = "자리 비움" if now.get("away") else "대신 재생" if now.get("fallback") else ""
    return left, right, sub


def render_mode(draw, font, fonts, size, now, info, clock, room=0, tick=0):
    """지금 상황 화면 (2번): 가운데 움직이는 로고 | 왼쪽 MODE (보통 · 인식만 · DJ) | 오른쪽 PLAY (음악 앱 · 사람)"""
    w, h = size
    tw = w - room
    mode = now.get("mode") or "normal"
    name = MODE_NAME.get(mode, mode)
    left, right, sub = mode_line(now)
    live = bool(now.get("isPlaying")) and not now.get("away")
    if h < 64:  # 128x32: 로고 | 모드 · 음악 앱
        draw_logo(draw, 16, 31, tick, live)
        draw.text((36, 0), name, font=fonts(16), fill="white")
        draw.text((36, 19), fit(draw, " · ".join(x for x in (right, sub or left) if x), font, tw - 36), font=font, fill="white")
        return
    label, small = fonts(10), fonts(11)
    col = 42  # 양옆 칸 너비 (가운데 로고 32 + 틈)

    def put(text, sizes, y, side, color="white"):
        for sz in sizes:
            f = fonts(sz)
            if draw.textlength(text, font=f) <= col:
                break
        text = fit(draw, text, f, col)
        x = 1 if side == "l" else tw - 1 - draw.textlength(text, font=f)
        draw.text((x, y), text, font=f, fill=color)
        return x, f

    draw_logo(draw, tw // 2, 58, tick, live)
    # 왼쪽: MODE / 보통 · 인식만 · DJ / 곡마다 · 시간대 장르
    put("MODE", (10,), 2, "l")
    if mode == "dj":  # DJ 는 반전 칸
        f = fonts(18)
        nb = draw.textbbox((3, 16), name, font=f)
        draw.rounded_rectangle((0, nb[1] - 3, nb[2] + 3, nb[3] + 3), radius=3, fill="white")
        draw.text((3, 16), name, font=f, fill="black")
    else:
        put(name, (18, 16, 14), 15, "l")
    if left:
        put(left, (11, 10), 44, "l")
    # 오른쪽: PLAY / 음악 앱 / 사람 · 자리 비움 · 대신 재생
    put("PLAY", (10,), 2, "r")
    put(right or "-", (13, 12, 11), 16, "r")
    people = info.get("people")
    who = sub or ((f"사람 {people}" if people else "사람 보임") if info.get("present") else "사람 없음")
    put(who, (11, 10), 44, "r")


def render_status(draw, font, size, info, room=0):
    """상태 화면: CPU 온도, 팬, 인식 속도, 사람이 보이는지"""
    w, h = size
    tw = w - room
    temp = info.get("temp")
    fan = info.get("fan")
    rows = [
        ("CPU", "-" if temp is None else f"{temp:.0f}°C" + (" 뜨거움" if temp >= 80 else "")),
        ("팬", {"on": "켜짐", "off": "꺼짐"}.get(fan, "조절 안 함")),
        ("인식", f"{info.get('fps', 0):.1f}fps"),
        ("사람", "보임" if info.get("present") else "안 보임"),
    ]
    if h < 64:
        rows = rows[:2]
    for i, (label, value) in enumerate(rows):
        y = i * (h // len(rows))
        draw.text((0, y), label, font=font, fill="white")
        draw.text((34, y), fit(draw, value, font, tw - 34), font=font, fill="white")


_lyric_fonts = {}


def lyric_font(size):
    """가사용 글꼴 (크기별로 한 번만 불러옴)"""
    if size not in _lyric_fonts:
        from PIL import ImageFont

        for path in LYRIC_FONTS:
            try:
                _lyric_fonts[size] = ImageFont.truetype(path, size)
                break
            except OSError:
                pass
        else:
            _lyric_fonts[size] = ImageFont.load_default()
    return _lyric_fonts[size]


def greedy(draw, text, font, width):
    """띄어쓰기에서 끊어 width 에 맞춰 여러 줄로. (줄들, 한 단어를 글자 단위로 잘랐는지)"""
    out, line, split = [], "", False
    for word in text.split():
        test = f"{line} {word}" if line else word
        if draw.textlength(test, font=font) <= width:
            line = test
            continue
        if line:
            out.append(line)
        while draw.textlength(word, font=font) > width:  # 한 단어가 한 줄보다 길면 글자 단위로
            cut = len(word)
            while cut > 1 and draw.textlength(word[:cut], font=font) > width:
                cut -= 1
            out.append(word[:cut])
            word = word[cut:]
            split = True
        line = word
    if line:
        out.append(line)
    return out, split


def balanced(draw, text, font, width):
    """greedy 와 줄 수는 같게, 대신 줄 길이를 고르게 (가운데 정렬했을 때 윗줄만 길고 아랫줄에 한 단어만 남지 않게)"""
    rows, split = greedy(draw, text, font, width)
    if len(rows) < 2 or split:
        return rows, split
    lo, hi = 1, int(width)
    while lo < hi:  # 줄 수가 늘지 않는 가장 좁은 폭
        mid = (lo + hi) // 2
        r, sp = greedy(draw, text, font, mid)
        if len(r) <= len(rows) and not sp:
            hi = mid
        else:
            lo = mid + 1
    return greedy(draw, text, font, hi)


def wrap(draw, text, font, width, rows):
    """긴 가사를 width 에 맞춰 여러 줄로. 줄이 rows 개를 넘으면 마지막 줄 끝을 .."""
    out, _ = balanced(draw, text, font, width)
    if len(out) > rows:
        out = out[:rows - 1] + [fit(draw, " ".join(out[rows - 1:]), font, width)]
    return out


def fit_lyric(draw, text, width, area, sizes):
    """잘리지 않고 area 높이에 들어가는 가장 큰 글씨: (글꼴, 줄들, 줄 높이) 또는 None"""
    for size in sizes:
        font = lyric_font(size)
        lh = size + 2
        rows, split = balanced(draw, text, font, width)
        if len(rows) * lh <= area + 2 and not split:
            return font, rows, lh
    return None


_last_pos = {"id": None, "pos": 0.0}


def play_pos(now):
    """지금 재생 위치 (ms). 맥에 1초에 한 번만 물어보니까 그 사이는 시계로 더해요.
    맥 소식이 조금 늦게 와서 위치가 1~2초 뒤로 가면 무시해요 → 가사가 앞 줄 ↔ 새 줄로 깜빡이지 않게.
    (그보다 많이 뒤로 가면 진짜로 되감은 것)"""
    pos = now.get("progress") or 0
    playing = bool(now.get("isPlaying"))
    if playing and now.get("_at"):
        pos += (time.monotonic() - now["_at"]) * 1000
    last = _last_pos
    if playing and now.get("id") == last["id"] and last["pos"] - 2000 < pos < last["pos"]:
        pos = last["pos"]
    last["id"], last["pos"] = now.get("id"), pos
    return pos


_base_cache = {}


def base_size(draw, lines, width, area, sizes):
    """이 곡의 기본 글씨 크기: 가사 줄의 80% 이상이 잘리지 않고 들어가는 가장 큰 크기.
    줄마다 제일 크게 하면 22px ↔ 14px 로 들쭉날쭉해서 어색해요 → 이 크기보다 크게는 안 써요 (안 들어가는 줄만 작게).
    곡마다 한 번만 셈 (줄 바꿈 수만 세서 빠름)"""
    key = (width, area, sizes)
    hit = _base_cache.get(key)
    if hit and hit[0] is lines:
        return hit[1]
    texts = [l["text"] for l in lines if l["text"]]
    best = sizes[-1]
    for size in sizes:
        font, lh = lyric_font(size), size + 2
        ok = 0
        for t in texts:
            rows, split = greedy(draw, t, font, width)
            ok += len(rows) * lh <= area + 2 and not split
        if not texts or ok >= 0.8 * len(texts):
            best = size
            break
    _base_cache[key] = (lines, best)
    return best


def lyric_lines(now, lead=LYRIC_LEAD):
    """가사가 있으면 (지금 줄 번호, 지금 줄, 다음 줄, 지금 줄이 지난 정도 0~1, 다음 가사까지 ms, 가사 전체). 없으면 None
    줄 번호 -1 = 첫 가사 전 (전주). 다음 가사까지 ms 는 다음 가사가 없으면 None
    lead: 이만큼(ms) 먼저 보여줌 (노래와 맞아 보이게 + 화면에 그리는 데 걸리는 시간)"""
    lines = now.get("_lyrics")
    if not lines:
        return None
    pos = play_pos(now) + lead
    i = -1
    while i + 1 < len(lines) and lines[i + 1]["t"] <= pos:
        i += 1
    cur = lines[i]["text"] if i >= 0 else ""
    k = next((k for k in range(i + 1, len(lines)) if lines[k]["text"]), None)  # 다음 "글자가 있는" 줄
    nxt = lines[k]["text"] if k is not None else ""
    start = lines[i]["t"] if i >= 0 else 0
    end = lines[i + 1]["t"] if i + 1 < len(lines) else max(start + 4000, now.get("duration") or 0)
    frac = max(0.0, min(1.0, (pos - start) / max(1, end - start))) if i >= 0 else 0.0
    wait = lines[k]["t"] - pos if k is not None else None
    return i, cur, nxt, frac, wait, lines


def lyric_countdown(lyric):
    """전주·간주 끝 3초: 3 → 2 → 1 (그 밖엔 0)"""
    _, cur, _, _, wait, _ = lyric
    if cur or wait is None or wait > 3000:
        return 0
    return max(1, min(3, int(wait // 1000) + 1))


def lyric_key(lyric, small):
    """가사 화면이 바뀌었는지 볼 값 (줄 · 진행 선 칸 · 카운트다운이 바뀔 때만 다시 그림)"""
    i, cur, nxt, frac, _, _ = lyric
    step = int(frac * LYRIC_STEPS) if cur and nxt and not small else 0
    return i, step, lyric_countdown(lyric)


def render_lyrics(draw, font, size, lyric, room=0):
    """가사 화면
      지금 줄: 잘리지 않는 가장 큰 글씨(22 → 12px, 단 이 곡의 기본 크기까지만)로, 줄 길이를 고르게 나눠 가운데 정렬
      그 아래: 지금 줄이 얼마나 지났는지 채워지는 가는 선 + 다음 줄(작게)
      지금 줄이 너무 길면 다음 줄을 빼고 화면 전체를 써요
      전주·간주: 큰 ♪, 다음 가사 3초 전부터 점 3개가 하나씩 꺼짐"""
    w, h = size
    tw = w - room
    cx = tw / 2
    _, cur, nxt, frac, _, lines = lyric
    small = h < 64
    show_next = not small and bool(nxt)
    area = LYRIC_AREA if show_next else h
    if cur:
        sizes = LYRIC_SIZES_FULL if small else LYRIC_SIZES
        top_size = base_size(draw, lines, tw - 2, area, sizes)  # 이 곡에서 쓰는 가장 큰 글씨
        got = fit_lyric(draw, cur, tw - 2, area, tuple(x for x in sizes if x <= top_size))
        if got is None and show_next:  # 다음 줄을 빼면 들어감
            show_next, area = False, h
            got = fit_lyric(draw, cur, tw - 2, area, tuple(x for x in LYRIC_SIZES_FULL if x <= max(top_size, 12)))
        if got is None:  # 그래도 길면 제일 작은 글씨로 넣고 끝을 ..
            f, lh = lyric_font(12), 14
            rows = wrap(draw, cur, f, tw - 2, max(1, area // lh))
        else:
            f, rows, lh = got
        top = (area - len(rows) * lh) / 2
        for k, row in enumerate(rows):
            draw.text((cx, top + k * lh + lh / 2), row, font=f, fill="white", anchor="mm")
    else:
        count = lyric_countdown(lyric)
        note = lyric_font(26 if not small else 18)
        y = area / 2 - (5 if count and not small else 0)
        draw.text((cx, y), "♪", font=note, fill="white", anchor="mm")
        if count and not small:
            for k in range(3):
                x = cx - 12 + k * 12
                box = (x - 2, y + 14, x + 2, y + 18)
                if k < count:
                    draw.ellipse(box, fill="white")
                else:
                    draw.ellipse(box, outline="white")
    if show_next:
        x0, x1, y = 10, tw - 11, LYRIC_AREA + 1
        for x in range(x0, x1 + 1, 2):  # 점선 = 남은 시간, 채운 선 = 지난 시간
            draw.point((x, y), fill="white")
        if cur:
            fill_to = x0 + int((x1 - x0) * int(frac * LYRIC_STEPS) / LYRIC_STEPS)
            if fill_to > x0:
                draw.line((x0, y, fill_to, y), fill="white")
        nf = lyric_font(NEXT_SIZE)
        draw.text((cx, (LYRIC_AREA + 3 + h) / 2 + 1), fit(draw, nxt, nf, tw - 2), font=nf, fill="white", anchor="mm")


def render_identify(draw, big, font, size, number, bus, page):
    """화면 번호 확인: 큰 번호 + 어느 I2C 선인지 + 무슨 화면을 맡았는지"""
    w, h = size
    draw.rectangle((0, 0, w - 1, h - 1), outline="white")
    draw.text((8, (h - 30) // 2 - 4), str(number), font=big, fill="white")
    draw.text((40, 6 if h >= 64 else 2), f"I2C {bus}", font=font, fill="white")
    draw.text((40, 24 if h >= 64 else 16), f"{PAGE_NAMES.get(page, page)} 화면", font=font, fill="white")


def song_ratio(now):
    """곡이 얼마나 지났는지 0~1. 맥에 1초에 한 번만 물어보니까 그 사이는 시계로 더해요"""
    dur = now.get("duration") or 0
    if not dur:
        return 0.0
    return max(0.0, min(1.0, play_pos(now) / dur))


def page_bytes(image):
    """1비트 그림 → SSD1306 메모리 모양 (8줄 묶음 × 칸, 한 바이트의 0번 비트 = 묶음의 맨 윗줄)"""
    import numpy as np

    a = np.asarray(image, dtype=np.uint8)
    h, w = a.shape
    a = a.reshape(h // 8, 8, w).astype(np.uint16)
    return (a << np.arange(8, dtype=np.uint16)[None, :, None]).sum(axis=1).astype(np.uint8)


def send_changed(device, image, before):
    """지난번과 달라진 부분(8줄 묶음 × 칸 범위)만 OLED 로 보냄 → (지금 화면 메모리, 보낸 바이트 수)
    한 화면을 통째로 보내면 I2C 로 0.1초 넘게 걸려서 위에서부터 그려지는 게 보여요 (특히 GPIO 로 만든 I2C 3·5).
    진행 선 · 카운트다운 점처럼 조금 바뀔 땐 그 부분만 가서 바로 바뀌어요"""
    import numpy as np

    cur = page_bytes(device.preprocess(image))
    if before is None or before.shape != cur.shape:
        p0, p1, c0, c1 = 0, cur.shape[0] - 1, 0, cur.shape[1] - 1
    else:
        diff = cur != before
        if not diff.any():
            return cur, 0
        rows, cols = np.flatnonzero(diff.any(axis=1)), np.flatnonzero(diff.any(axis=0))
        p0, p1, c0, c1 = int(rows[0]), int(rows[-1]), int(cols[0]), int(cols[-1])
    const, start = device._const, device._colstart
    device.command(const.COLUMNADDR, start + c0, start + c1, const.PAGEADDR, p0, p1)
    data = cur[p0:p1 + 1, c0:c1 + 1].tobytes()
    device.data(list(data))
    return cur, len(data)


class Screen:
    """OLED 하나 (안 꽂혀 있어도 그림은 만들어 둠 → 화면 출력 확인용)"""

    def __init__(self, number, bus, page, height):
        self.number, self.bus, self.page, self.height = number, bus, page, height
        self.device = None
        self.tried_at = -RETRY
        self.trying = False
        self.key = None  # 마지막으로 그린 내용
        self.image = None  # 마지막으로 그린 그림 (PIL, 128 x height)
        self.shown = page  # 지금 보여주는 화면 (넘기기 중엔 바뀜)
        self.sent = None  # OLED 에 지금 들어 있는 것 (바뀐 부분만 보내려고)
        self.draw_ms = 100.0  # 화면 대부분을 보낼 때 걸리는 시간 (재서 맞춰 감) → 가사를 그만큼 먼저 그리기 시작

    @property
    def connected(self):
        return self.device is not None

    def connect(self, now, wait=False):
        """15초에 한 번만, 옆 스레드에서 찾아봄 (화면이 없는 선은 찾는 데 1초쯤 걸려서 그리기를 막지 않게).
        wait=True 면 끝날 때까지 기다림 (켤 때 한 번)"""
        if self.device or self.trying or now - self.tried_at < RETRY:
            return
        self.tried_at, self.trying = now, True
        job = threading.Thread(target=self._find, daemon=True)
        job.start()
        if wait:
            job.join(3.0)

    def _find(self):
        try:
            from luma.core.interface.serial import i2c
            from luma.oled.device import ssd1306

            device = ssd1306(i2c(port=self.bus, address=0x3C), height=self.height)
            self.key = None  # 처음부터 다시 그리게
            self.sent = None
            self.device = device
            print(f"[OLED] {self.number}번 화면 연결됨 (I2C {self.bus}, {PAGE_NAMES.get(self.page)})", flush=True)
        except Exception:
            self.device = None
        finally:
            self.trying = False

    def send(self, image):
        if not self.device:
            return
        try:
            t = time.monotonic()
            try:
                self.sent, n = send_changed(self.device, image, self.sent)
            except (ImportError, AttributeError):  # numpy 가 없거나 luma 가 달라졌으면 통째로
                self.device.display(image)
                self.sent, n = None, 1024
            if n >= 512:  # 화면 절반 넘게 (가사 줄이 바뀔 때처럼)
                self.draw_ms = self.draw_ms * 0.7 + (time.monotonic() - t) * 1000 * 0.3
        except Exception as e:  # 선이 빠짐 → 나중에 다시 찾음
            print(f"[OLED] {self.number}번 화면 끊김 (I2C {self.bus}, {e.__class__.__name__})", flush=True)
            self.device = None
            self.sent = None


class Oled:
    def __init__(self, cfg=None):
        cfg = cfg or {}
        self.enabled = cfg.get("oled", True)
        height = int(cfg.get("oled_height", 64))  # 128x32 짜리면 config.json 에 "oled_height": 32
        self.pages = [p for p in (cfg.get("oled_pages") or ROTATE) if p in PAGES] or ["song"]
        self.page_seconds = max(2.0, float(cfg.get("oled_page_seconds", PAGE_SECONDS)))
        wanted = cfg.get("oled_screens") or DEFAULT_SCREENS
        self.screens = [Screen(i + 1, int(s.get("bus", 1)), s.get("page") if s.get("page") in PAGES else PAGES[i % 3],
                               int(s.get("height", height))) for i, s in enumerate(wanted)]
        self.page, self.page_at = 0, time.monotonic()
        self.last_seen_gesture, self.gesture_at = None, 0.0
        self.identify_until = 0.0
        self.font, korean = load_font()
        self.big, _ = load_font(BIG_SIZE)
        self.big32, _ = load_font(22)
        self.fonts = {}  # 크기 → 글꼴 (3화면 이어 쓰기의 큰 글씨)
        self.wide = Wide(self._font)  # 3화면 이어 쓰기 (oled_fx.py)
        self._pool = None  # 3화면을 동시에 보낼 때 쓰는 스레드들 (처음 쓸 때 만듦)
        self.wide.boot()  # 켤 때 로고 (화면이 2개 이상일 때)
        self.snap_at, self._snap_seen = 0.0, 0.0  # 제스처를 보낸 시각 (인식 스레드가 적음) → 스냅 모션
        if self.enabled:
            for s in self.screens:
                s.connect(time.monotonic(), wait=True)
            got = [s for s in self.screens if s.connected]
            print(f"[OLED] {len(got)}개 연결됨 ({', '.join(f'{s.number}번 I2C {s.bus}' for s in got) or '없음'})"
                  f"{'' if korean else ', 한글 글꼴 없음: sudo apt install fonts-nanum'}", flush=True)

    @property
    def rotating(self):
        """꽂힌 화면이 하나뿐이면 그 화면 하나가 3장을 넘겨요"""
        return sum(s.connected for s in self.screens) <= 1

    def identify(self, seconds=5.0):
        """각 화면에 큰 번호를 seconds 초 동안 띄움"""
        self.identify_until = time.monotonic() + seconds
        for s in self.screens:  # 꽂아 둔 화면이 있으면 바로 다시 찾아봄
            s.tried_at = -RETRY

    def rotate_page(self, last, holding):
        """넘기기: 지금 보여줄 화면 이름. 동작을 유지 중이거나 제스처를 방금 보냈으면 곡 화면에 머무름"""
        t = time.monotonic()
        if last != self.last_seen_gesture:
            self.last_seen_gesture, self.gesture_at = last, t
        if "song" in self.pages and (holding or t - self.gesture_at < HOLD_SONG):
            self.page, self.page_at = self.pages.index("song"), t  # 끝나면 곡 화면부터 다시 8초
        elif t - self.page_at >= self.page_seconds:
            self.page, self.page_at = (self.page + 1) % len(self.pages), t
        return self.pages[self.page]

    def _font(self, size):
        if size not in self.fonts:
            self.fonts[size] = load_font(size)[0]
        return self.fonts[size]

    def show(self, now, last, candidate, hold, info=None):
        """info: 상태 화면용 { 'temp', 'fan', 'fps', 'present' }
"""
        from PIL import Image, ImageDraw

        now, info = now or {}, info or {}
        t = time.monotonic()
        if self.enabled:
            for s in self.screens:
                s.connect(t)
        rotating = self.rotating
        identify = t < self.identify_until
        page_now = self.rotate_page(last, bool(candidate) and hold > 0) if rotating else None

        # 3화면 이어 쓰기: 곡·장르가 바뀌면 1 → 3번 화면을 가로질러 지나감 (화면이 2개 이상 꽂혀 있을 때)
        wide = [s for s in sorted(self.screens, key=lambda x: x.number) if s.height >= 64]
        self.wide.watch(now, t)
        if self.snap_at > self._snap_seen:
            self._snap_seen = self.snap_at
            self.wide.snap(t)
        if rotating or identify or len(wide) < 2:
            self.wide.queue, self.wide.cur = [], None
        elif self.wide.busy:
            before = None
            if self.wide.cur is None:  # 시작하는 순간의 화면들을 이어 붙임 (빛줄기가 이걸 덮으며 지나감)
                before = Image.new("1", (128 * len(wide), 64), 0)
                for i, s in enumerate(wide):
                    if s.image is not None and s.image.size == (128, 64):
                        before.paste(s.image, (i * 128, 0))
            frame = self.wide.frame(now, t, 128 * len(wide), before)
            if frame is not None:
                for i, s in enumerate(wide):
                    s.image, s.key = frame.crop((i * 128, 0, (i + 1) * 128, 64)), None
                self._send_together(wide)
                return
        song = song_ratio(now)
        clock = time.localtime()
        main = self._main()
        # 바뀐 화면만 다 그려 둔 뒤 한꺼번에 동시에 보냄 (3화면이 같이 바뀌게)
        changed = []
        for s in self.screens:
            # 넘기기 중엔: 꽂힌 그 하나(main)가 넘기고, 나머지(미리보기)는 맡은 화면 그대로
            page = page_now if rotating and s is main else s.page
            # 그리는 데 걸리는 시간의 절반만큼 더 먼저 → 화면이 다 그려지는 가운데쯤이 노래와 맞음
            lyric = lyric_lines(now, LYRIC_LEAD + min(300.0, s.draw_ms) / 2) if page == "lyrics" else None
            if page == "lyrics" and lyric is None:
                page = "status"  # 가사가 없으면 상태 화면
            s.shown = page
            dots = rotating and s is main and len(self.pages) > 1 and s.height >= 64
            w, h = 128, s.height
            room = DOTS_W if dots else 0
            # 화면에 보이는 것이 하나라도 바뀌었을 때만 다시 그림
            if identify:
                key = ("identify", s.number)
            elif page == "song":
                key = (page, now.get("genre"), now.get("mode"), now.get("title"), now.get("artist"), bool(now.get("isPlaying")),
                       now.get("art"), now.get("_art") is not None,
                       last, candidate if hold > 0 else None, round(hold * 16), int(song * w))
            elif page == "clock":
                key = (page, clock.tm_hour, clock.tm_min, clock.tm_mday, now.get("title"), bool(now.get("isPlaying")))
            elif page == "mode":
                # 재생 중이면 가운데 로고가 출렁 (초당 5번, 바뀐 칸만 보내서 가벼움)
                tick = int(t * 5) if now.get("isPlaying") and not now.get("away") else 0
                key = (page, tick, clock.tm_hour, clock.tm_min, now.get("mode"), mode_line(now),
                       bool(info.get("present")), info.get("people"))
            elif page == "lyrics":
                key = (page, now.get("id"), lyric_key(lyric, h < 64))
            else:
                key = (page, round(info.get("temp") or 0), info.get("fan"), round(info.get("fps", 0)), bool(info.get("present")))
            key = (key, dots and self.page, s.connected)
            if key == s.key:
                continue
            s.key = key
            img = Image.new("1", (w, h), 0)
            d = ImageDraw.Draw(img)
            if identify:
                render_identify(d, self.big if h >= 64 else self.big32, self.font, (w, h), s.number, s.bus, s.page)
            elif page == "song":
                render(d, self.font, (w, h), now, last, candidate, hold, song, room)
            elif page == "clock":
                render_clock(d, self.font, self.big if h >= 64 else self.big32, (w, h), now, clock, room)
            elif page == "mode":
                render_mode(d, self.font, self._font, (w, h), now, info, clock, room, tick)
            elif page == "lyrics":
                render_lyrics(d, self.font, (w, h), lyric, room)
            else:
                render_status(d, self.font, (w, h), info, room)
            if dots and not identify:
                draw_dots(d, (w, h), self.page, len(self.pages))
            s.image = img
            changed.append(s)
        if self.enabled:
            self._send_together(changed)

    def _send_together(self, screens):
        """여러 화면을 동시에 보냄 (화면마다 I2C 선이 따로라서 같이 보낼 수 있음).
        하나씩 보내면 느린 GPIO I2C(2·3번) 때문에 3번 화면이 매번 늦게 바뀌어 3화면이 어긋나 보여요"""
        live = [s for s in screens if s.device is not None and s.image is not None]
        if len(live) <= 1:
            for s in live:
                s.send(s.image)
            return
        if self._pool is None:
            from concurrent.futures import ThreadPoolExecutor
            self._pool = ThreadPoolExecutor(max_workers=len(self.screens), thread_name_prefix="oled")
        jobs = [self._pool.submit(s.send, s.image) for s in live]
        for j in jobs:
            try:
                j.result(timeout=2)
            except Exception:
                pass

    def _main(self):
        """넘기기를 맡는 화면: 꽂힌 것, 없으면 첫 번째"""
        return next((s for s in self.screens if s.connected), self.screens[0])

    def preview(self):
        """화면 출력 확인용: [{ number, bus, page, shown, connected, png(base64) }]"""
        import base64
        import io

        out = []
        for s in self.screens:
            png = None
            if s.image is not None:
                buf = io.BytesIO()
                s.image.save(buf, "PNG")
                png = base64.b64encode(buf.getvalue()).decode()
            out.append({"number": s.number, "bus": s.bus, "page": s.page, "shown": s.shown,
                        "connected": s.connected, "height": s.height, "png": png})
        return {"enabled": bool(self.enabled), "rotating": self.rotating, "screens": out,
                "names": PAGE_NAMES, "identify": time.monotonic() < self.identify_until}


if __name__ == "__main__":
    # 시험: python oled.py  → oled-test.png 로 화면 모양 저장 (OLED 없이도 됨)
    #   윗줄 128x64 (곡 / 곡·게이지 / 시계 / 상태), 아랫줄 128x32
    from PIL import Image, ImageDraw

    font, _ = load_font()
    big, _ = load_font(BIG_SIZE)
    big32, _ = load_font(22)
    now = {"genre": "힙합", "title": "Curious George", "artist": "Nate Rose", "isPlaying": True, "progress": 60000, "duration": 180000}
    long = {"genre": "락", "title": "아주 긴 한글 제목이 들어가면 이렇게 잘려요", "artist": "가수 이름", "isPlaying": False, "progress": 150000, "duration": 180000}
    info = {"temp": 72.4, "fan": "on", "fps": 5.4, "present": True}
    clock = time.strptime("2026-11-16 14:32", "%Y-%m-%d %H:%M")
    shots = [
        ("song", lambda d, s: render(d, font, s, now, "hiphop", None, 0.0, song_ratio(now), DOTS_W), 0),
        ("song", lambda d, s: render(d, font, s, long, "swipe_right", "rock", 0.6, song_ratio(long), DOTS_W), 0),
        ("clock", lambda d, s: render_clock(d, font, big if s[1] >= 64 else big32, s, now, clock, DOTS_W), 1),
        ("status", lambda d, s: render_status(d, font, s, info, DOTS_W), 2),
    ]
    def paint_small(d, s, page):  # 128x32 는 점 자리 없이
        if page == 0:
            render(d, font, s, long if d is None else now, "hiphop", None, 0.0, song_ratio(now))
        elif page == 1:
            render_clock(d, font, big32, s, now, clock)
        else:
            render_status(d, font, s, info)

    sheet = Image.new("1", (132 * len(shots) - 4, 64 + 4 + 32), 0)
    for i, (_, paint, page) in enumerate(shots):
        for h, oy in ((64, 0), (32, 68)):
            img = Image.new("1", (128, h), 0)
            d = ImageDraw.Draw(img)
            paint(d, (128, h)) if h >= 64 else paint_small(d, (128, h), page)
            draw_dots(d, (128, h), page, 3)
            sheet.paste(img, (i * 132, oy))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save("oled-test.png")
    print("oled-test.png 저장")
