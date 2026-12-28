# 대신 물어봤어요

**AI가 추천한 제품, 대신 다시 물어봤어요**

AI에게 제품을 추천받은 사람이, 사기 직전에 여는 앱입니다.
매주 다시 물어도 또 나오는 제품인지 보고, 이어서 실제로 시험한 제품인지까지 확인합니다.

앱: https://juyeni92-commits.github.io/ask-again/

![휴대폰 화면](docs/screens.png)

## 쓰는 법

1. 사려는 물건을 고르면, 첫 주에 AI가 말한 이름이 모두 나옵니다. 사려는 제품이 있으면 누릅니다.
2. "대신 다시 물어보기"를 한 번 누르면 다음 주 답들을 차례로 맞춰봅니다. **어느 주 답에 안 나온 이름은 빠집니다.**
3. 끝까지 나온 이름은 이어서 **시험표와 맞춰집니다.** 시험 결과가 있는 제품은 원문으로 이어지고, 없는 이름은 "아직 몰라요"라고 알려 줍니다. 중간에 빠졌어도 시험 결과가 있으면 따로 보여 줍니다.
4. 내가 받은 AI 답을 **통째로 붙여넣으면** 그 안의 제품이 몇 주나 나왔는지, 시험 결과가 있는지 한꺼번에 맞춰 줍니다. 붙여넣은 글은 어디에도 보내지 않습니다.
5. 다음에 다시 오면, 지난번에 고른 제품이 새 주의 AI 답에도 나왔는지 알려 줍니다.

## 알게 된 것 (2026년 10월 25일 주부터 12월 27일 주까지, 답 323개)

- 매운 라면은 첫 주(11월 1일 주)에 나온 이름 28개 중 **9주 내내 나온 것이 9개**, 그중 시험 결과까지 있는 것이 7개입니다. 보습크림은 36개 중 5개, 그중 3개입니다. (12월 27일 주까지)
- AI가 다섯 가지 물건의 이름을 1,877번 말했는데, **시험한 바로 그 제품은 658번(35%)**이었습니다. 물건마다 크게 달라서 매운 라면은 66%, 식기세척기 세제와 캡슐 세제는 22%입니다.
- 캡슐 세제 답 66개(10월 25일 주~12월 20일 주)를 읽어 보니 33개가 소비자원 시험을 말했고, 그중 25개에는 시험한 해가 없었습니다. 3개는 2019년 시험의 값을 썼습니다.
- 그릭요거트 답 가운데에는 시험 숫자를 **다른 제품에 붙인 것**도 있었습니다. 요즘 플레인의 고형분 숫자를 그릭데이 시그니처의 것이라고 했습니다.

GenRank.com에서 순위를 보는 것만으로는 알 수 없고, 매주 쌓인 AI 답과 시험표를 맞춰야 보이는 사실입니다.

## 정확성을 지키는 규칙

1. 비교는 상표가 아니라 **제품 하나**로 합니다. 이름이 애매하면 시험한 제품으로 치지 않습니다. 시험한 제품인지는 정리된 이름이 아니라 **AI가 실제로 쓴 문장**으로 정합니다. 규칙은 [`src/names.py`](src/names.py)와 [`data/tests.json`](data/tests.json)에 모두 있습니다.
2. 시험한 제품 이름은 원문을 열어 맞춥니다. 맞춰 볼 수 없는 물건은 넣지 않습니다.
3. 시험의 등급과 측정값은 옮겨 적지 않고 원문으로 연결합니다. 시험 결과의 권리는 만든 기관에 있고, 옮겨 적다가 틀리는 일도 없앨 수 있습니다.
4. 결과 옆에 시험을 발표한 날을 적습니다. 1년이 넘으면 화면에 저절로 표시됩니다.
5. 이 앱이 나누는 것은 좋고 나쁨이 아니라 **시험 결과가 있는지**입니다. 시험하지 않은 제품을 탈락한 것처럼 보여 주지 않습니다. 더 좋은 제품일 수도 있기 때문입니다.
6. "안 나왔다"는 GenRank가 정리한 이름 목록이 아니라 **답의 문장을 직접 보고** 정합니다. 목록만 보면 148건 중 20건이 틀렸습니다. 문장으로 확인하지 못한 주는 쓰지 않습니다. AI가 다시 말하지 않았다고 나쁜 제품이라는 뜻은 아닙니다.
7. 광고나 제휴를 받지 않습니다.

