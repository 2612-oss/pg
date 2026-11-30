<p align="center"><img src="banner/minimal-banner.png" alt="Snaptune"></p>

# Snaptune

**손짓 한 번(snap)으로, 지금 상황에 맞는 음악(tune)을.**
맥북 노치에 붙어 지금 듣는 곡을 보여 주고, 손짓과 상황을 보고 음악을 틀어 주는 앱.

| | |
|---|---|
| 🤘 **동작으로 장르** | 손·몸 동작 하나로 그 장르 플리 바로 |
| 👋 **손짓으로 재생** | 다음 곡 · 볼륨 · 좋아요 |
| 🎧 **DJ** | 시간 · 날씨 · 하는 일을 보고 알아서 계속, 들을수록 내 취향으로 |
| 💻 **노치 위젯** | 앨범커버 · 가사 · 재생, 끌어서 어디든 |
| 🎛 **빠른 설정** | 카메라 옆 다이얼로 모드 · 음악 앱 · DJ |
| 🍓 **라즈베리파이** | 웹캠 인식 · OLED 3개(곡 · 시계 · 가사) · 3D 프린트 케이스 |

Spotify · Apple Music · YouTube Music · YouTube · 멜론

## 설치

macOS 13 이상 · 애플 실리콘. 터미널에 붙여 넣고 Enter (업데이트도 같은 줄):

```bash
curl -fsSL https://github.com/2612-oss/pg/releases/latest/download/install.sh | bash
```

[dmg로 받기](https://github.com/2612-oss/pg/releases/latest/download/Snaptune.dmg) · 켜지면 노치에 마우스를 올려 Spotify 로그인

**라즈베리파이** (선택) — 파이 터미널에서. 이후엔 알아서 업데이트돼요.

```bash
curl -fsSL https://github.com/2612-oss/pg/releases/latest/download/pi-install.sh | bash
```

## 쓰는 법

- **설정** — 노치 우클릭 → 설정…, 자주 바꾸는 건 카메라 옆 다이얼
- **카메라** — 맥북 카메라 또는 라즈베리파이 웹캠. 기본 동작(rock · hiphop · jazz · 스와이프)이 처음부터 들어 있고, 내 동작도 녹화해 가르칠 수 있어요
- **모드** — 보통 · 인식만(조작 없이 알아보기만) · DJ

자세한 설명은 [docs/GUIDE.md](docs/GUIDE.md), 파이 쪽은 [pi/README.md](pi/README.md).

## 기술

| 영역 | 쓴 것 |
|---|---|
| 맥 앱 | Electron · Node.js |
| 동작 인식 | Python · OpenCV · MediaPipe · scikit-learn |
| 추천 | 맥락 밴딧 (베이즈 선형 회귀 + Thompson sampling) · Open-Meteo |
| 하드웨어 | Raspberry Pi · USB 웹캠 · OLED ×3 · 팬 |

## 개발

```bash
npm install
npm start          # 개발판 실행
npm run app        # 응용 프로그램 폴더에 설치
npm run dist       # dist/Snaptune.dmg
npm run release    # GitHub Releases 에 올리기
```

> Spotify 와 관계없는 개인 프로젝트예요. Spotify 는 Spotify AB 의 상표예요.
