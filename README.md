# 대신 물어봤어요

**내가 찍은 제품, 끝까지 살아남을까?**

AI에게 제품을 추천받아도, 다시 물으면 다른 이름이 나옵니다.
내일 물건을 사려는 사람이 "AI가 추천한 이 제품, 다시 물어도 또 나올까?"를 확인하는 앱입니다.

앱: https://juyeni92-commits.github.io/ask-again/

## 쓰는 법

1. 사려는 물건을 고릅니다.
2. AI가 첫 주에 말한 이름 중 하나를 찍습니다.
3. "다시 물어보기"를 누를 때마다, 다음 주 답변에 없는 이름이 떨어집니다.
4. 끝까지 남은 이름을 누르면 가격을 찾아보고, 결과를 친구에게 보낼 수 있습니다.

## 알게 된 것 (2026년 10월 25일 주부터 12월 20일 주까지)

- 물건 48개, AI 답변 3,159개를 셌습니다.
- 첫 주에 나온 이름 1,790개 중 9주 내내 나온 이름은 127개입니다. 93%가 사라졌습니다.
- 48개 중 7개 물건은 하나도 남지 않았습니다.

같은 제품이 다른 표기로 적힌 경우는 다른 이름으로 셌고, 브랜드나 가게 이름도 함께 들어 있습니다.
끝까지 남았다는 것은 AI가 계속 말했다는 뜻이고, 제품이 제일 좋다는 뜻은 아닙니다.

## 데이터

출처: [GenRank.com](https://www.genrank.com/ko-kr) API v2 (`https://www.genrank.com/api/v2`)

| 경로 | 쓰는 곳 |
|---|---|
| `GET /questions/{slug}/results?language=ko&week=YYYY-MM-DD` | 질문마다 그 주의 AI 답변과 제품 이름 |
| `GET /runs?language=ko` | 새 주 측정이 끝났는지 확인 |

답변 원문은 저장하지 않습니다. 제품 이름과 나온 횟수만 세어 `data/weeks.json`에 둡니다.
이 숫자는 저희가 센 것이며 GenRank의 공식 순위가 아닙니다.

## 실행

파이썬 3만 있으면 됩니다. 따로 설치할 것이 없습니다.

```
python3 build.py                 # data/weeks.json 으로 화면 만들기
python3 -m http.server 8000      # http://localhost:8000 에서 보기
```

새 주 답변을 받으려면 [GenRank.com에서 받은 API 키](https://www.genrank.com/api-key)를 환경 변수로 넣습니다.

```
GENRANK_API_KEY=... python3 update.py && python3 build.py
```

키는 코드와 화면 어디에도 들어가지 않습니다. GitHub에서는 저장소의 Actions 비밀 값(`GENRANK_API_KEY`)으로만 씁니다.

## 구조

| 파일 | 하는 일 |
|---|---|
| `update.py` | 새 주 답변을 받아 제품 이름을 세고, 최근 9주만 남김 |
| `build.py` | 물건마다 페이지 하나씩 만듦 (`/cordless-vacuum/`처럼) |
| `page.html`, `style.css`, `app.js` | 화면 틀, 모양, 떨어지는 동작과 소리 |
| `.github/workflows/update.yml` | 매주 월요일 위 두 개를 차례로 실행 |

답변을 받지 못한 주에는 지난 결과를 그대로 두고 화면에 알립니다.

## 만든 방법

아이디어와 방향은 사람이 정하고, 코드 작성과 집계는 Claude의 도움을 받았습니다.
