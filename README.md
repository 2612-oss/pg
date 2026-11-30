<div align="center">

<img src="brand/icon.png" width="96" alt="">

# Snaptune

**손짓 한 번, 지금 상황에 딱 맞는 음악.**

맥북 노치에 붙어 지금 듣는 곡을 보여 주고, 손짓과 상황을 보고 음악을 틀어 주는 앱

[![release](https://img.shields.io/github/v/release/2612-oss/pg?style=flat-square&color=8b5cf6&label=release)](https://github.com/2612-oss/pg/releases/latest)
![macOS](https://img.shields.io/badge/macOS_13+-Apple_Silicon-1f1f1f?style=flat-square&logo=apple&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry_Pi-선택-c51a4a?style=flat-square&logo=raspberrypi&logoColor=white)

[**설치**](#-설치) · [기능](#-기능) · [동작 원리](#-동작-원리) · [하드웨어](#-하드웨어) · [자세한 안내](docs/GUIDE.md)

<br>

<img src="banner/minimal-banner.png" alt="손짓 한 번, 음악이 바뀌는 노치">

</div>

<br>

## ✨ 기능

<table>
<tr>
<td width="33%" valign="top">

### 🤘 동작으로 장르
손·몸 동작 하나로<br>그 장르 플리 바로

</td>
<td width="33%" valign="top">

### 👋 손짓으로 재생
다음 곡 · 볼륨 · 좋아요<br>학습 없이 스와이프로

</td>
<td width="33%" valign="top">

### 🎧 DJ
시간 · 날씨 · 하는 일을 보고<br>알아서 계속, 들을수록 내 취향으로

</td>
</tr>
<tr>
<td valign="top">

### 💻 노치 위젯
앨범커버 · 가사 · 재생 버튼<br>끌어서 어디든

</td>
<td valign="top">

### 🎛 빠른 설정
카메라 옆 다이얼로<br>모드 · 음악 앱 · DJ

</td>
<td valign="top">

### 🎵 음악 앱 5개
Spotify · Apple Music · YouTube Music<br>YouTube · 멜론

</td>
</tr>
</table>

### 모드

<img src="docs/img/modes.png" alt="보통 · 인식만 · DJ">

<br>

## 📦 설치

macOS 13 이상 · 애플 실리콘. 터미널에 붙여 넣고 Enter — 업데이트도 같은 줄이에요.

```bash
curl -fsSL https://github.com/2612-oss/pg/releases/latest/download/install.sh | bash
```

터미널이 낯설다면 [**Snaptune.dmg**](https://github.com/2612-oss/pg/releases/latest/download/Snaptune.dmg) 를 받아 Applications 로 끌어다 놓으세요. 켜지면 노치에 마우스를 올려 Spotify 로그인.

<details>
<summary><b>🍓 라즈베리파이로 인식하기</b> (선택)</summary>
<br>

파이 터미널에 한 줄. 이후엔 6시간마다 알아서 업데이트돼요.

```bash
curl -fsSL https://github.com/2612-oss/pg/releases/latest/download/pi-install.sh | bash
```

맥 앱 설정 → 카메라 → 라즈베리파이 웹캠 → 주소 입력 → 연결. 자세한 건 [pi/README.md](pi/README.md).
</details>

<br>

## 🧭 동작 원리

<img src="banner/flow-banner.png" alt="웹캠 → 관절 추출 → 동작 인식 → 맥 노치 → 재생">

기본 동작(rock · hiphop · jazz · 스와이프)이 처음부터 들어 있고, 설정에서 내 동작을 녹화해 더 가르칠 수 있어요. 영상은 기기 안에서만 처리하고, 밖으로는 재생 명령만 나가요.

<br>

## 🛠 하드웨어

<table>
<tr>
<td width="34%" align="center"><img src="docs/img/case.png" alt="3D 프린트 케이스"></td>
<td width="66%"><img src="docs/img/oled.png" alt="OLED 3개: 곡 · 시계 · 가사"></td>
</tr>
</table>

라즈베리파이 + USB 웹캠 · OLED 3개 · 온도 보고 도는 팬 · 3D 프린트 케이스 (36.5 × 113.9 × 30 mm, [`case/`](case))

<br>

## 🧰 기술

![Electron](https://img.shields.io/badge/Electron-47848F?style=flat-square&logo=electron&logoColor=white)
![Node.js](https://img.shields.io/badge/Node.js-5FA04E?style=flat-square&logo=nodedotjs&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0097A7?style=flat-square&logo=google&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![Spotify](https://img.shields.io/badge/Spotify_Web_API-1DB954?style=flat-square&logo=spotify&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry_Pi-A22846?style=flat-square&logo=raspberrypi&logoColor=white)

추천은 맥락 밴딧(베이즈 선형 회귀 + Thompson sampling), 날씨는 Open-Meteo.

<details>
<summary><b>개발하기</b></summary>
<br>

```bash
npm install
npm start          # 개발판 실행
npm run app        # 응용 프로그램 폴더에 설치
npm run dist       # dist/Snaptune.dmg
npm run release    # GitHub Releases 에 올리기
```

코드 구조와 고쳐 보기 좋은 곳은 [docs/GUIDE.md](docs/GUIDE.md).
</details>

<br>

<div align="center">
<sub>Spotify 와 관계없는 개인 프로젝트예요. Spotify 는 Spotify AB 의 상표예요.</sub>
</div>
