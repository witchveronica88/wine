# Wine

A personal wine-tasting log (with a few whiskies, see "위스키") served by GitHub Pages at https://witchveronica88.github.io/wine/.
The UI is in Korean. Write user-facing text in Korean, matching the tone of the existing records.

## Publishing changes

The owner wants every change live right away: commit and push straight to `main`, without creating branches or pull requests. GitHub Pages deploys `main` within a minute or two.

Browsers may keep the previous `index.html` for up to 10 minutes after a deploy (GitHub Pages sends `max-age=600`), while `data/*.json` is always fetched fresh. So:
- When the shape of a data file changes, the new `index.html` must still read the old shape, and the old shape should keep working for a while (prefer adding fields over renaming or removing them).
- Refreshing: browser pull-to-refresh is blocked (`overscroll-behavior: none`) and the home-screen app has no reload button, so the app has its own pull-to-refresh: pulling down at the top and releasing past 72px reloads a fresh page (same `?r=…` URL as below) and keeps the current bottom tab. Coming back to the app after more than a minute re-fetches `wines.json`, `notes.json` and `history.json` quietly and redraws in place when something changed.
- Old copies of the app: on start and on coming back, the app fetches `index.html?v=…` (no-store) and compares its `<style>` and `<script>` text with its own. If they differ, it reloads a fresh page (at most once per 5 minutes, sessionStorage `wine-stale-reload`). So a phone never stays on an old version for long; you don't need to bump any version number.
- Kept out of search engines (2027-01-01, the owner asked): keep the `robots` `noindex` line in the head of `index.html`. Anyone who has the address can still open the site.
- If loading fails, the app reloads itself once at a fresh URL (`?r=…`, guarded by sessionStorage `wine-fresh-reload`), then shows the error screen. 기록 never waits on `notes.json`: if only the notes (or `history.json`) fail, everything else still shows and 사전 (or 연대기) says so.

## Layout

- `index.html`: the whole app (CSS + vanilla JS, no build step). At startup it loads `data/wines.json` and `data/notes.json` with `fetch`.
- `data/wines.json`: every wine record, shared across devices. This is the source of truth.
- The 2027 plan page (`witchveronica88/hanja`, `2027/index.html`) also reads `data/wines.json`: `consumed_date` and `name_ko` become 마신 와인 on its calendar (whiskies too, since they are in the same file). If you move the file or rename either field, change `LOGS` there too. It also reads the quiz record `wine-quiz-v1` to check off 와인 on the day all five questions are answered.
- `data/notes.json`: the study-note index. `varietyRows` (품종, `[title, english, summary, aliases, "레드"|"화이트"]`), `regionRows` (산지, `[page, title, subtitle, summary, aliases, country]`) and `basicRows` (개념, `[page, group, title, summary, aliases]`, aliases optional; `page` is the `assets/notes/basics/p-NN.webp` number). All three live in the 사전 tab. Keep one note per subject: a grape lives only in 품종, so 개념 has no grape entries.
- `data/history.json`: the 연대기 tab, wine history in eras (see 연대기 below).
- `photos/NNN.webp` and `photos/NNN-thumb.webp`: the bottle photo for wine id NNN, zero-padded to 3 digits. The thumb is what the 기록 photo grid (a 5:7 tile) and the list rows (보관 80×112 on phones, 96×134 on tablets; search results 52×72 / 64×88) show, so it should be mostly label: when the photo shows a lot of table, glasses or hands, crop the thumb tighter around the label than the full photo. The thumb is always a 5:7 portrait (about 229×320), because the grid tile and the list photo are 5:7: a square or very tall thumb gets cut to its middle and shows only the bottle neck. `tools/check.py` warns when a thumb is not 5:7.
- `assets/notes/<kind>/p-NN.webp`: study-note page images. **Not in the repo yet.** The app keeps each page image hidden until it has actually loaded, so nothing shows (no empty box, no flash) while the files are missing.
- `tools/add_photo.py`: converts a photo into the two webp files.
- `tools/check.py`: validates `data/wines.json`, the quiz (`data/quiz.json` via `tools/quiz.py`) and `data/history.json`. Run it before every commit.
- `data/quiz.json`: the numbered 오늘의 퀴즈 questions (see 오늘의 퀴즈 below); `tools/quiz.py` checks and adds them.

Records saved from the in-app form exist only in that browser's localStorage (`wine-local-v2`: `{added, edited, deleted}` layered over the repo data). They never reach the repo by themselves.

## 입력 규칙 (Adding a wine)

A record has two kinds of information: what the owner tells you (내 기록) and what you research (조사). Never mix them: research never goes into the owner's fields, and the owner's fields are never invented.

### What the owner sends

Only the photo is needed. A bottle the owner hasn't drunk yet (a gift, a purchase for later) comes without a date and is stored as 보관 중. The owner can copy this template (it is also in README.md):

```
사진: 라벨 앞면 (뒷면이 있으면 같이)
마신 날: 2026-10-21 (아직 안 마셨으면 비워 두기 → 보관 중)
마신 곳:
별점: 5점 만점, 0.5 단위
한줄평:
메모: 함께 먹은 음식, 같이 마신 사람 등
산 곳·가격:
```

If something is missing, leave the field empty. Don't ask again for optional fields.

### What you fill in

Read the label first (name, producer, vintage, region, alcohol, volume), then research the rest. Prefer sources for the same vintage; when you have to use another vintage or a general source, say so once in `basis_note`. Every wine also gets 맛있게 마시는 법 (owner request 2026-12-25): look for the producer's sheet, a shop page and critics' drinking years for it; what you can't find comes from the general guide in the 사전 notes (서빙 온도 · 브리딩·에어링 · 디캔팅) and is named in `serve_basis`. Never invent a number. Convert foreign prices to KRW and record the date in `exchange_rate_date`.

### Fields, by where they show

Every record has exactly these fields, in this order (`tools/check.py` enforces it). Empty text is `""`, an unknown number is `null`.

