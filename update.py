# -*- coding: utf-8 -*-
"""
GenRank.com API에서 새 주의 답변을 받아 data/weeks.json 을 갱신합니다.

쓰는 API (모두 GET, https://www.genrank.com/api/v2)
  /runs?language=ko                      이번 주 측정이 끝났는지 확인
  /questions/{slug}/results?language=ko  질문 하나의 AI 답변과 제품 이름

API 키는 환경 변수 GENRANK_API_KEY 로만 읽고, 파일이나 화면에 남기지 않습니다.
답변 원문은 저장하지 않고 제품 이름과 나온 횟수만 셉니다.
"""
import collections
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://www.genrank.com/api/v2"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "weeks.json")
KEEP = 9      # 항상 최근 9주만 씁니다
GAP = 6.5     # 분당 10건 한도를 지키는 간격(초)


class ApiError(Exception):
    pass


def key_of(name):
    """띄어쓰기와 기호만 다른 이름을 같은 이름으로 봅니다."""
    return re.sub(r"[\s\W]", "", name).lower()


def get(path, **params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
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


def count(result):
    """답변마다 같은 제품은 한 번만 셉니다."""
    names, counter, answers = {}, collections.Counter(), 0
    for response in result.get("responses") or []:
        if not (response.get("response_text") or "").strip():
            continue
        answers += 1
        found = [e.get("name") for e in response.get("entities") or [] if e.get("name")]
        counter.update({key_of(name) for name in found if key_of(name)})
        for name in found:
            names.setdefault(key_of(name), name)
    return answers, dict(counter), names


def add_week(item, week, answers, counter, names):
    item["weeks"][week] = {"answers": answers, "names": counter}
    for old in sorted(item["weeks"])[:-KEEP]:
        del item["weeks"][old]
    used = {k for w in item["weeks"].values() for k in w["names"]}
    merged = dict(names, **item["names"])
    item["names"] = {k: merged[k] for k in used}


def update(data):
    have = max(max(item["weeks"]) for item in data["items"])
    runs = get("/runs", language="ko").get("runs") or []
    done = [r["week_start"] for r in runs if r.get("status") == "completed" and r.get("scope") != "regional"]
    if not done:
        raise ApiError("측정이 끝난 주가 없음")
    week = max(done)
    todo = [item for item in data["items"] if week not in item["weeks"] and week >= max(item["weeks"])]
    if not todo:
        print("새로 받을 주가 없어요. 지금 결과: {}".format(have))
        return 0
    failed = 0
    for item in todo:
        time.sleep(GAP)
        try:
            result = get("/questions/{}/results".format(item["slug"]), language="ko", week=week)
        except ApiError as error:
            failed += 1
            print("못 받음: {} ({})".format(item["label"], error))
            if "QUOTA" in str(error) or str(error).startswith("401"):
                raise
            continue
        answers, counter, names = count(result)
        if answers:
            add_week(item, week, answers, counter, names)
            print("받음: {} {}".format(item["label"], week))
        else:
            failed += 1
            print("빈 답변: {}".format(item["label"]))
    if failed == len(todo):
        raise ApiError("모든 질문을 못 받음")
    return failed


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)
    try:
        if not os.environ.get("GENRANK_API_KEY"):
            raise ApiError("GENRANK_API_KEY 없음")
        failed = update(data)
        data["status"] = "part" if failed else "ok"
        data["auto"] = True
        ok = True
    except ApiError as error:
        # 못 받아도 앱은 멈추지 않습니다. 지난 결과를 두고 화면에 알립니다.
        print("[갱신 실패] {}".format(error))
        data["status"], ok = "failed", False
    data["updated"] = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()
    with open(DATA + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(DATA + ".tmp", DATA)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
