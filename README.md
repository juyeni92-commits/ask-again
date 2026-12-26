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

5. 살아남은 제품을 찍었다면, 새 주가 나온 뒤 다시 왔을 때 그 제품이 또 나왔는지 알려 줍니다.

## 알게 된 것 (2026년 11월 1일 주부터 12월 27일 주까지)

- AI가 추천한 이름 10개 중 6개는 **바로 다음 주에** 안 나왔습니다. (첫 주 이름 1,933개 중 1,237개)
- 물건 48개 중 21개는 **첫 주에 AI가 제일 많이 말한 이름도** 끝까지 못 남았습니다.
- 9주 내내 나온 이름은 131개뿐이고 93%가 사라졌습니다. 물건 7개는 하나도 남지 않았습니다.

답변 3,063개를 센 결과입니다. 지난 주의 답변은 지금 AI에게 다시 물어도 받을 수 없어서, 매주 측정한 GenRank.com 데이터로만 알 수 있습니다.

같은 제품이 다른 표기로 적힌 경우는 다른 이름으로 셌고, 브랜드나 가게 이름도 함께 들어 있습니다.
끝까지 남았다는 것은 AI가 계속 말했다는 뜻이고, 제품이 제일 좋다는 뜻은 아닙니다.

## GenRank.com API를 쓰는 곳

출처: [GenRank.com](https://www.genrank.com/ko-kr)

API는 [`src/genrank_api.py`](src/genrank_api.py)에서 부릅니다. 화면에 나오는 이름, 떨어지는 주, 답변 수는 모두 이 응답으로 만듭니다.

| API | 쓰는 곳 |
|---|---|
| `GET https://www.genrank.com/api/v2/questions/{slug}/results?language=ko&week=YYYY-MM-DD` | 질문마다 그 주의 AI 답변과 제품 이름 |
| `GET https://www.genrank.com/api/v2/runs?language=ko` | 새 주 측정이 끝났는지 확인 |

1. 매주 월요일 GitHub Actions가 `genrank_api.py`를 실행해 새 주 응답을 받습니다.
2. 응답에서 제품 이름과 나온 횟수를 세어 `data/weeks.json`에 저장하고, 최근 9주만 남깁니다.
3. `src/build.py`가 그 파일로 물건마다 페이지를 하나씩 만들어 배포합니다.

답변 원문은 저장하지 않습니다. 이 숫자는 저희가 센 것이며 GenRank의 공식 순위가 아닙니다.
새 주 답변을 받지 못하면 지난 결과를 그대로 두고 화면에 알립니다.

## 실행

파이썬 3만 있으면 됩니다. 따로 설치할 것이 없습니다.

```
python3 src/build.py                    # 저장해 둔 응답으로 화면 만들기 (site/ 폴더)
python3 -m http.server 8000 -d site     # http://localhost:8000 에서 보기
```

새 주 답변을 받으려면 [GenRank.com에서 받은 API 키](https://www.genrank.com/api-key)를 환경 변수로 넣습니다.

```
GENRANK_API_KEY=... python3 src/genrank_api.py
```

키는 코드와 화면 어디에도 들어가지 않습니다. GitHub에서는 저장소의 Actions 비밀 값(`GENRANK_API_KEY`)으로만 씁니다.

## 구조

| 파일 | 하는 일 |
|---|---|
| `src/genrank_api.py` | GenRank.com API를 불러 새 주 응답을 받고 이름을 셈 |
| `src/build.py` | 저장한 응답으로 물건마다 페이지를 만듦 (`/cordless-vacuum/`처럼) |
| `src/page.html`, `src/style.css`, `src/app.js` | 화면 틀, 모양, 떨어지는 동작과 소리 |
| `data/weeks.json` | API 응답에서 센 최근 9주의 이름과 횟수 |
| `.github/workflows/update.yml` | 받기, 만들기, 배포를 차례로 실행 |

## 만든 방법

문제를 정하고 여러 안 중에서 고르고 써 보며 방향을 바꾸는 일은 사람이 했습니다. 아이디어 정리, 코드 작성, 집계는 Claude의 도움을 받았습니다.
