# -*- coding: utf-8 -*-
"""
data/weeks.json 으로 화면을 만듭니다. (물건마다 주소 하나, 내용은 첫 HTML에 모두 들어감)

  python3 build.py

끝까지 남은 이름 = 최근 9주 동안 한 주도 빠지지 않고 AI 답변에 나온 이름
"""
import collections
import html
import json
import os
import re
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://juyeni92-commits.github.io/ask-again/"
HOME = "cordless-vacuum"
esc = html.escape


def day(week, year=False):
    y, m, d = map(int, week.split("-"))
    return ("{}년 ".format(y) if year else "") + "{}월 {}일".format(m, d)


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
    return {"w": weeks, "new": new, "t": sum(item["weeks"][w]["answers"] for w in weeks),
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
    result = "<h2>{}주 내내 나온 이름 {}개</h2>".format(last, len(stay))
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
               "status": data["status"], "url": url, "next": root + items[(index + 1) % len(items)]["path"] + "/"}
    fresh = " 매주 월요일에 새 답변으로 바뀌어요." if data.get("auto") else ""
    view = {
        "title": esc(title), "desc": esc(desc), "url": url, "root": root,
        "og": SITE + "og/" + ("home" if home else item["path"]) + ".jpg",
        "options": options(items, root, item["path"]),
        "question": esc(item["question"]), "count": str(first), "names": names, "result": result,
        "nav": nav(items, root, None if home else item["path"]), "total": str(len(items)),
        "source": '데이터 출처 <a href="{}" target="_blank" rel="noopener">GenRank.com</a>, {} {}주치 답변.{}'.format(q, span, last, fresh),
        "data": json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: view[m.group(1)], TEMPLATE)


def write(path, text):
    path = os.path.join(HERE, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    with open(os.path.join(HERE, "data", "weeks.json"), encoding="utf-8") as f:
        data = json.load(f)
    items = data["items"]
    for item in items:
        item["s"] = summarize(item)
    for i, item in enumerate(items):
        write(item["path"] + "/index.html", page(items, i, data))
    write("index.html", page(items, next(i for i, x in enumerate(items) if x["path"] == HOME), data, home=True))
    write("404.html", MISSING.replace("{{nav}}", nav(items, "/ask-again/", None)))
    urls = [SITE] + [SITE + i["path"] + "/" for i in items]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        "<url><loc>{}</loc><lastmod>{}</lastmod></url>\n".format(u, data["updated"]) for u in urls) + "</urlset>\n")
    first = sum(len(i["s"]["n"]) for i in items)
    stay = sum(x[1] == len(i["s"]["w"]) for i in items for x in i["s"]["n"])
    print("물건 {}개, 답변 {}개, 첫 주 이름 {}개, 남은 이름 {}개, 사라짐 {:.0f}%".format(
        len(items), sum(i["s"]["t"] for i in items), first, stay, 100 * (first - stay) / first))


with open(os.path.join(HERE, "page.html"), encoding="utf-8") as _f:
    TEMPLATE = _f.read()
with open(os.path.join(HERE, "missing.html"), encoding="utf-8") as _f:
    MISSING = _f.read()

if __name__ == "__main__":
    main()