| section | field | rule |
| --- | --- | --- |
| 병 정보 (label) | `id` | integer, next free id (`python3 tools/check.py` prints it) |
| | `name` | as printed on the label |
| | `name_ko` | the Korean name, written the way Korean shops and importers write it: `그라모나 제싸미`. It is the row title; `name` shows under it in gray |
| | `producer` | Korean name, then the original in brackets: `케이머스 빈야드(Caymus Vineyards)` |
| | `country`, `region` | Korean. Use the names in `data/notes.json` so they link (see "Links from a wine to its notes"). `region` goes from wide to narrow with the village in brackets, and doesn't repeat the country: `보르도 · 페삭 레오냥`, `카헤티 · 구르자아니(카치레티 마을)` |
| | `grapes` | Korean names with percentages when known: `카베르네 소비뇽 85% · 쉬라 10% · 카르메네르 5%`, joined with " · ". When only another vintage's ratio is known, leave it out here and say it in `info_notes` |
| | `vintage` | `"2023"`, or `""` for NV / unknown |
| | `wine_type` | `red`, `white`, `sparkling`, `rose`, `orange`, `dessert`, `fortified` or `whisky` (see "위스키" below) |
| | `alcohol_percent`, `volume_ml` | `"13.5%"`, `750` |
| | `photo_url`, `photo_thumbnail_url` | `photos/NNN.webp`, `photos/NNN-thumb.webp` (made by `tools/add_photo.py`) |
| 내 기록 (owner) | `consumed_date` | `YYYY-MM-DD` the day it was drunk, or `""` while the bottle is still kept (보관 중). When a stored bottle is drunk later, fill it in (and place, rating, comment) and bump `updated_at` |
| | `place` | where it was drunk, short: `JW 메리어트 홍콩 라운지` |
| | `rating` | stars × 2 (1–10), or `null` |
| | `my_comment` | the owner's one-line review, in their words |
| | `personal_notes` | the owner's memo (food, company, situation) |
| | `price_krw`, `purchase_place` | what the owner paid and where, or `null` / `""`. A gift is `purchase_place: "선물"` with `price_krw: null` |
| 시음 노트 (research) | `aroma`, `taste`, `finish`, `food_pairing` | one to three plain sentences each, ending in "~다." No source talk inside the text. `food_pairing` shows as 음식 in 맛있게 마시는 법, so it doesn't repeat the temperature |
| | `sweetness`, `acidity`, `tannin`, `body`, `finish_intensity` | 1–5, or `null` |
| | `basis_note` | one sentence when the tasting text isn't from this vintage: `향·맛은 다른 빈티지 자료 기준이다.` |
| 맛있게 마시는 법 (research) | `drink_window` | when to drink it, the years first: `2029~2048년에 마시기 가장 좋다. 빠르면 2026년부터 마셔도 된다.`, `2028년까지 마시기 좋다.`, with no vintage `사고 1년 안에 마시는 게 좋다.`, past its time `되도록 빨리 마시는 게 좋다.` Write years, never "지금" (it goes stale). When critics differ, the main range first, then the longer end. The first words also make the 마실 시기 line in the 보관 list |
| | `serve_temp` | the number first: `16~18도로 마신다.`, `8~10도로 차게 마신다.` |
| | `breathing` | how long ahead to open it: `마시기 1시간 전에 따서 잔에 따라 둔다.` or `따서 바로 마신다.` For sweet wines also how long an opened bottle keeps: `남으면 냉장고에 두고 2주 안에 마신다.` |
| | `decanting` | `디캔터가 있으면 30분이면 충분하다.`, `꼭 하지 않아도 된다.`, `필요 없다.`; sparkling `하지 않는다. 기포가 빠진다.` |
| | `serve_basis` | one sentence naming the items that did not come from a source about this wine, and what they came from: `시기·디캔팅은 이 와인 자료가 없어 일반 기준으로 적었다.` `""` when every item has its own source. Opening a white, rosé or sparkling wine right away without decanting is the default and needs no mention |
| 점수 (research) | `scores` | list of `{source, vintage, score, ratingCount, note}`, all strings. `vintage` is a year, `통산` (all vintages together, shown as "전체 빈티지"), `미상` (the wine has vintages but the source doesn't say which), or `""` for a wine without vintages. 100-point and 5-point scores are just the number (`92`, `4.2`); only other scales say so (`16/20`). A critic's drinking years go in `note` as `마실 시기 2025~2030년` |
| 구매 판단 (research) | `buy_verdict` | lines starting with `• `, about prices only: no scores, ratings or reviews (those live in `scores`; `tools/check.py` refuses them). Every line is `• 이름: 내용`, short noun phrases like the other basic facts (no "~다" sentence up top). The owner records a wine after buying it (whether to buy is asked in chat), so the record answers "how much is this wine" rather than "should I buy it". Line 1, when there is one, is `• 적정가격: 국내 3만원 이하` (a fair price), the only price shown up top, as the basic fact right after the owner's 구매 price. Everything else is evidence (가격 근거), one price or one price reason each, starting with `• 시세: 국내 3만8,900원(데일리샷)` (what it sells for now; with no Korean price `• 시세: 국내 판매 못 찾음, 예상 4만~5만원(세금·유통비 포함)`, abroad `• 시세: 조지아 면세점 16.99유로(약 2만6천원)`). A gift or a restaurant bottle abroad has no 적정가격 and starts with 시세. Names (up to 4 characters, to fit the label column): `시세`, `국내` (a Korean shop price, with the shop), a country or `유럽` (a foreign shop price, always with KRW: `미국: 35~44달러, 약 4만7천~5만9천원`), `직구`, `면세점`, `가게` / `식당` (abroad), `예상`, `참고`. Prices abroad and in Korea differ, so when no Korean price was found add `예상`: foreign retail × about 1.5–2, written `예상: 국내라면 세금·유통비가 붙어 7만~10만원 선이다.` ("세금·유통비" links to the 개념 note 수입 와인 가격); when the 시세 line already holds the estimate, no separate 예상 line. Amounts read `2만5천원`, `4만9,900원`, `9,500원` |
| | `exchange_rate_date` | `YYYY-MM-DD` the prices were converted at, or `null` |
| 조사 메모 (research) | `info_notes` | `• ` lines, one fact each (producer story, vineyard, vintage, method, storage). Don't repeat the 병 정보, and put temperature, decanting and drinking years only in 맛있게 마시는 법 (`tools/check.py` warns) |
| system | `created_at`, `updated_at` | ISO timestamps. Bump `updated_at` on every edit |

### 글쓰기 (문장과 낱말)

The owner asked for this check of every text on 2026-12-30: right facts, right spelling, natural Korean.

- Facts: when sources disagree, use the producer's sheet of the same vintage; if none settles it, write the range (`15.5~16%`) or say so in `info_notes`. Drop a claim nobody confirms. What isn't known stays unknown (`못 찾았다`).
- Short plain sentences: "A·B 향이 나고, C 향이 더해진다." No translation tone (~에 의해, ~되고 있다, 가장 ~ 중 하나, 핵심을 이루다), no jargon (뉘앙스, 미디엄 풀, 미들 팔릿, 3차 향, 핵과). Numbers such as 잔당 and 산도 go in `info_notes` as `잔당은 리터당 91g, 산도는 리터당 5.8g이다.`
- One spelling everywhere: 과일(과실 ✕), 제비꽃(바이올렛 ✕), 쉬라(시라 ✕, except 쁘띠 시라), 감귤 향, 열대 과일, 블루치즈, 샤퀴테리, 리소토, 캐러멜, 계피(시나몬 ✕), 바비큐, 흰살생선, 토마토소스·크림소스, 소고기구이·양고기구이(붙여 씀), 달큼하다(달큰하다 ✕), 오래가다, 효모 앙금, 프랑스 오크통, 야생 효모, 카바(까바 ✕), 샤렐로, 레세르바(스페인)·리제르바(이탈리아), 푸토뇨시, 스크루캡, 페삭 레오냥, 코트 드 가스코뉴, 파소 로블스, 나파 밸리, 로열 토카이, 몬세라트산맥(산맥은 붙여 씀). A vintage is `2021년산`.
- 국내 수입사, 국내 수입 라벨, never 한국 수입사: 한국 is a 산지 note, so the word would turn into a link.
- A spell checker (바른한글, k-skill `korean-spell-check`) catches real mistakes, but it also flags every foreign name; judge each one.

### 위스키 (owner decision 2026-12-25: the owner drinks little whisky, so it lives in this site, not in its own)

A whisky is a record in `data/wines.json` with `wine_type: "whisky"`, the same photos and the same steps. It has all the fields above plus five that wines never have (`tools/check.py` enforces both). Put them where they are listed here:

| field | after | rule |
| --- | --- | --- |
| `whisky_style` | `grapes` | 종류, required: `싱글 몰트`, `블렌디드`, `블렌디드 몰트`, `버번`, `아이리시` … It must contain a name from the 위스키 notes so it links |
| `age` | `whisky_style` | `"12년"` as on the label, or `""` when the label has none |
| `cask` | `age` | what it aged in: `버번 캐스크 · 셰리 캐스크` |
| `still_open` | `purchase_place` | `true` while an opened bottle is still at home (마시는 중), otherwise `false`. When the owner says it is finished, set `false` |
| `smoky` | `tannin` | 1–5 (1 = no smoke), or `null` |

- Fields used differently: `grapes` is the grain (원료: `보리 맥아`, `옥수수 70% · 밀 16% · 맥아 14%`), `vintage` is `""` (a year only when the label prints a distilled or bottled year), `acidity` and `tannin` are `null`, `region` is the whisky region (`스페이사이드`, `켄터키`) and `country` is `스코틀랜드`, not 영국. In `scores`, `vintage` is `통산`, `""` or the release year.
- `consumed_date` is the first day it was drunk. A glass at a bar: `consumed_date` + `still_open: false`. A bottle at home, unopened: no `consumed_date`. Opened and not finished: `consumed_date` + `still_open: true`; the owner doesn't have to say it, but ask once when it isn't clear whether a bottle is left.
- 맛있게 마시는 법: `breathing` says how to drink it (니트, 물 몇 방울, 얼음, 하이볼) and shows under the label 마시기. `drink_window`, `serve_temp`, `decanting` and `serve_basis` are usually `""`.
- `buy_verdict` follows the same rules. Whisky is taxed far more than wine in Korea (주세 72%, note 수입 위스키 가격), so don't use the wine multiplier for `예상`; compare with Korean prices of similar bottles, or leave it out.
- On screen: a 위스키 pill at the end of the type pills in 기록 and 보관 (like every type, only once there is a bottle), and the title says "마신 위스키" / "보관 중인 위스키" while it is picked. 전체 holds wines and whiskies together. A `still_open` bottle is in both 기록 (by its first day) and 보관, where its last gray line is "**마시는 중** · 26.12.24부터" instead of 들인 날, and its 마신 날 says "2026.12.24 · 아직 마시는 중".
- The gray line is 위스키 · age · country; the age is left out when the name already has it (`wineMeta`). Facts: 구매 · 적정가격 · 생산자 · 지역 · 종류 · 원료 · 캐스크 · 도수 · 용량 · 마신 날 · 마신 곳. The 구조 bars are 단맛 · 스모키 · 바디 · 여운. Everything else is the same as a wine.
- Notes: the 개념 group `위스키` in `basicRows` (its own pill, last). An opened whisky note lists the whiskies whose 종류 · 지역 · 원료 · 캐스크 name it (`whiskyNotesOf`), and the collapsed row says "기록 2병". Its aliases hold region names (스페이사이드 → 스카치 위스키).
- Whisky notes are linked only inside whisky records and whisky notes (`ctx.whisky` in `linkAllNotes`), so words like 피트 or 버번 never turn into links in wine text. They are quizzed like other 개념 notes, but Today’s Wine leaves them out.

### Steps

1. `python3 tools/check.py` for the next id.
2. Look at the photo, crop to the bottle if needed, then `python3 tools/add_photo.py <image> <id>`.
3. Add the record to `data/wines.json` (sorted by `id`, 2-space indent, `ensure_ascii=False`). If a grape or region has no study note, add one (see "Links from a wine to its notes").
4. `python3 tools/check.py` must say `ok`. Its warnings list grapes and regions with no note; add notes for them unless they are minor blend parts.
5. Commit the JSON and the photos together and push to `main`.

Never paste base64 images into JSON or HTML.

Editing a record that a device has also edited locally: the device keeps showing its own copy until the user taps "원래 기록으로 되돌리기" at the bottom of the opened wine.

## Checking the app

```sh
python3 -m http.server 8765   # then open http://localhost:8765/
```

`fetch` does not work from `file://`, so always use a local server.

## 공통 뼈대 (all bookmark sites share this; source: witchveronica88/bookmark DESIGN.md, owner decision 2026-12-12/13)

- Font sizes, tokens only (never a raw px `font-size`), each paired with its line-height token:

| token | size | use |
| --- | --- | --- |
| `--fs-xl` | 20px | screen titles (bold), big numbers |
| `--fs-l` | 18px | section headings |
| `--fs-m` | 16px | body text, inputs (the base size; body text is never smaller) |
| `--fs-s` | 14px | secondary text: captions, notes, tables, tabs, dates, labels |
| `--fs-xs` | 12px | tiny marks only (badges, numbers inside charts). Never body, notes or buttons |
| `--fs-xxs` | 10px | tiny add-ons nobody has to read (credits, units, footnotes). Never text that must be read, never buttons |

- Weights: 400 and 700 only.
- Body font Pretendard; title/decoration fonts are free.
- Text colors have three roles: body (dark), secondary (gray), accent (where you are). Gray must still reach 4.5:1 in light and dark.
- Phone side margin 16px. Spacing values from 4 · 8 · 12 · 16 · 24 · 32.
- Every button, tab and chip has a touch area of at least 44×44px (small shapes grow with padding). Inline text links inside sentences are the exception.
- Radius: small buttons/chips 8px · cards and panels 12px · big sheets 16px · pills half the height · round buttons 50%.
- Dark mode follows the phone setting; same shapes, only colors change.
- Phone: no sideways scroll at 360px · `word-break: keep-all` · nothing overflows with large text · pinch zoom is never blocked (no maximum-scale / user-scalable) · hover color changes only inside `@media (hover:hover)`.
- Free per site: colors, title/decoration fonts, icons, decoration, desktop max width, layout.

This site: the background is dark, so text directly on it has its own two colors (`--on-bg`, `--on-bg-dim`; see Colors). `--fs-xs` is used only for the note photo credit line; `--fs-xxs` is defined but unused. The pill row is 8 + 44 + 8 = 60px tall, so `--stick` is 60px. Decorative drawings (the empty-state bottle, wine marks, taste bars) keep their own small radii.

## Design rules (디자인 규칙)

The font-size, weight, margin, touch-size and radius rules are the 공통 뼈대 above.

Pages must not scroll sideways at a 360px phone width.

Width: content and the fixed bottom tab bar share one maximum width, `--content-max`, centered. Phones fill the screen. Anything fixed or sticky (bottom tab bar, pill-tab row, sticky titles) must line up with the content edges; check at 360px, a 800px portrait tablet and a 1280px landscape tablet.

Tablets (the owner chose option B):
- Phones (under 768px) stay exactly as they are: `--content-max` 720px, one column, rows open in place.
- From 768px (portrait tablet): `--content-max` 760px and the four type tokens are a step bigger (28 · 20 · 17 · 15px; still only four sizes), list photos 64×88, the 기록 grid 4 columns and the opened wine's photo 420px tall. Still one column, rows open in place.
- From 1000px (landscape tablet, `isWide()` / `wideQuery`): `--content-max` 1180px and every tab splits into two columns (`.split`): the list on the left (460px; search box, pill row and cards) and a detail pane on the right (`detailPaneHTML`, sticky, scrolls on its own). The 기록 grid has 3 columns there. Tapping a wine or note row (or a grid photo) marks it open in the list and shows its content in the pane instead of under the row: a header (name, gray original name / English name, gray type · vintage · country) and then exactly the same body as an opened row (`wineBodyHTML` / `noteContentHTML`). 홈 hangs only the photo of Today’s Wine on the right, uncropped and straight on the background (`todayWallHTML`, as tall as fits one screen), and keeps the text card on the left, the same layout as art and history; with no photo the card uses the full width. 연대기 has a list of eras on the left (320px, stays in place) and the timeline on the right, scrolling with the page. In 사전, 보관, 기록 and a search the pane is never empty (2026-12-23, the owner allows no how-to sentences): with nothing picked, the first row of the list is picked (`pickFirst`), the picked one can't be folded, and rows there have no ＋/－. With no rows at all there is no pane and the list uses the full width. Crossing 1000px (rotating the tablet) re-renders and folds a row the app picked by itself.

### Screen title (화면 맨 위 제목)

- Every screen starts with a centered title in `.brand-row` (`screenTitle`): 홈 "와인 노트" (the app name), 사전 "와인 사전", 연대기 "와인 연대기", 보관 "보관 중인 와인", 기록 "마신 와인" (위스키 instead of 와인 while the 위스키 pill is picked), so it is always clear which list is on screen. `--fs-xl` (20px) bold with `.04em` letter spacing, in `--on-bg`, and a 3px double line in `--deco` (pink) on both sides. About 16px above and 12px below.
- The title is set in a serif like a wine label: `"Wine Title"`, a 5KB font inlined in `index.html` that holds only the letters of the titles (Noto Serif KR Bold, SIL OFL 1.1). When a title gets a new letter, rebuild it with every title letter: `pip install fonttools brotli`, then `pyftsubset NotoSerifKR-Bold.otf --text='와인 노트보관중마신위스키사전연대기' --layout-features='' --flavor=woff2 --no-hinting`, and paste the base64 into `@font-face` (the font file: github.com/notofonts/noto-cjk, `Serif/SubsetOTF/KR/`). Nothing else uses this font (it has no other letters); everything else is Pretendard.
- The title is not sticky. It scrolls away and only the tab row stays at the top.
- There is no in-app add, edit or delete. The owner asks Claude, and Claude changes `data/wines.json` (and `photos/`) in the repo. An opened wine only shows "원래 기록으로 되돌리기" / "이 기기에서 지우기" for leftover device-only changes from before.

### Fold cards (카드 규칙)

Both main screens follow the card rules shared with the classic and princess repos (classic is the reference).

Common:
- A row of pill tabs under the search box, sticky at the top and scrollable sideways. The selected tab is scrolled into view.
- Below it, one card (`.fold-card`) with no head: full-width rows separated by thin lines, at least 44px tall. Gray group labels (`--fs-s` bold) split the rows.
- No repeated information. A count already shown on a pill is not shown again (no count badge), there is no card title that repeats the picked pill, and no one-line descriptions or "검색 결과" captions. Before adding a label, caption or count, check that the same thing isn't already on screen.
- Choose spacing by role (2026-12-22, the owner found the sites too cramped): 16px inside cards and opened content, 16px or more between different groups (card → card, photo → facts → text), 4–8px between lines of one group (up to 12px for paragraphs). When in doubt take the larger step.
- Cards: radius `--card-radius` (12px), padding `--card-pad` (16px), 16px between cards. One bright color (see Colors). Pill shapes only for tabs, filter chips and the small badges on photos.
- Every card-like box (`.fold-card`, `.detail-pane`, the quiz buttons and cards, the search box) has the same edge: `border: 1px solid var(--border)` and no shadow (a shadow can't be seen on the dark background).
- Every color is a `:root` token with a dark-mode value.

Colors (색; the owner picked draft 1 of 4 on 2026-12-23, "카리냥 단풍잎으로 하자"). Colors are used the same way as on the art site: a dark background, white cards for text, and one bright color. The real colors come from the 카리냥 note's photo of autumn vine leaves (`Carignan.jpg`): the red leaf (`--bg` #631b28), the pink left in a leaf (`--pick-bg` #f6aeb5) and a green leaf in the shade (보관's `--bg` #1d3819). The rest are made from these. Don't use art's navy and yellow.
- `--bg` is the page. Text and buttons that sit directly on it (screen title, quiz sheet title · number · 닫기 mark · headings · score, loading and error screens) use `--on-bg` / `--on-bg-dim`. `--text`, `--dim` and `--accent` are for cards only: they can't be read on the dark background.
- `--surface` is white. Everything to read is on a card (the edit form too).
- Pink (`--pick-bg` with `--pick-text`) means "picked" or "press this first": the picked pill, 오늘의 퀴즈, 닫기 on the quiz result, 다시 시도. Nothing else is filled with it. Pills that are not picked use `--chip-bg` / `--chip-line` / `--chip-text`.
- `--accent` is a deep color of the background's family (#9e2b40; green #2b6222 in 보관): links in text, the picked bottom tab, scores, bars, the 다음 문제 button inside a quiz card.
- `--bar` is the pink a little deeper so it shows on white: the bar on the left of an opened row, the outline of an opened photo. `--deco` is the lines beside the title and the focus ring of buttons on the background.
- Dark mode: a nearly black background of the same family (#1a0a0d; 보관 #0c1a0a). Links and the text of picked pills, 오늘의 퀴즈 and the picked bottom tab turn pink (`--accent`, `--pick-text` #f6aeb5) and `--pick-bg` turns dark.
- 보관 has its own background so it never looks like 기록 (the owner found them confusing): `html[data-tab="stored"]` changes `--bg` to the green leaf and the family colors with it. The pink and all shapes stay the same. 사전 and 기록 are burgundy.
- The phone's status bar follows `--bg`: `syncThemeColor` repeats the four `--bg` values. Change them together with the two `theme-color` metas and `manifest.webmanifest`.
- Every text must reach 4.5:1 against what is really behind it, in both modes and in 보관, also the text directly on the background. Measure again when a color changes (at the time of the change: 7.3 or more on the background, 5.4 or more everywhere).
- Body text has `-0.01em` letter spacing.
- A line never starts with "·" or "~": `keepMarks` puts a no-break mark (U+2060) before them, and after "%" or ")" when Korean follows ("72%다", "(Cosimo III)가"), in everything drawn on screen (not in the edit form).

와인 기록:
- Tabs are the wine-type filters (전체, 레드, 화이트 …) with counts, plain text with no colored dots.
- 마심 / 보관: a wine with no `consumed_date` is 보관 중 (`isStored`). 기록 and 보관 are separate bottom tabs that share this screen (`isWineTab`, `tabWines`): 기록 lists only drunk wines, 보관 only stored bottles. Each keeps its own type pill (`typeFilterBy`). Each tab also keeps its own sort (`sortBy`). The 보관 tab is one card with a sort menu on the right (최근 들인 순 · 마실 시기 순 · 이름 순 · 평점 높은 순 when it applies; 마실 시기 순, owner request 2026-12-25: bottles past their time first, then the ones to drink by the earliest year, then the ones still too early, then bottles with no window); its rows have bigger photos (`.stored-card`: 80×112 on phones, 96×134 from 768px; an opened row's sticky title drops back to 52×72 / 64×88 so it stays short), and the day the bottle was added (`created_at`) is a gray line under the meta line, "들인 날 26.11.6", so the right side holds only ＋. The last line is "마실 시기 **2027년까지**" (owner request 2026-12-25; `drinkWhen`; the value in `--text` bold): the years at the front of `drink_window` compared with this year, so it changes by itself: before the window "2029년부터", inside it "2027년까지", past it "되도록 빨리", with no years the first words ("사고 1년 안", counted from the day the bottle was added). A row opened in place leaves it out, because 시기 shows right below; a whisky or a record with no `drink_window` has no such line. Where drunk and stored wines appear together (search results), the stored row's date spot says "보관" in `--text` bold. An opened stored wine shows "상태 · 보관 중 · 아직 마시지 않음" where 마신 날 would be. In a note's list of wines, a stored bottle shows "보관 중" (same bold) in the date column and comes first, and tapping it opens the 보관 tab.
- 기록 is a photo grid (owner decision 2026-12-20, `wineCardsHTML`, `wineTileHTML`): 2 columns on phones, 4 from 768px, 3 in the landscape split list. Each tile is the label-crop thumb (5:7, 8px corners, light shadow) with the Korean name under it (`--fs-s` bold, up to 3 lines; no type/vintage line, the label and the pills already say it).
  - 최근 마신 순: one card per month, 16px apart. The card's gray label row says "2026년 12월" (the year only on the first card of a year: later months say "11월"); the first card also holds the sort menu (최근 마신 순 · 이름 순; 평점 높은 순 appears only once some wine has a rating). The first photo of each drinking day carries a "20일" badge (top-left, `--badge-bg` / `--badge-text`); a photo without a badge was drunk on the same day as the one before it, so a day is never repeated.
  - 이름 순: one card per year ("2026년"), names alphabetical (`wineTitle`), and every photo carries its date badge ("12.20"). 평점 높은 순: one card with no label, badges with the year ("26.12.20").
  - Tapping a photo opens the wine right under that photo's row, across the full card width (`grid-auto-flow: row dense`, so the tiles beside it fill the row first): the opened photo gets a 3px `--bar` outline, and the details start with the usual sticky opened row (name, label name, type · vintage · country, date and －, no thumb) followed by `wineBodyHTML`. If the details would start low on the screen, the page scrolls the photo up under the pill row. On a landscape tablet the details go to the right pane instead.
- 보관 and the search results keep the list rows: a photo (52×72 on phones, 64×88 from 768px, bigger in 보관 as above; 4px corners, light shadow), the Korean name (`name_ko`, `--fs-m` bold; `name` when there is none), the label name (`name`, `--fs-s` gray), one gray line (type · vintage · country), and on the right the date (short year, 26.10.5) with ＋ under it. Rows sit inside the card with dividers, not in separate boxes. No colored type dots anywhere, and no grape list or tasting text in the row.
- Tapping a list row opens it in place (first level: full-width title background + `--bar` on the left, sticky under the tab row). There is no separate detail page. Only one wine is open at a time; its inner sections open independently, so several can stay open for comparison.

Shared with the tearoom repo (나의 찻장): title row, search box (44px), pills, cards, and the 58px bottom tab bar are the same shape in both; change both together. Colors, the title font and the tabs differ (this site has 홈 and 연대기 too, like the tea note). From 768px, where the tab bar is narrower than the screen, it has a card edge and 12px top corners, so it does not look like a cut white strip.

Bottom tabs: 홈 · 사전 · 연대기 · 보관 · 기록 (5 tabs, owner request 2026-12-31, after the tea note: "홈화면을 만들고 사전탭을 따로 두고 싶어. 와인도 연대기가 있었으면 좋겠어."; this replaces the 2026-12-20 decision that put 홈 inside 사전. 품종 and 산지 live inside 사전; 기록 is the rightmost, as the owner asked). The selected tab changes only its color to `--accent`; there is no background box behind it. The app opens on 홈 (a pull-to-refresh keeps the current tab). Each tab keeps its own scroll position while the app is open. 홈, 사전 and 연대기 share one frame (`pageHTML`, `tabBodyHTML`); 보관 and 기록 use `collectionHTML`.

홈 (`homeBodyHTML`): the 오늘의 퀴즈 · 퀴즈 기록 buttons, then one card, Today’s Wine. The owner wants only one card on the home of these sites (2026-12-31: too much material to see it all anyway; 2027-01-01: "와인이나 티룸도 있고 today's 방식으로 해줘"): Today’s Art · Classic · History · Wine · Tea. Do not add other cards here. What used to be here (오늘의 연대기, 먼저 마실 와인, 최근 마신 와인) is in its own tab: 연대기, 보관 (마실 시기 순), 기록.

연대기 (`chronBodyHTML`, `data/history.json`):
- Shape: `eras: [{pill, title, years, summary, items: [{year, title, text, src: [name, url]}]}]`, eras and items in time order. `pill` is the short name on the pill row (19세기), `title` the card heading. `year` looks like `1855년`, `1870년대`, `기원전 600년쯤` or `1세기`. `title` is a short noun phrase; `text` is one to three plain "~다." sentences in the past tense (글쓰기 rules above), a foreign person's name with the original in brackets once.
- Only facts checked against the linked source, and the source must back the main claim. When sources disagree, write what they agree on or say it is a story ("~고 전한다"); a legend is told as a legend (동 페리뇽 did not invent champagne). Leave out what can't be confirmed. It should also stay in step with the 사전 notes: when a note and an item tell the same fact, change both.
- Keep it about wine the owner may meet (regions and grapes in 사전, Korea). To add one, put it in its place in time and run `tools/check.py` (order, endings, sources).
- On screen: era pills (sticky, no counts) over one card per era: heading, gray years and a one-line summary, then the items on a thin vertical line with a pink dot, the year in accent, the source as a gray underlined link on the right (opens in a new tab), the bold title and the text. Note names in the text link to 사전, each note once per era card.
- Tapping a pill scrolls to that era; scrolling lights up the era being read (`syncEra`). Pills add no browser history. An item opened from a search has the `--disclosure-bg` background (`chronPick`) until the tab changes.

Today’s Wine (`todayCardHTML`; called 오늘의 와인 상식 until 2026-12-31):
- One 사전 note a day (품종, 산지 or 개념; `todayNote`), only from the notes that have a photo. The notes are kept in a fixed shuffled order and each local date takes the next one, so none comes back until all have been shown. The refresh icon (다른 노트) at the right of the heading moves to another note far away in that order (`todayOffset`, back to the day's note when the app reopens). No date on the card (owner request 2026-12-22). A screen left open turns to the new day by itself (`turnDay`).
- Same order as the other sites: heading → photo (16:9, `image.focus`) → name (bold `--fs-m`), gray line (English name · 품종/산지/개념 · group), the one-line `summary`, the photo credit (`--fs-xxs`) → "사전에서 보기 →" (52px), which opens the note in 사전 and adds one history entry. The photo loads in 960px (`largePhoto`); if that fails the 500px one is tried, and if that fails too only the text shows.
- Searching replaces this card and the buttons with the search results.

오늘의 퀴즈 (`quizButtonsHTML`, `renderQuizSheet`; owner request 2026-12-22, modeled on the tea note's quiz):
- At the very top of 홈: two half-width buttons, 오늘의 퀴즈 and 퀴즈 기록 (64px: icon, bold `--fs-m` name, a `--fs-s` line under it), the same shape as art · classic · history · valley · tea-note. 오늘의 퀴즈 is filled with `--pick-bg` and says "5문제" → "이어서 풀기 2 / 5" → "4 / 5 정답" (then a plain button with ✓). 퀴즈 기록 says "틀린 문제 3개" ("푼 문제 5개" with no wrong ones, "지난 퀴즈 2일" when only closed questions were answered so far, "기록 없음" before the first quiz).
- No 이어서 보기 line on this site (the owner had it removed, 2026-12-24): Today’s Wine comes right after the buttons. The quiz's own "이어서 풀기" stays.
- A button opens a full-screen sheet (`#quiz-sheet`) on top of the app; back or 닫기 closes only the sheet (one history entry). Tapping a source or a question in 퀴즈 기록 closes the sheet and opens that note in 사전; back then reopens the sheet as it was, even after moving on to other screens (`quizReturn`, `reopenQuiz`). The sheet's history entry stays where it is, and the note gets one of its own on top of it.
- 퀴즈로 돌아가기 (2026-12-31, the owner asked for it on classic first, then on all seven quiz sites; change them together): after leaving the sheet for a note, a round 44px button (`#quiz-back`, `--pick-bg`) shows as the leftmost of the floating buttons (see below), and hides and comes back with them. No text, only the icon of the 홈 button it came from (오늘의 퀴즈, or 퀴즈 기록). One tap goes straight back to that sheet, however many screens later, with the same explanation and scroll. It is hidden in the edit form and while the sheet is open, and it is gone once a sheet is opened from 홈 or the page is reloaded. Every history entry carries its number (`n`, `historyAt`), so a new `history.pushState` must set it too.
- Back, one step at a time (the same on every site of the owner, 2027-01-02; source: `DESIGN.md` in the bookmark repo). The phone's back and the floating 뒤로 do exactly the same: one browser-history entry.
  - Counted as a step (`step`, `here`, `showState`): changing the bottom tab, changing a pill (와인 종류, 사전 묶음, 연대기 시대, 전체 보기), going to another note, wine or 연대기 item, and opening a window (퀴즈, 퀴즈 기록, 사진, 수정). Not counted: opening and folding rows, typing in the search box, the sort menu, scrolling, and tapping the pill that is already picked.
  - Going back restores the previous screen as it was: tab, pills, sort, search text, open rows and the reading place, also inside the right pane on a landscape tablet (`pane`). Only back on the first screen leaves the site. Any new way of moving between screens must go through `step`.
  - The quiz sheet, the edit form and the full-screen photo are layers counted apart (`pushLayer`, `historyDepth`); back closes only the layer.
  - A fresh reload (`reloadFresh`) keeps the entry number (sessionStorage `wine-fresh-at`), so 뒤로 still works after it.
- Floating buttons (`#fly`, `syncFly`, `readFly`; same look and place on every site, 2027-01-02): from the left 퀴즈로 돌아가기 · 뒤로(←) · 맨 위로(⤒). Icons only, the name in `aria-label`; 44px circles in `--surface` / `--text` with a thin `--border`, 20px arrows, 8px apart, at the right end of the content (16px from the edge on phones), 16px above the tab bar, tablets too.
  - 뒤로 shows only when there is a step to go back to (`historyAt` > 0), 맨 위로 only after scrolling more than 300px.
  - Scrolling down more than 24px hides them all (`is-away`). They come back after 12px up, at the very top or bottom, and after moving to another screen or closing a window (`showFly`; for 1.2 seconds after that the app's own scrolling doesn't hide them).
  - They are never above a window: hidden while the quiz, a photo or the edit form is open.
  - On a landscape tablet the right pane scrolls on its own, so it is read the same way, and 맨 위로 moves the side that was scrolled last. The pane ends 16px above the tab bar (`placePane`), and a long one has 60px of space at its end so the buttons don't cover the last line. Phone pages end with 136px of space for the same reason.
- Add history entries only at the moment of a tap, never inside `popstate`. Until 2027-01-01 the note took over the sheet's entry and `popstate` added a new one for the sheet; Chrome skips every entry of a page that adds one without a tap, so the next back closed the site (`replaceState` is fine anywhere). The loop in `popstate` closes one layer per entry passed (two quick backs arrive as one event), so a new kind of window goes into that loop. Playwright's `goBack()` does not follow Chrome's rule and will look fine; `node starter/check.js <folder>` in the bookmark repo presses back the way the phone does.
- Five questions a day (`quizPickDay`): up to 3 reviews that are due ("복습" badge), the least known first (`quizByNeed`: wrong ones, then those answered right once, then by how long they have waited), then new ones, so at least two are new while any are left; when the new ones run out, all five are reviews. The owner wants reviews inside the daily five, not as a separate quiz. New ones are spread over 품종 · 산지 · 개념, easy ones first (`level`), and no note comes twice in a day. The same day always shows the same five (saved on first open); closing mid-way resumes at the first unanswered one; the next day brings new ones. When a question of the day was closed (`"closed": true`) before it was answered, only its place is filled with a new one. The pick depends only on the date and on what is already in the day, so every connected device fills it the same way.
- A question is one bold sentence (`.quiz-q`, `--fs-l`) and four options, with no label above it. Options sit in two columns; when one is longer than 10 characters or has a word of 8 letters they go one per row, left-aligned (`is-long`), so no word is cut at 360px.
- Answering records right or wrong by itself (no "알았어요/몰랐어요" buttons). Questions repeat forever; none ever graduates (the owner, 2026-12-31: "계속해서 반복하는게 이 퀴즈의 핵심이야"; the same rule on all seven quiz sites). Wrong → back the next day, then each right answer in a row → 7, 30, 90, 180 days later, and every 180 days after that. Right at first sight → 30 days (`QUIZ_GAPS`, `QUIZ_FIRST`; `share.js` gets them from `window.P27quiz` as `gaps`, `first`). `streak` holds the step (0 wrong – 4). Everything is stored in the browser (localStorage `wine-quiz-v1`). On devices the owner connected in 2027 계획 (hanja repo), `/hanja/2027/share.js` (last script in `index.html`) keeps these records identical everywhere (2026-12-24, owner asked for the same records on every device); other browsers send nothing. `quizSyncStart` hands it `window.P27quiz`, whose `load` · `save` translate this site's shape; `day.n` is that day's question count when only some of its questions are known. If the shape changes, change `load` · `save` too. The 퀴즈 기록 bar shows a cloud, or a "연결" button on a device that is not connected.
- After answering: the right option gets an accent border, fill and ✓, the picked wrong one a line through (never color alone). Then "정답" / "오답" with the explanation (`why`) and its source (갈래 · 노트 · 항목, tappable). Under "다른 보기" each wrong option gets its reason (`more`), or its note's one-line `summary` when it is a note's name (tappable); the picked one comes first with "고른 답", and options with the same reason share one row. The question number shows last. No sentences that explain how the quiz works.
- More questions by choice (2026-12-31): at the top of 퀴즈 기록 are 새 문제 풀기 ("186개 남음") and 복습 풀기 ("52개 대기", or "없음" and not tappable). Each opens a window of its own (`quizOpen` "more", one more layer on top of 퀴즈 기록) with five questions of that kind, and the result has 더 풀기 for five more. 닫기 or back returns to 퀴즈 기록 where it was. Today's own five and anything answered today are never in it. These answers go to `day.extra` (`x: 1` for `share.js`), never to `answers`: they count for the review dates, 정답률 and 틀린 문제, but not for the day's score, the streak or the 2027 check.
- 퀴즈 기록 (same order as the other study sites): the two buttons → 최근 7일 (a circle per day: filled ✓ when all five are done, thick border when partly) with 연속 N일 → 푼 · 맞힌 · 틀린 문제 (each question once, by its last answer; closed questions are not counted here and show only in 지난 퀴즈) → from 10 answers on 정답률 (전체 · 최근 7일 · 그 전 7일), 분야별 정답률 (품종 · 산지 · 개념 bars) and 많이 틀린 단원 (갈래 · 묶음, up to 3) → 지난 퀴즈 by day (the last 14 days, older ones 30 at a time with 더 보기, the latest day open; "4 / 5 정답 · 추가 6개") → 틀린 문제 (last answer wrong; one right answer takes it off). Nothing is ever deleted. No other mode or settings menu.

Quiz questions (`data/quiz.json`, checked by `tools/quiz.py`, which `tools/check.py` runs). All rewritten by hand on 2026-12-30: the first 312 were cut out of note sentences by a script, and the owner said "문제가 문제가 아니고 뭘 요구하는지조차 알 수가 없어. 문제를 봤을 때 답을 고를 수 있어야 하는데 전혀 아니야." So:
- Write every question yourself, the way a person would ask it: one sentence ending in "?" ("레드 와인은 왜 화이트 와인보다 떫을까요?", "샴페인 같은 스파클링은 몇 도쯤으로 마시면 좋을까요?"). Never cut a note sentence, never make a blank, never show a description and ask which note it is, and never let a script make questions.
- The test is to read only the question and the four options. It must be clear what is asked, and a beginner must have something to go on. When the answer is only a name, put a clue in the question ("메를로로 만드는 이름난 와인 페트뤼스는 보르도 어디에서 나올까요?"). Prefer why, how and what-would-you-do questions to names, and "왜 ~까요?" to "~까닭은 무엇일까요?".
- Exactly one right answer. Wrong options are the same kind of thing as the answer and believable, but clearly wrong: make sure no note and no common knowledge makes one of them right too (진판델 also goes with spicy food, so it is no wrong option there; 쉬라/쉬라즈 and 진판델/프리미티보 are one grape). Up to 26 characters each.
- The fact comes from the note item named in `note` + `item`. General knowledge may be added in `why` and `more` only when it is certain; never quiz contradictory or unknown content, and never change a note sentence for a quiz. `why` is one or two easy "~다." sentences that say why the answer is right, not only what it is.
- `level`: 1 can be answered by thinking or is widely known, 2 needs some reading in 사전, 3 is a rare name. Inside each 갈래 the lower levels are asked first, so the owner starts with questions they can work out.
- Shape: `{id, type: "ask", level, note: "kind:title", item, text, options, answer, why, quote, more, explain: []}`. `quote` is that note item word for word, filled in by the tool so it can tell when the note changes. `more` is `{wrong option: reason}`; a note's name needs no reason. `explain` stays empty (only older copies of the page read it).
- `id` is a permanent number (the owner says "퀴즈 412번", and the browser stores answers by it): never renumber or reuse one. To stop asking a question set `"closed": true`: it leaves the daily five, the reviews and the counts but stays readable in 지난 퀴즈. 1–312 are the closed old ones (types `which` and `blank`).
- Adding: `python3 tools/quiz.py todo` lists the notes without a question (every note should have at least one). Write new ones into a JSON list (its shape is at the top of `tools/quiz.py`), run `python3 tools/quiz.py add new.json` (it numbers them, shuffles the options and refuses bad ones), then read them with `python3 tools/quiz.py show N M` as a player would before uploading.
- Editing a note sentence: the check then names the questions that rest on it. Read them, fix or close the ones that no longer hold, and run `python3 tools/quiz.py sync` to refresh their `quote`.
- `python3 tools/quiz.py check` (and so `tools/check.py`) fails when a question does not end as a question, a blank is left, the answer is not among 4 different options, an option is given away in the question, an explanation or reason is missing or badly formed, the quote differs from the note, or an id or a question repeats. It cannot tell whether a question makes sense: read them.

Search (통합 검색): every tab has the same search box ("와인 · 사전 · 연대기 검색"), and it always searches everything at once. While there is a query, the pill row and the tab's card are replaced by one card per kind that has hits, in tab order, each starting with a gray label ("와인 기록 · 2병", "위스키 기록" or "와인 · 위스키 기록" when whiskies are among them, "품종 · 3종", "산지 · 1곳", "개념 · n개", "연대기 · n개"). Search also looks inside the note details. Rows in the results open in place like everywhere else; 연대기 rows (year, title) go to that item in 연대기. Clearing the box or switching bottom tabs ends the search.

사전 (the note tab; `dictPills`, `noteTabs` in `index.html`). It holds three kinds of notes: 품종 (`varieties`), 산지 (`regions`) and 개념 (`basics`).
- The pill row, with counts: 품종 · 산지 · 종류 · 맛과 향 · 마시기 · 용어 · 위스키. The last five are the 개념 groups (the `group` in each `basicRows` entry). There is no 전체 pill. 사전 opens on 품종.
- 품종 and 산지 show all their notes, split by gray group labels (like the year label in 와인 기록): 품종 by 레드 · 화이트, 산지 by country in note order (한국 is under 아시아, so the label doesn't repeat the note's name). The group comes from the row itself (variety color, region country); `whiteVarieties` and `regionCountry` in `index.html` are only fallbacks for an older notes.json. A 개념 pill shows only that group, with no label.
- One level of note ＋ rows.
- Switching bottom tabs closes the open note.
- Only one note is open at a time. Opening a note from a wine record switches to 사전, picks its pill (품종, 산지 or the 개념 group), opens the note and scrolls to it.
- A saved tab from an older page (`varieties`, `regions`, `basics`) opens 사전 on that kind.
- A collapsed note row shows only the name (`--fs-m`, bold) and a short gray summary (`--fs-s`: English name, record count). Never put the note text in a collapsed row; it shows at the top of the opened row.
- Opened state: ＋ becomes －, the title color stays the same, only the title row gets `--disclosure-bg` across the full card width, a 3px `--bar` line runs down the left edge of the opened range, and the title sticks just under the pill row (`--stick`). Tapping a stuck title to fold scrolls back to that title.
- An opened note shows, in order: the details in the label-column format (see the common format below), starting with the row's `summary` as the first item (label 특징 for 품종 · 산지, 뜻 for 개념), then the wines I've had with this grape or region (only when there are any), newest first. No heading: each row is the date (`--fs-s` gray, 84px column) then the wine's Korean name (`--fs-m` regular, `--accent` color so it reads as a link), and rows are divided by lines that run the full card width. No photo, no vintage, no bold, no arrow. The last row's line is the next note's line, so there is never a double line.
- Note details live in `data/notes.json` → `details.<kind>.<title>` as `[label, text]` pairs. 품종: 향 · 구조 · 산지 · 음식. 산지: 환경 · 품종 · 스타일 · 정보. 개념: 설명 · 정보. Keep labels short (one word, two or three syllables) and don't reuse 특징 or 뜻, which are taken by the summary. One or two plain sentences each, ending in "~다." When adding a note, add its details too.

### Links from a wine to its notes

- In 지역 and 품종 facts the text stays as written, and only the part that names a note is shown in `--accent` color (no bold, no icon). Tapping it opens that note in 사전. Example: "토카이(토카이-헤저여)" → only "토카이" is colored. The link is a `<span role="link">` (`noteLinkHTML`), never a `<button>`: a button is one solid box, so its particle would drop to the next line alone ("타닌 / 이 부드럽고").
- Matching (`matchNotesInText`, `namePattern`, `isWholeName`) checks each note's title, English name and aliases. Where the name itself has a space, "·", "-", "/" or bracket, the text may differ there ("쁘띠시라" = "쁘띠 시라"); anywhere else a symbol between the letters means another word ("모카·바닐라" is not 카바), and so does starting in the middle of a word ("바토나주라고" is not 쥐라). A two-letter name also needs a particle or nothing after it (`NAME_TAIL`), so "카바르" is not 카바 and "나파레울리" is not 나파. When names overlap the longer one wins ("쁘띠 시라" beats "시라"), and each note is linked once, at its first appearance. The same matching decides which wines an opened note lists.
- Links go both ways and everywhere text is shown (`linkAllNotes`): every 품종, 산지 and 개념 name found in a note's 특징/뜻 and details, and in a wine's 한줄평, 내 메모, 맛있게 마시는 법, 시음 노트, 적정가격 · 가격 근거 and 조사 메모, is colored the same way and opens its note. Rules:
  - A note never links to itself, and within one block (one opened note, or one opened wine section) each note is linked only at its first appearance, so the text doesn't turn all colored. The open note and notes already linked still hold their place in the text, so a second "샴페인" never jumps to 샹파뉴 through its alias.
  - Overlaps: the longer name wins; at equal length an exact note title beats an alias, then 품종/산지 beat 개념 (so "샴페인" opens the 개념 note, not 샹파뉴 via its alias).
  - Names shorter than two characters (개념 "색") are never matched.
  - 지역 and 품종 facts keep their own matching above (one kind each).
- Every grape and region in `data/wines.json` should link. When a new wine brings a grape or region with no note, add the note (row + details) to `data/notes.json`; when it is only a different spelling ("카버네 소비뇽", "비우라"), add an alias instead. Don't add an alias that names a wider area than the note ("토스카나" is not 키안티).

### Note photos (노트 사진)

- `data/notes.json` has a top-level `images` map: `{ "kind:title": { "url", "credit", "focus"? } }` (kind is `varieties`, `regions` or `basics`; keys sorted). An opened note shows its photo full-width at the top of the content (`.note-photo`, pinch zoom reused, which loads the 960px version when zoomed), with a small credit line underneath: `사진: 작가, 라이선스 · Wikimedia Commons`. A note with no entry shows text only and is never picked for Today’s Wine.
- `focus` ("x% y%", an `object-position`) is for the Today’s Wine card, which crops the photo to 16:9 on phones and portrait tablets (landscape tablets show it whole). Add it when the middle of the photo is not the subject (a grape cluster at the left edge, a decanter at the right). Always look at both crops before adding a photo: the cluster, glass or vineyard must be in the middle and no person should be the subject.
- Photos are Wikimedia Commons hotlinks (500px thumbs from `thumb.wikimedia.org`), not files in the repo — the GitHub connector cannot push binaries. Licenses allowed: CC0, public domain, CC BY, CC BY-SA only (no NC, no ND). Credit is `Artist, License` from the file's extmetadata.
- Subject rule: varieties get a ripe grape-cluster photo (vine/vineyard only as a fallback, and only when the file is actually that variety and the color matches the note: a red mutation such as "xarel·lo vermell" is wrong for a white grape); regions get a vineyard landscape of that region; basics get a photo only when it clearly shows the concept — abstract terms (밸런스, 타닌, 부케…) stay photo-less. A wrong photo is worse than none, so leave it out when unsure.
- When you need a photo and can't get one yourself (nothing suitable on Wikimedia, or the download is blocked), ask 뮤즈 through the owner's Google Doc "AI_작업장" (the owner switched to this on 2026-12-31): open the doc fresh, write the request in its 와인 section in the doc's own format, and tell the owner to say "ㄱㄱ" to 뮤즈. 뮤즈 is good at finding photos. Put the license and subject rules above in the request, and ask for a memo with each photo's page address, author and license. Files go in a new folder inside the Google Drive folder 「뮤즈」, each under 10MB. When a request there is '대기' and the owner says "ㄱㄱ" or "다 했대", check what came back, add it following the rules above (size, credit line), then set the request to '완료' and note the result. Only when you can't open or edit the doc, write the request in your reply as a code block to paste.

### 펼친 내용의 공통 서식 (노트 · 와인)

An opened note and an opened wine use the same pieces, so the same kind of text always looks the same:

- **One-line summary** at the top of an opened wine: the owner's rating and `my_comment` (nothing when the owner gave neither), `--fs-m` regular, 16px above the next part. A note has no separate summary line: its `summary` is the first label-column item (특징 / 뜻).
- **Label column** — one format for every labelled piece, prose or short fact: the label sits in a 64px left column (`--fs-s` gray bold, `word-break: keep-all` in case a longer label ever comes back), the content on the right in `--fs-m` regular, first lines on the same baseline, 16px between items, no dividers, no boxes.
  - Text items (`textItemsHTML`, `.text-items`): note summary + details and the wine's 맛있게 마시는 법 and 시음 노트.
  - Short facts (`.wine-facts`): the wine's basic facts (생산자, 도수 …), 8px apart.
- Anything inside an item stays in the right column in regular weight. The wine's 구조 item holds thin bars (6px) with gray `--fs-s` regular names (당도 · 산도 · 타닌 · 바디 · 여운) and gray numbers, so they never look like item labels.
- **Bullets** (`.note-list`): one fact per bullet, accent markers.
- **Spacing** (same in an opened wine and an opened note):
  - 16px from an opened title row to its first content, and 16px between parts (photo, 내 평가, facts, the inner rows).
  - The bottom depends on what comes last. Text → 16px (`--card-pad`) before the next row's line. A list of rows (the inner ＋ rows, a note's wines) → no extra space: the list runs to the edge, the last row's own 12px padding is the space, and the next row's line closes it, the same rhythm as between rows. An open inner row at the end keeps its 16px inside the item, so the accent bar runs to the line (`.wine-body` is `display: flow-root`).
  - An opened inner row: 16px above and below its content; the 2px gray guide line runs exactly alongside the content.
- A note photo and its credit line show only once the photo has loaded (`.note-photo` is hidden unless it holds a loaded `.pinch-image`), so a photo that is still loading or failed never leaves a lone credit.
- Same idea, same label in both places: 구조 (note text / wine bars) and 음식 (note text / wine `food_pairing`). Use these names; don't say 페어링 in one place and 음식 in another.

### 와인 안쪽 내용 (펼친 와인)

Every opened wine uses the same order. Skip any part that has no data.

1. Bottle photo: the full `photo_url` (not the label-crop thumb), 340px tall on phones (420px from 768px), with pinch zoom. Tapping it opens a full-screen lightbox with the full photo (pinch zoom, one finger pans once zoomed; 닫기 button, Esc or tapping outside closes it).
2. 내 평가: the owner's ★ rating and `my_comment` on one line (the one-line summary format above). Shown only when the owner gave them. This spot is for the owner's own words; the researched price is the 적정가격 fact below.
3. Basic facts, always visible: short facts in the label-column format above, no dividers. Order: 구매 (what the owner paid · where) · 적정가격 · 생산자 · 지역 · 품종 · 도수 · 용량 · 마신 날 (or 상태 for a stored bottle) · 마신 곳. 구매 and 적정가격 come first and side by side so the price shows as soon as the wine opens and the paid price can be compared with a fair price. 적정가격 is the first line of `buy_verdict` (an older record whose first line is a sentence with no name shows it as 가격); 시세 and the rest stay in 가격 근거. 나라 and 빈티지 are left out because the sticky wine row above already shows type · vintage · country. 지역 and 품종 link to their study notes. Short facts only, never prose.
4. Inner ＋ rows, closed by default (on a stored bottle 맛있게 마시는 법 starts open, because it is read before opening the bottle; `startWineSections`), in this order:
   - 내 메모 (`personal_notes`)
   - 맛있게 마시는 법: label-column items in this order: 시기 (`drink_window`) · 온도 (`serve_temp`) · 브리딩 (`breathing`; 마시기 on a whisky) · 디캔팅 (`decanting`) · 음식 (`food_pairing`), then `serve_basis` as one gray `--fs-s` line
   - 가격 근거: the `buy_verdict` lines after 적정가격 (시세 first), `이름: 내용` lines in the label-column short-fact format (`.wine-facts`: 국내 · 미국 · 예상 …), then a gray "YYYY.MM.DD 환율 기준" line. A line with no name (older format) shows as a bullet. Left out when there are no such lines
   - 시음 노트: label-column items in this order: 향 · 맛 · 구조 (the 당도 · 산도 · 타닌 · 바디 · 여운 bars) · 여운, then `basis_note` as one gray `--fs-s` line
   - 점수: one divider row per score: the source (`--fs-m` bold) on the left and the score (`--fs-m` bold, accent) on the right, then one gray `--fs-s` line "vintage · count · note". No big numbers.
   - 조사 메모 (`info_notes`) as bullets
   A collapsed inner row shows only its title (no counts or item lists). Inner rows follow the inner-level opened style: full-width background with the outer bar redrawn, sticky under the wine row, content indented 16px behind a 2px gray guide line.
5. No 수정 · 삭제 buttons. Only a leftover device-only change shows a small "원래 기록으로 되돌리기" or "이 기기에서 지우기" at the bottom.

- New information goes into one of the sections above, never a new box. If a new kind of section is really needed, add it as another inner ＋ row and list it here.
