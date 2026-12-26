# -*- coding: utf-8 -*-
"""
genrank_api.py가 저장한 GenRank.com API 응답(data/weeks.json)으로 화면을 만들어 site/ 에 둡니다.
물건마다 주소가 하나씩 있고, 내용은 첫 HTML에 모두 들어갑니다.

끝까지 남은 이름 = 최근 9주 동안 한 주도 빠지지 않고 AI 답변에 나온 이름
"""
import collections
import datetime
import html
import json
import os
import re
import shutil
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "site")
SITE = "https://juyeni92-commits.github.io/ask-again/"
HOME = "cordless-vacuum"
esc = html.escape


def day(week, year=False):
    y, m, d = map(int, week.split("-"))
    return ("{}년 ".format(y) if year else "") + "{}월 {}일".format(m, d)


def josa(word, with_final, without):
    code = ord(word[-1]) - 0xAC00
    return with_final if 0 <= code < 11172 and code % 28 else without


def top_fact(item, weeks, out):
    """첫 주에 AI가 제일 많이 말한 이름은 끝까지 남았을까? (문장, 남았는지)"""
    first = item["weeks"][weeks[0]]["names"]
    most = max(first.values())
    tops = [k for k in first if first[k] == most]
    left = [k for k in tops if out[k] == len(weeks)]
    if len(tops) == 1:
        name = item["names"][tops[0]]
        if left:
            return "첫 주에 AI가 제일 많이 말한 “{}”{} 끝까지 남았어요.".format(name, josa(name, "은", "는")), True
        return "첫 주에 AI가 제일 많이 말한 “{}”도 {}주째에 떨어졌어요.".format(name, out[tops[0]] + 1), False
    if left:
        return "첫 주에 AI가 제일 많이 말한 이름 {}개 중 {}개가 끝까지 남았어요.".format(len(tops), len(left)), True
    return "첫 주에 AI가 제일 많이 말한 이름 {}개도 모두 떨어졌어요.".format(len(tops)), False


def next_monday(week):
    day_ = datetime.date.fromisoformat(week) + datetime.timedelta(days=8)
    return "{}월 {}일 월요일".format(day_.month, day_.day)


def summarize(item):
    weeks = sorted(item["weeks"])
    sets = [set(item["weeks"][w]["names"]) for w in weeks]
    total = collections.Counter()
    for w in weeks:
        total.update(item["weeks"][w]["names"])
    # 이름마다 몇 번째 주에 처음 빠지는지. 끝까지 있으면 len(weeks)
    out = {k: next((i for i in range(1, len(weeks)) if k not in sets[i]), len(weeks)) for k in sets[0]}
    seen, new = set(), []
    for s in sets:
        new.append(len(s - seen))
        seen |= s
    fact, top_left = top_fact(item, weeks, out)
    return {"fact": fact, "top_left": top_left, "soon": sum(out[k] == 1 for k in out), "w": weeks, "new": new, "t": sum(item["weeks"][w]["answers"] for w in weeks),
            "n": [[item["names"][k], out[k], total[k]] for k in sorted(out)]}


def won(name):
    return "https://search.naver.com/search.naver?query=" + urllib.parse.quote(name + " 가격")


def nav(items, root, here):
    parts = []
    for group in dict.fromkeys(i["group"] for i in items):
        links = "".join('<a href="{}{}/">{}</a>'.format(root, i["path"], esc(i["label"]))
                        for i in items if i["group"] == group and i["path"] != here)
        if links:
            parts.append("<h2>{}</h2><div>{}</div>".format(esc(group), links))
    return "<nav>" + "".join(parts) + "</nav>"


def options(items, root, here):
    parts = []
    for group in dict.fromkeys(i["group"] for i in items):
        parts.append('<optgroup label="{}">{}</optgroup>'.format(esc(group), "".join(
            '<option value="{}{}/"{}>{}</option>'.format(root, i["path"], " selected" if i["path"] == here else "", esc(i["label"]))
            for i in items if i["group"] == group)))
    return "".join(parts)


def found(items):
    """물건 전체에서 찾은 사실"""
    first, soon = sum(len(i["s"]["n"]) for i in items), sum(i["s"]["soon"] for i in items)
    lost = sum(not i["s"]["top_left"] for i in items)
    return ("AI가 추천한 이름 10개 중 {:.0f}개는 바로 다음 주에 안 나왔어요. 물건 {}개 중 {}개는 첫 주에 AI가 제일 많이 말한 이름도 끝까지 못 남았어요."
            ).format(10 * soon / first, len(items), lost)


