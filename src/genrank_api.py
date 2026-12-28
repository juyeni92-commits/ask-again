# -*- coding: utf-8 -*-
"""
GenRank.com API를 불러 새 주의 답변을 받고, 시험표와 맞춰 센 결과를 data/weeks.json 에 저장합니다.
화면에 나오는 이름, 나온 주, 확인된 비율은 모두 여기서 받은 응답으로 만듭니다.

  GET https://www.genrank.com/api/v2/runs?language=ko
      새 주 측정이 끝났는지 확인
  GET https://www.genrank.com/api/v2/questions/{slug}/results?language=ko&week=YYYY-MM-DD
      질문 하나에 대한 그 주의 AI 답변과 제품 이름

API 키는 환경 변수 GENRANK_API_KEY 로만 읽고, 파일이나 화면에 남기지 않습니다.
답변 원문은 저장하지 않고, 원문에서 찾은 제품 이름과 나온 횟수만 셉니다.
"""
import collections
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from names import seen_in, sort_answer, tidy  # noqa: E402

RUNS = "https://www.genrank.com/api/v2/runs?language=ko"
RESULTS = "https://www.genrank.com/api/v2/questions/{slug}/results?language=ko&week={week}"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "weeks.json")
TESTS = os.path.join(os.path.dirname(DATA), "tests.json")
KEEP = 9      # 항상 최근 9주만 씁니다
GAP = 6.5     # 분당 10건 한도를 지키는 간격(초)


class ApiError(Exception):
    pass


def fetch(url):
    """GenRank.com API를 부릅니다. 잠깐 막히면 쉬었다가 다시 부릅니다."""
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GENRANK_API_KEY"].strip(),
        "Accept": "application/json", "User-Agent": "ask-again/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            try:
                code = json.loads(error.read().decode("utf-8")).get("code", "")
            except (ValueError, AttributeError):
                code = ""
            if error.code in (429, 500, 502, 503, 504) and code != "QUOTA_EXCEEDED" and attempt < 3:
                time.sleep(20 * (attempt + 1))
                continue
            raise ApiError("{} {}".format(error.code, code).strip())
        except (urllib.error.URLError, OSError, ValueError) as error:
            if attempt < 3:
                time.sleep(20 * (attempt + 1))
                continue
            raise ApiError(type(error).__name__)


def count(result, test, not_product, known):
    """답마다 같은 제품은 한 번만 셉니다. 시험한 제품인지, 앞서 나온 이름(known)이 또 나왔는지는 답의 문장으로 정합니다."""
    same, names, counter, texts = collections.Counter(), {}, collections.Counter(), []
    for response in result.get("responses") or []:
        text = response.get("response_text") or ""
        if not text.strip():
            continue
        texts.append(tidy(text))
        found, rest = sort_answer(text, [e.get("name") for e in response.get("entities") or []],
                                  test["products"], not_product, test["not_item"])
        same.update(found)
        counter.update(rest.keys())
        for key, name in rest.items():
            names.setdefault(key, name)
    seen = sorted(seen_in({**known, **names}, texts))
    return len(texts), {"answers": len(texts), "same": dict(same), "names": dict(counter), "seen": seen}, names


def add_week(item, week, counted, names):
    item["weeks"][week] = counted
    for old in sorted(item["weeks"])[:-KEEP]:
        del item["weeks"][old]
    used = {k for w in item["weeks"].values() for k in w["names"]}
    merged = dict(names, **item["names"])
    item["names"] = {k: merged[k] for k in used}


def update(data):
    with open(TESTS, encoding="utf-8") as f:
        tests = json.load(f)
    have = max(max(item["weeks"]) for item in data["items"])
    runs = fetch(RUNS).get("runs") or []
    done = [r["week_start"] for r in runs if r.get("status") == "completed" and r.get("scope") != "regional"]
    if not done:
        raise ApiError("측정이 끝난 주가 없음")
    week = max(done)
    todo = [(item, week) for item in data["items"] if week not in item["weeks"] and week >= max(item["weeks"])]
    # 문장으로 확인하지 못한 주가 있으면 다시 받아 채웁니다
    todo += [(item, w) for item in data["items"] for w in sorted(item["weeks"]) if "seen" not in item["weeks"][w]]
    if not todo:
        print("새로 받을 주가 없어요. 지금 결과: {}".format(have))
        return 0
    failed = 0
    for item, week in todo:
        time.sleep(GAP)
        try:
            result = fetch(RESULTS.format(slug=item["slug"], week=week))
        except ApiError as error:
            failed += 1
            print("못 받음: {} ({})".format(item["label"], error))
            if "QUOTA" in str(error) or str(error).startswith("401"):
                raise
            continue
        answers, counted, names = count(result, tests["items"][item["path"]], tests["not_product"], item["names"])
        if answers:
            add_week(item, week, counted, names)
            print("받음: {} {}".format(item["label"], week))
        else:
            failed += 1
            print("빈 답변: {}".format(item["label"]))
    if failed == len(todo):
        raise ApiError("모든 질문을 못 받음")
    return failed


def today():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date()


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    try:
        if not os.environ.get("GENRANK_API_KEY"):
            raise ApiError("GENRANK_API_KEY 없음")
        data["status"] = "part" if update(data) else "ok"
        data["auto"] = True
    except ApiError as error:
        # 못 받아도 앱은 멈추지 않습니다. 지난 결과를 두고, 새 주가 늦어졌으면 화면에 알립니다.
        print("[갱신 실패] {}".format(error))
        last = datetime.date.fromisoformat(max(max(item["weeks"]) for item in data["items"]))
        data["status"] = "failed" if (today() - last).days >= 8 else "ok"
    data["updated"] = today().isoformat()
    with open(DATA + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(DATA + ".tmp", DATA)


if __name__ == "__main__":
    main()
