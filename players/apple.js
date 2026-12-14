// ============================================================
// players/apple.js — Apple Music (맥의 "음악" 앱)
// ============================================================
// 맥의 음악 앱은 AppleScript 로 조작할 수 있어요. 여기서는 osascript 명령으로 스크립트를 실행해요.
//   지금 곡   : 제목, 가수, 앨범, 재생 위치, 좋아요 여부, 앨범 그림
//   재생 조작 : 재생/일시정지, 이전/다음, 볼륨, 좋아요
//   장르 틀기 : ① 내 플레이리스트 중 이름에 장르가 들어간 것 → ② 보관함에서 장르가 맞는 곡을 모아 재생
//               (Apple Music 전체 카탈로그 검색은 유료 개발자 계정이 있어야 해서 보관함만 써요.
//                보관함에 없으면 null 을 돌려주고, main.js 가 유튜브로 대신 틀어요)
//   공식 플리 찾기: 설정 화면의 "Apple Music 에서 찾기" — music.apple.com 검색 페이지에서 플레이리스트만 골라
//               보여주고, 고르면 음악 앱에 띄워요. 거기서 + (보관함에 추가) 를 누르면 그 장르의 내 플리로 정해져요
//
// 처음 쓸 때 맥이 "Snaptune 가 음악 앱을 제어하려고 합니다" 라고 물어봐요 → 허용.
// ============================================================

const { execFile } = require('child_process');
const { nativeImage, app } = require('electron');
const path = require('path');
const fs = require('fs');

