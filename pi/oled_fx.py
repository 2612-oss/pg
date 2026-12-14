"""
oled_fx.py — OLED 효과 (oled.py 가 불러 씀)
============================================================
3화면 이어 쓰기 (Wide)
   OLED 3개를 384x64 한 장처럼 써요. 곡이나 장르가 바뀌면 빛줄기가 1번 → 3번 화면을 쓸고 지나가며
   큰 글자·앨범 그림을 드러내고, 잠깐 머문 뒤 다시 쓸고 지나가며 원래 화면으로 돌아가요.

     장르  ████████████████████████  하얗게 쓸고 →  ───────  락  ───────  (검게 쓸며 드러냄)
     곡    [앨범]  곡 제목 (크게)
                   가수

   통째로 미끄러지는 대신 "쓸고 지나가기"만 쓰는 이유: 2·3번 화면은 GPIO 로 만든 느린 I2C 라
   화면 전체를 보내면 0.1초 넘게 걸려요. 쓸기는 매 순간 줄기가 지나간 몇 칸만 바뀌어서
   (oled.py 의 send_changed 가 바뀐 칸만 보냄) 파이에서도 부드럽게 움직여요.
"""

import math

W = 128  # OLED 한 장 폭

# 3화면 지나가기 시간표 (초)
SONG_IN, SONG_HOLD, SONG_OUT = 0.55, 2.0, 0.45
GENRE_WHITE, GENRE_IN, GENRE_HOLD, GENRE_OUT = 0.4, 0.4, 1.2, 0.4
ART_WAIT = 1.5  # 곡이 바뀌고 앨범 그림을 이만큼까지 기다렸다가 지나감
BAR = 3  # 쓸고 가는 빛줄기 두께


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3  # 빨리 출발해서 천천히 멈춤


def fit(draw, text, font, width):
    """폭에 맞게 자르고 … 붙임"""
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text + "…"


def wrap(draw, text, font, width):
    """단어 단위로 줄 나눔 (한 단어가 너무 길면 글자 단위로)"""
    lines, cur = [], ""
    for word in text.split(" "):
        test = f"{cur} {word}".strip()
        if draw.textlength(test, font=font) <= width:
            cur = test
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for ch in word:
            if draw.textlength(cur + ch, font=font) > width and cur:
                lines.append(cur)
                cur = ""
            cur += ch
    if cur:
        lines.append(cur)
    return lines or [""]


# ---------------------------------------------------------------- 3화면 이어 쓰기