확인 결과는 [`docs/check.md`](docs/check.md)에 있습니다.

## GenRank.com API를 쓰는 곳

출처: [GenRank.com](https://www.genrank.com/ko-kr)

| API | 쓰는 곳 |
|---|---|
| `GET https://www.genrank.com/api/v2/questions/{slug}/results?language=ko&week=YYYY-MM-DD` | 질문마다 그 주의 AI 답(`response_text`)과 제품 이름(`entities`) |
| `GET https://www.genrank.com/api/v2/runs?language=ko` | 새 주 측정이 끝났는지 확인 |

화면의 이름, 말한 횟수, 나온 주, 확인된 비율은 모두 이 응답으로 만듭니다.
매주 월요일 GitHub Actions가 새 주 응답을 받아 센 결과를 `data/weeks.json`에 저장하고 화면을 다시 만듭니다. 최근 9주만 남기고, 답변 원문은 저장하지 않습니다.
새 답을 못 받으면 지난 결과를 그대로 두고 화면에 알립니다.
이 숫자는 저희가 센 것이며 GenRank의 공식 순위가 아닙니다.

## 연결한 시험 자료

| 물건 | 자료 | 발표 |
|---|---|---|
| 캡슐 세제 8개 | [한국소비자원 비교공감 제2026-13호](https://www.consumer.go.kr/user/ftc/consumer/cnsmrBBS/79/selectInfoRptDetail.do?infoId=A1081402) | 2026.8.19 |
| 보습크림 8개 | [한국소비자원 비교공감 제2026-19호](https://www.consumer.go.kr/user/ftc/consumer/cnsmrBBS/79/selectInfoRptDetail.do?infoId=A1081469) | 2026.11.17 |
| 매운 라면 12개 | [한국소비자원 비교공감 제2026-18호](https://www.consumer.go.kr/user/ftc/consumer/cnsmrBBS/79/selectInfoRptDetail.do?infoId=A1081466) | 2026.11.11 |
| 그릭요거트 17개 | [한국소비자원 비교공감](https://www.consumer.go.kr/user/ftc/consumer/cnsmrBBS/79/selectInfoRptDetail.do?infoId=A1081290) | 2026.3.4 |
| 식기세척기 세제 6개 | [한국소비자원 비교공감](https://www.consumer.go.kr/user/ftc/consumer/cnsmrBBS/79/selectInfoRptDetail.do?infoId=A1081256) | 2026.1.8 |

## 실행

파이썬 3만 있으면 됩니다. 따로 설치할 것이 없습니다.

```
python3 src/build.py                    # 저장해 둔 응답으로 화면 만들기 (site/ 폴더)
python3 -m http.server 8000 -d site     # http://localhost:8000 에서 보기
```

새 주 답을 받으려면 [GenRank.com에서 받은 API 키](https://www.genrank.com/api-key)를 환경 변수로 넣습니다.

```
GENRANK_API_KEY=... python3 src/genrank_api.py
```

키는 코드와 화면 어디에도 들어가지 않습니다. GitHub에서는 저장소의 Actions 비밀 값(`GENRANK_API_KEY`)으로만 씁니다.

## 구조

| 파일 | 하는 일 |
|---|---|
| `src/genrank_api.py` | GenRank.com API를 불러 새 주 응답을 받고 이름을 셈 |
| `src/names.py` | AI 답의 문장에서 시험한 제품을 찾고 나머지 이름을 나눔 |
| `src/build.py` | 물건마다, 시험한 제품마다 주소가 있는 화면 57쪽을 만듦 |
| `src/page.html`, `src/style.css`, `src/app.js` | 화면 틀, 모양, 다시 물어보기와 시험표 맞추기, 붙여넣은 답 맞춰보기 |
| `data/weeks.json` | API 응답에서 센 최근 9주의 이름과 횟수 |
| `data/tests.json` | 시험한 제품 이름, 원문 주소, 이름을 맞추는 규칙 |
| `.github/workflows/update.yml` | 받기, 만들기, 배포를 차례로 실행 |

물건을 더하려면 `data/tests.json`에 시험한 제품 이름과 원문 주소를 넣고 `data/weeks.json`에 질문을 더하면 됩니다.

## 만든 방법

문제를 정하고 여러 안 중에서 고르고 써 보며 방향을 바꾸는 일은 사람이 했습니다. 아이디어 정리, 코드 작성, 제품 이름 대조와 집계는 Claude의 도움을 받았습니다.