def page(items, index, data, home=False):
    item, root = items[index], "" if home else "../"
    s = item["s"]
    q = "https://www.genrank.com/ko-kr/q/" + item["slug"]
    weeks, last = s["w"], len(s["w"])
    stay = sorted((x for x in s["n"] if x[1] == last), key=lambda x: -x[2])
    first = len(s["n"])
    url = SITE + ("" if home else item["path"] + "/")
    span = "{} 주부터 {} 주까지".format(day(weeks[0], True), day(weeks[-1], weeks[0][:4] != weeks[-1][:4]))
    left = "{}개만 남았어요".format(len(stay)) if stay else "하나도 안 남았어요"
    if home:
        title = "대신 물어봤어요: 내가 찍은 제품, 끝까지 살아남을까?"
        desc = "AI가 추천한 제품, 다시 물어도 또 나올까요? 물건 {}개를 {}주 동안 AI에게 다시 물은 답변으로 확인해 보세요.".format(len(items), last)
    else:
        title = "{} 추천, AI에게 {}주 다시 물었더니 {} | 대신 물어봤어요".format(item["label"], last, "{}개만 남음".format(len(stay)) if stay else "하나도 안 남음")
        desc = "“{}”를 {}주 동안 AI에게 다시 물었어요. 첫 주에 나온 이름 {}개 중 {}. {} 답변 {}개.".format(item["question"], last, first, left, span, s["t"])
    result = "<h2>{}주 내내 나온 이름 {}개</h2><p>{}</p>".format(last, len(stay), esc(s["fact"]))
    if stay:
        result += "<ol>" + "".join('<li><a href="{}" target="_blank" rel="noopener">{}</a> (답변 {}개 중 {}개)</li>'.format(
            esc(won(x[0])), esc(x[0]), s["t"], x[2]) for x in stay) + "</ol><p>이름을 누르면 가격을 찾아볼 수 있어요. 오래 남았다는 건 AI가 계속 말했다는 뜻이고, 제일 좋다는 뜻은 아니에요.</p>"
    else:
        result += "<p>첫 주에 나온 이름 {}개가 전부 사라졌어요. AI 답이 매번 바뀌는 질문이에요.</p>".format(first)
    for i in range(1, last):
        gone = [x[0] for x in s["n"] if x[1] == i]
        if gone:
            result += '<h2>{} 주에 떨어진 이름 {}개</h2><p class="gone">{}</p>'.format(day(weeks[i]), len(gone), esc(", ".join(gone)))
    result += '<p>이 답변이 나온 곳: <a href="{}" target="_blank" rel="noopener">GenRank.com “{}”</a>, 측정 주 {}</p>'.format(q, esc(item["question"]), span)
    names = "".join('<button class="n" aria-pressed="false"><span>{}</span><small>답변 {}개 중 {}개</small></button>'.format(esc(x[0]), s["t"], x[2]) for x in s["n"])
    payload = {"l": item["label"], "q": item["question"], "t": s["t"], "w": weeks, "new": s["new"], "n": s["n"],
               "fact": s["fact"], "next_day": next_monday(weeks[-1]) if data.get("auto") else "", "root": root, "path": item["path"],
               "status": data["status"], "url": url, "next": root + items[(index + 1) % len(items)]["path"] + "/"}
    fresh = " 매주 월요일에 새 답변으로 바뀌어요." if data.get("auto") else ""
    view = {
        "title": esc(title), "desc": esc(desc), "url": url, "root": root, "path": item["path"],
        "og": SITE + "og/" + ("home" if home else item["path"]) + ".jpg",
        "options": options(items, root, item["path"]),
        "question": esc(item["question"]), "count": str(first), "names": names, "result": result,
        "nav": nav(items, root, None if home else item["path"]), "total": str(len(items)), "found": found(items),
        "source": '데이터 출처 <a href="{}" target="_blank" rel="noopener">GenRank.com</a>, {} {}주치 답변.{}'.format(q, span, last, fresh),
        "data": json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: view[m.group(1)], TEMPLATE)


def write(path, text):
    path = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    with open(os.path.join(ROOT, "data", "weeks.json"), encoding="utf-8") as f:
        data = json.load(f)
    items = data["items"]
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "og"), os.path.join(OUT, "og"))
    for name in ("style.css", "app.js"):
        shutil.copy(os.path.join(HERE, name), OUT)
    for item in items:
        item["s"] = summarize(item)
    for i, item in enumerate(items):
        write(item["path"] + "/index.html", page(items, i, data))
    write("index.html", page(items, next(i for i, x in enumerate(items) if x["path"] == HOME), data, home=True))
    write("404.html", MISSING.replace("{{nav}}", nav(items, "/ask-again/", None)))
    # 다시 온 사람이 지난번에 찍은 제품이 새 주에도 나왔는지 확인할 때 쓴다
    write("latest.json", json.dumps({"week": max(i["s"]["w"][-1] for i in items), "items": {
        i["path"]: list(i["weeks"][i["s"]["w"][-1]]["names"]) for i in items}}, ensure_ascii=False, separators=(",", ":")))
    urls = [SITE] + [SITE + i["path"] + "/" for i in items]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        "<url><loc>{}</loc><lastmod>{}</lastmod></url>\n".format(u, data["updated"]) for u in urls) + "</urlset>\n")
    first = sum(len(i["s"]["n"]) for i in items)
    stay = sum(x[1] == len(i["s"]["w"]) for i in items for x in i["s"]["n"])
    print(found(items))
    print("물건 {}개, 답변 {}개, 첫 주 이름 {}개, 남은 이름 {}개, 사라짐 {:.0f}%".format(
        len(items), sum(i["s"]["t"] for i in items), first, stay, 100 * (first - stay) / first))


with open(os.path.join(HERE, "page.html"), encoding="utf-8") as _f:
    TEMPLATE = _f.read()
with open(os.path.join(HERE, "missing.html"), encoding="utf-8") as _f:
    MISSING = _f.read()

if __name__ == "__main__":
    main()