const SEP = '\u001f';
const UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36';
const STORE = () => (/^[A-Z]{2}$/.test(app.getLocaleCountryCode?.() || '') ? app.getLocaleCountryCode().toLowerCase() : 'us');
const AM_URL = /^https:\/\/music\.apple\.com\/[a-z]{2}\/playlist\/[^\s?#]+\/pl\.[A-Za-z0-9.-]+$/;

// music.apple.com 검색 페이지 → 플레이리스트만 [{ name, by, url }] (Apple Music 이 만든 공식 플리 먼저)
async function searchCatalog(term) {
  const res = await fetch(`https://music.apple.com/${STORE()}/search?term=${encodeURIComponent(term)}`, {
    headers: { 'User-Agent': UA, 'Accept-Language': 'ko-KR,ko;q=0.9,en;q=0.8' },
    signal: AbortSignal.timeout(10000),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const m = (await res.text()).match(/<script[^>]*id="serialized-server-data"[^>]*>([\s\S]*?)<\/script>/);
  if (!m) throw new Error('검색 결과를 읽지 못했어요');
  const found = new Map();
  (function walk(o) {
    if (!o || typeof o !== 'object') return;
    if (Array.isArray(o)) return o.forEach(walk);
    const url = o.contentDescriptor?.url;
    if (typeof o.title === 'string' && typeof url === 'string' && AM_URL.test(url)) {
      const id = url.split('/').pop();
      if (!found.has(id)) found.set(id, { name: o.title.trim(), by: String(o.subtitle || '').replace(/^[^·]*·\s*/, '').trim(), url });
    }
    Object.values(o).forEach(walk);
  })(JSON.parse(m[1]));
  const list = [...found.values()];
  return [...list.filter((p) => /^Apple Music/.test(p.by)), ...list.filter((p) => !/^Apple Music/.test(p.by))].slice(0, 8);
} // 값 사이 구분 글자 (제목에 절대 안 나오는 글자)

function osa(script, args = [], timeout = 8000) {
  return new Promise((resolve) => {
    execFile('/usr/bin/osascript', ['-e', script, ...args], { timeout }, (err, out) => resolve(err ? null : out.replace(/\n$/, '')));
  });
}

// 음악 앱이 꺼져 있으면 켜지 않고 "off" (tell application 을 쓰면 앱이 켜져 버려서 먼저 확인)
const NOW = `
if application "Music" is not running then return "off"
tell application "Music"
  if player state is stopped then return "stopped"
  set d to (ASCII character 31)
  set t to current track
  set fav to "?"
  try
    set fav to (favorited of t) as string
  end try
  set pl to ""
  try
    set pl to name of current playlist
  end try
  set pos to 0
  try
    set pos to player position
  end try
  return (persistent ID of t) & d & (name of t) & d & (artist of t) & d & (album of t) & d & (duration of t) & d & pos & d & (player state as string) & d & fav & d & pl
end tell`;

// 앨범 그림을 파일로 저장 (보관함에 있는 곡만 그림을 갖고 있음)
const ARTWORK = `
on run argv
  tell application "Music"
    try
      set t to current track
      if (count of artworks of t) is 0 then return "none"
      set d to raw data of artwork 1 of t
      set f to open for access (POSIX file (item 1 of argv)) with write permission
      set eof f to 0
      write d to f
      close access f
      return "ok"
    on error
      return "none"
    end try
  end tell
end run`;

const GENRE = `
on run argv
  set gname to item 1 of argv
  set skipName to item 2 of argv -- 방금 튼 플리 ("같은 장르 다른 플리"면 이건 빼고 고름)
  tell application "Music"
    -- ① 내 플레이리스트 (+ 보관함에 넣은 Apple Music 공식 플리 = subscription playlist) 중
    --    이름에 장르/검색어가 들어간 것 → 그중 무작위 하나 (방금 튼 건 빼고)
    -- (음악 앱의 "whose name contains" 는 macOS 에 따라 모든 플리를 돌려줘서, 이름은 직접 하나씩 비교)
    set cands to {}
    set candNames to {}
    repeat with p in ((every user playlist) & (every subscription playlist))
      try
        set pn to name of p
        set hit to false
        repeat with i from 3 to (count of argv)
          if pn contains ((item i of argv) as text) then set hit to true
        end repeat
        if hit and pn does not start with "Notch · " and pn is not skipName and candNames does not contain pn then
          if (count of tracks of p) > 0 then
            set end of candNames to pn
            set end of cands to (persistent ID of p)
          end if
        end if
      end try
    end repeat
    if (count of cands) > 0 then
      set k to random number from 1 to (count of cands)
      set shuffle enabled to true
      play (first playlist whose persistent ID is (item k of cands))
      return "ok" & (ASCII character 31) & (item k of candNames)
    end if
    -- ② 보관함에서 장르가 맞는 곡을 모아 "Notch · 락" 플레이리스트로 (60곡 넘으면 매번 다른 구간)
    repeat with i from 3 to (count of argv)
      set q to (item i of argv) as text
      set ts to (every track of library playlist 1 whose genre contains q)
      set n to (count of ts)
      if n > 0 then
        set plName to "Notch · " & gname
        if (exists user playlist plName) then delete user playlist plName
        set np to make new user playlist with properties {name:plName}
        set startAt to 1
        if n > 60 then
          set startAt to random number from 1 to (n - 59)
          set n to 60
        end if
        repeat with k from startAt to (startAt + n - 1)
          duplicate (item k of ts) to np
        end repeat
        set shuffle enabled to true
        play np
        return "ok" & (ASCII character 31) & plName
      end if
    end repeat
    return "none"
  end tell
end run`;

// 설정 화면용: 내 플레이리스트 목록 (폴더·보관함 같은 특수 목록, 앱이 만든 "Notch · " 모음은 빼고)
// + 보관함에 넣은 Apple Music 공식 플리
// 음악 앱이 꺼져 있으면 켜지 않고 "off"
const MY_LISTS = `
if application "Music" is not running then return "off"
tell application "Music"
  set d to (ASCII character 31)
  set out to ""
  repeat with p in (every user playlist whose special kind is none)
    try
      set pn to name of p
      if pn does not start with "Notch · " then set out to out & (persistent ID of p) & d & pn & d & (count of tracks of p) & linefeed
    end try
  end repeat
  -- 보관함에 넣은 Apple Music 공식 플리 (+ 로 추가한 것) 는 종류가 달라서 따로
  repeat with p in (every subscription playlist)
    try
      set out to out & (persistent ID of p) & d & (name of p) & d & (count of tracks of p) & linefeed
    end try
  end repeat
  return out
end tell`;

// 고른 내 플레이리스트를 셔플로 재생 (persistent ID 로 찾음 — 이름을 바꿔도 그대로)
const PLAY_MINE = `
on run argv
  tell application "Music"
    try
      set p to (first playlist whose persistent ID is (item 1 of argv)) -- 내 플리 · 공식 플리 둘 다
    on error
      return "none"
    end try
    if (count of tracks of p) is 0 then return "none"
    set shuffle enabled to true
    play p
    return "ok" & (ASCII character 31) & (name of p)
  end tell
end run`;

function createApple() {
  const lastPlaylist = new Map(); // 장르 → 방금 튼 플리 이름 (다음엔 다른 걸)
  const artCache = new Map(); // 곡 id → 그림 (data: 주소) 또는 ''
  const artFile = () => path.join(app.getPath('temp'), 'snaptune-artwork');

  async function artworkOf(id, title, artist) {
    if (artCache.has(id)) return artCache.get(id);
    artCache.set(id, ''); // 구하는 동안 또 부르지 않게
    let url = '';
    if ((await osa(ARTWORK, [artFile()])) === 'ok') {
      try {
        const img = nativeImage.createFromBuffer(fs.readFileSync(artFile()));
        if (!img.isEmpty()) url = `data:image/jpeg;base64,${img.resize({ width: 300 }).toJPEG(85).toString('base64')}`;
      } catch {}
    }
    if (!url) {
      // 보관함에 없는 곡(스트리밍)은 그림이 없어서 아이튠즈 검색으로 찾아봄
      try {
        const q = new URLSearchParams({ term: `${title} ${artist}`, entity: 'song', limit: 1, country: 'kr' });
        const hit = (await (await fetch(`https://itunes.apple.com/search?${q}`)).json()).results?.[0];
        if (hit?.artworkUrl100) url = hit.artworkUrl100.replace('100x100', '600x600');
      } catch {}
    }
    artCache.set(id, url);
    if (artCache.size > 50) artCache.delete(artCache.keys().next().value);
    return url;
  }

  return {
    name: 'Apple Music',
    needsLogin: false,

    async now() {
      const out = await osa(NOW);
      if (!out || out === 'off' || out === 'stopped') return null;
      const [id, title, artist, album, dur, pos, state, fav, playlist] = out.split(SEP);
      const num = (s) => Number(String(s).replace(',', '.')) || 0;
      return {
        id: `am:${id}`, uri: `am:${id}`, context: playlist || null,
        title, artist, album,
        image: await artworkOf(id, title, artist),
        isPlaying: state === 'playing',
        progress: Math.round(num(pos) * 1000), duration: Math.round(num(dur) * 1000),
        liked: fav === 'true' ? true : fav === 'false' ? false : null,
      };
    },

    nativeToggle: true, // 음악 앱의 playpause 로 바로 (상태를 다시 묻지 않아 빠름)
    cooldown: 1000, // 맥 안에서 바로 바뀌어서 짧게
    gestures: {
      next: '다음 곡', previous: '이전 곡 · 3초 넘게 들었으면 처음으로', toggle: '재생 / 일시정지',
      volume_up: '음악 앱 볼륨 +10', volume_down: '음악 앱 볼륨 −10', like: '즐겨찾기(♥) 켜고 끄기',
      genre: '이름에 장르가 들어간 내 플리 중 무작위 → 없으면 보관함에서 장르 곡을 모아서 → 그래도 없으면 유튜브로',
      other_playlist: '장르가 맞는 내 플리 중 방금 것 말고 다른 것 (보관함 모음이면 다른 구간)',
    },

    async control(action) {
      const tell = (cmd) => osa(`tell application "Music" to ${cmd}`);
      switch (action) {
        case 'toggle': return void (await tell('playpause'));
        case 'play': return void (await tell('play'));
        case 'pause': return void (await tell('pause'));
        case 'next': return void (await tell('next track'));
        case 'previous': return void (await tell('back track')); // ⏮ 버튼과 같음: 3초 넘게 들었으면 처음으로, 아니면 이전 곡
        case 'volume_up':
        case 'volume_down': {
          const d = action === 'volume_up' ? 10 : -10;
          const v = await osa(`tell application "Music"
            set v to sound volume + (${d})
            if v > 100 then set v to 100
            if v < 0 then set v to 0
            set sound volume to v
            return v
          end tell`);
          return v == null ? '볼륨을 바꾸지 못했어요' : `볼륨 ${v}%`;
        }
        case 'like': {
          const r = await osa(`tell application "Music"
            set t to current track
            set favorited of t to not (favorited of t)
            return favorited of t
          end tell`);
          return r == null ? '좋아요를 바꾸지 못했어요' : null;
        }
      }
    },

    // 성공하면 { context: 플레이리스트 이름, label }, 보관함에 없으면 null
    async playGenre(g) {
      const q = g.query.trim();
      const hyphen = q.replace(/^([jkc])-?\s*pop$/i, '$1-pop'); // jpop → J-Pop (애플 공식 플리 이름은 하이픈)
      const terms = [...new Set([g.genre, q, q.replace(/\s+/g, ''), q.replace(/\s+/g, '-'), hyphen])];
      const out = await osa(GENRE, [g.genre, lastPlaylist.get(g.genre) || '', ...terms], 40000);
      if (!out || !out.startsWith('ok')) return null;
      const name = out.split(SEP)[1];
      lastPlaylist.set(g.genre, name);
      return { context: name, label: name };
    },

    // 설정 화면용 내 플레이리스트 목록 → { ok, items: [{ uri: 'am:pl:<id>', name, tracks }] }
    async playlists() {
      const out = await osa(MY_LISTS, [], 20000);
      if (out === 'off') return { ok: false, reason: '음악 앱을 켜고 "새로고침"을 누르면 내 플레이리스트를 불러와요' };
      if (out == null) return { ok: false, reason: '음악 앱 목록을 못 읽었어요 · 맥이 "음악 앱을 제어해도 될까요?" 하고 물으면 허용해 주세요' };
      const items = out.split('\n').filter(Boolean).map((line) => {
        const [id, name, n] = line.split(SEP);
        return { uri: `am:pl:${id}`, name, tracks: Number(n) || 0 };
      }).filter((p) => /^am:pl:[0-9A-F]{16}$/.test(p.uri) && p.name);
      return { ok: true, full: true, items };
    },

    // 장르에 정해 둔 내 플레이리스트 틀기. 성공하면 { context, label }, 없어졌으면 null
    async playMine(p, g) {
      const out = await osa(PLAY_MINE, [p.uri.slice(6)], 20000);
      if (!out || !out.startsWith('ok')) return null;
      const name = out.split(SEP)[1];
      lastPlaylist.set(g.genre, name);
      return { context: name, label: name };
    },

    // 설정 화면: 공식 플리 찾기 / 음악 앱에 띄우기 / 보관함에 들어왔는지 이름으로 찾기
    search: searchCatalog,
    isCatalogUrl: (url) => AM_URL.test(url),
    async findInLibrary(name) {
      const r = await this.playlists();
      return r.ok ? r.items.find((p) => p.name.trim() === name.trim()) || null : null;
    },

    stop() { osa(`if application "Music" is running then tell application "Music" to pause`); },
    destroy() {},
  };
}

module.exports = { createApple };