class Wide:
    """곡·장르가 바뀐 걸 보고, 세 화면을 가로지르는 그림을 시각마다 만들어 줌"""

    def __init__(self, fonts):
        self.font = fonts  # 크기 → 글꼴 (load_font)
        self.queue = []  # 기다리는 것 [(종류, 내용, 생긴 시각)]
        self.cur = None  # 지금 지나가는 것 {"kind", "data", "start", "before"}
        self.last_id = self.last_genre = None
        self.started = False

    @property
    def busy(self):
        return self.cur is not None or bool(self.queue)

    def watch(self, now, t):
        """맥에서 받은 곡 정보를 보고 바뀐 게 있으면 줄 세움 (켜자마자 받은 첫 정보는 안 띄움)"""
        tid, genre = now.get("id"), now.get("genre")
        if str(tid or "").startswith("yt:ad"):  # 유튜브 광고는 곡이 아님
            tid = None
        if not self.started:
            if tid or genre:
                self.started, self.last_id, self.last_genre = True, tid, genre
            return
        # 맥 연결이 잠깐 끊겨 빈 값이 와도 "바뀜"으로 치지 않음 (다시 붙을 때 같은 곡을 또 띄우지 않게)
        if genre and genre != self.last_genre:
            if self.last_genre is not None:
                self.queue.append(("genre", {"genre": genre, "dj": now.get("mode") == "dj"}, t))
            self.last_genre = genre
        if tid and tid != self.last_id:
            if self.last_id is not None:
                self.queue = [q for q in self.queue if q[0] != "song"]  # 곡이 연달아 바뀌면 마지막 것만
                self.queue.append(("song", {"id": tid, "title": now.get("title") or "", "artist": now.get("artist") or "",
                                            "wants_art": bool(now.get("art"))}, t))
            self.last_id = tid

    def frame(self, now, t, width, before):
        """지금 보여줄 384x64 그림 (지나가는 게 없으면 None). before = 시작할 때 화면들을 이어 붙인 그림"""
        if self.cur is None:
            if not self.queue:
                return None
            kind, data, at = self.queue[0]
            if kind == "song" and data["wants_art"] and t - at < ART_WAIT:
                if now.get("id") == data["id"] and now.get("_art64") is not None:
                    data["art"] = now["_art64"]
                else:
                    return None  # 앨범 그림이 아직 → 조금 기다림 (그동안은 원래 화면)
            self.queue.pop(0)
            if kind == "song" and "art" not in data and now.get("id") == data["id"]:
                data["art"] = now.get("_art64")
            self.cur = {"kind": kind, "data": data, "start": t, "before": before, "card": None}
        c = self.cur
        e = t - c["start"]
        if c["card"] is None:
            c["card"] = self._card(c["kind"], c["data"], width)
        if c["kind"] == "song":
            img = self._song(c, e, width)
        else:
            img = self._genre(c, e, width)
        if img is None:
            self.cur = None
        return img

    # 시각 e 의 그림 --------------------------------------------------
    def _sweep(self, under, over, x, bar=True):
        """x 왼쪽은 over, 오른쪽은 under. 경계에 빛줄기"""
        from PIL import ImageDraw

        img = under.copy()
        x = int(x)
        if x > 0:
            img.paste(over.crop((0, 0, x, over.height)), (0, 0))
        if bar and 0 < x < img.width:
            ImageDraw.Draw(img).rectangle((x, 0, x + BAR - 1, img.height - 1), fill="white")
        return img

    def _song(self, c, e, width):
        from PIL import Image

        black = Image.new("1", (width, 64), 0)
        if e < SONG_IN:
            return self._sweep(c["before"], c["card"], width * ease(e / SONG_IN))
        if e < SONG_IN + SONG_HOLD:
            return c["card"]
        if e < SONG_IN + SONG_HOLD + SONG_OUT:
            return self._sweep(c["card"], black, width * ease((e - SONG_IN - SONG_HOLD) / SONG_OUT))
        return None

    def _genre(self, c, e, width):
        from PIL import Image

        white, black = Image.new("1", (width, 64), 1), Image.new("1", (width, 64), 0)
        if e < GENRE_WHITE:
            return self._sweep(c["before"], white, width * ease(e / GENRE_WHITE), bar=False)
        e -= GENRE_WHITE
        if e < GENRE_IN:
            return self._sweep(white, c["card"], width * ease(e / GENRE_IN))
        e -= GENRE_IN
        if e < GENRE_HOLD:
            return c["card"]
        e -= GENRE_HOLD
        if e < GENRE_OUT:
            return self._sweep(c["card"], black, width * ease(e / GENRE_OUT))
        return None

    # 머무는 동안의 그림 ---------------------------------------------
    def _card(self, kind, data, width):
        from PIL import Image, ImageDraw

        img = Image.new("1", (width, 64), 0)
        d = ImageDraw.Draw(img)
        if kind == "genre":
            text = data["genre"]
            for size in (36, 32, 28, 24, 20, 16):  # 들어가는 가장 큰 글씨
                font = self.font(size)
                if d.textlength(text, font=font) <= W - 10:  # 가운데 화면 안 (화면 사이 테두리에 안 걸리게)
                    break
            tw = d.textlength(text, font=font)
            box = d.textbbox((0, 0), text, font=font)
            x, y = (width - tw) / 2, (46 - (box[3] - box[1])) / 2 - box[1]  # 아래 작은 글씨(y 50~) 위 칸 가운데
            d.text((x, y), text, font=font, fill="white")
            # 글자 양옆으로 뻗는 선 + 끝의 작은 칸 (세 화면이 한 장이라는 게 보이게)
            mid = 23
            d.line((6, mid, x - 12, mid), fill="white")
            d.line((x + tw + 12, mid, width - 7, mid), fill="white")
            d.rectangle((2, mid - 2, 6, mid + 2), fill="white")
            d.rectangle((width - 7, mid - 2, width - 3, mid + 2), fill="white")
            small = self.font(12)
            tag = "DJ 가 고른 장르" if data.get("dj") else "제스처로 고른 장르"
            d.text(((width - d.textlength(tag, font=small)) / 2, 50), tag, font=small, fill="white")
            return img

        # 곡: 화면 사이 테두리에 글자가 끊기지 않게 화면마다 한 가지씩
        #   1번 = 앨범 그림 (가운데)   2번 = 제목 (크게, 두 줄까지)   3번 = 가수   (화면이 2개면 2번에 제목 + 가수)
        cells = width // W
        art = data.get("art")
        if art is not None:
            img.paste(art, ((W - 64) // 2, 0))
        else:  # 그림 없는 곡: 테두리 + 음표
            d.rectangle((W // 2 - 30, 2, W // 2 + 29, 61), outline="white")
            d.text((W // 2 - 12, 12), "♪", font=self.font(30), fill="white")
        small = self.font(12)
        x2 = W + 4  # 2번 화면 안쪽
        room = W - 8
        d.text((x2, 1), "지금 곡", font=small, fill="white")
        if cells >= 3:
            self._block(d, data["title"], x2, 15, room, 49, (22, 18, 15))
            d.text((2 * W + 4, 1), "가수", font=small, fill="white")
            self._block(d, data["artist"], 2 * W + 4, 15, room, 49, (18, 15, 13))
        else:
            self._block(d, data["title"], x2, 15, room, 30, (18, 15))
            artist = self.font(13)
            d.text((x2, 48), fit(d, data["artist"], artist, room), font=artist, fill="white")
        return img

    def _block(self, d, text, x, y, width, height, sizes):
        """text 를 width 안에서 두 줄까지 — 들어가는 가장 큰 글씨로, height 칸 세로 가운데에"""
        for size in sizes:
            font = self.font(size)
            lines = wrap(d, text, font, width)
            if len(lines) <= 2 and len(lines) * (size + 3) <= height:
                break
        lines = lines[:2]
        if len(wrap(d, text, font, width)) > 2:
            lines[1] = fit(d, lines[1] + "…", font, width)
        step = size + 3
        top = y + (height - step * len(lines)) / 2
        for i, line in enumerate(lines):
            d.text((x, top + i * step), line, font=font, fill="white")
