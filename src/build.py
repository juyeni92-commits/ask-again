# -*- coding: utf-8 -*-
"""
GenRank.com API 응답(data/weeks.json)과 시험표(data/tests.json)를 맞춰 site/ 에 화면을 만듭니다.

  /                    제품 이름으로 찾기
  /laundry-capsule/    물건마다 한 쪽: AI가 말한 이름을 시험한 제품과 맞춰보기
  /laundry-capsule/persil-disc-pro/   시험한 제품마다 한 쪽. 시험 결과는 옮기지 않고 원문으로 연결
"""
import datetime
import html
import json
import os
import re
import shutil
import sys
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from names import key_of, sort_names  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "site")
SITE = "https://juyeni92-commits.github.io/ask-again/"
esc = html.escape
SAY = ("same", "brand", "none")


def day(iso, year=True):
    y, m, d = map(int, iso.split("-"))
    return ("{}년 ".format(y) if year else "") + "{}월 {}일".format(m, d)


def josa(word, a, b):
    word = re.sub(r"[^가-힣0-9A-Za-z]", "", word)
    code = ord(word[-1]) - 0xAC00
    return a if 0 <= code < 11172 and code % 28 else b


def price_url(name):
    return "https://search.shopping.naver.com/search/all?query=" + urllib.parse.quote(name)


def weeks_row(flags, weeks):
    cells = "".join('<i class="{}"></i>'.format("on" if f else "") for f in flags)
    return '<p class="wk"><span aria-hidden="true">{}</span>{}주 중 {}주에 나왔어요</p>'.format(cells, len(weeks), sum(flags))


def field(rows):
    """AI가 말한 이름을 말한 횟수만큼 점으로 찍는다"""
    dots = [k for kind in ("same", "brand", "none") for k in [kind] * sum(r["n"] for r in rows if r["kind"] == kind)]
    per, size = 28, 12
    path = {"same": "", "brand": "", "none": ""}
    for i, k in enumerate(dots):
        path[k] += "M{} {}h0".format(i % per * size + 6, i // per * size + 6)
    height = (len(dots) + per - 1) // per * size
    return ('<svg class="field" viewBox="0 0 {} {}" role="img" aria-label="이름 {}번 중 확인된 것 {}번">'.format(per * size, height, len(dots), dots.count("same"))
            + "".join('<path class="{}" d="{}"/>'.format(k, p) for k, p in path.items() if p) + "</svg>")


def fill(view):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(view[m.group(1)]), PAGE)


def write(path, text):
    path = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def shell(title, desc, path, og, body, data, root, cls):
    """모든 쪽이 함께 쓰는 틀"""
    URLS.append(path)
    write(path + "index.html", fill({
        "title": esc(title), "desc": esc(desc), "url": SITE + path, "og": SITE + "og/" + og + ".jpg", "root": root, "body": body, "cls": cls,
        "data": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")}))


def status(data):
    if data["status"] == "failed":
        return '<p class="note" role="status">이번 주 AI 답을 아직 못 받았어요. 지금은 지난번에 받은 답이에요.</p>'
    if data["status"] == "part":
        return '<p class="note" role="status">이번 주 AI 답을 일부만 받았어요. 못 받은 물건은 지난번 답이에요.</p>'
    return ""


def source(item, test, weeks, data):
    old = "" if (datetime.date.fromisoformat(data["updated"]) - datetime.date.fromisoformat(test["date"])).days <= 365 else " <b>1년이 넘은 시험이에요.</b>"
    return ('<footer><h2>어디서 온 정보인가요</h2>'
            '<p><b>AI 답</b> 출처 <a href="https://www.genrank.com/ko-kr/q/{slug}" target="_blank" rel="noopener">GenRank.com “{q}”</a>, {a} 주부터 {b} 주까지 {n}번 받은 답. 매주 새 답으로 바뀌어요.</p>'
            '<p><b>시험</b> <a href="{url}" target="_blank" rel="noopener">{agency} {title} 시험({no})</a>, {date} 발표.{old} 시험한 제품 이름은 {checked}에 원문과 맞췄어요.</p>'
            '<p><b>시험 결과</b> 등급과 숫자는 여기에 옮겨 적지 않았어요. 원문에서 직접 보세요. 시험한 그 제품에만 쓸 수 있는 결과예요.</p>'
            '<p>광고나 제휴를 받지 않아요. AI가 많이 말했다고 더 좋은 제품이라는 뜻은 아니에요.</p></footer>').format(
        slug=item["slug"], q=esc(item["question"]), a=day(weeks[0]), b=day(weeks[-1]), n=sum(w["answers"] for w in item["weeks"].values()),
        url=esc(test["url"]), agency=TESTS["agency"], title=test["title"], no=test["no"], date=day(test["date"]), old=old,
        checked=day(TESTS["checked"]))


def item_page(item, data):
    test, rows, weeks, path = item["t"], item["rows"], item["w"], item["path"] + "/"
    total = sum(r["n"] for r in rows)
    part = {k: sum(r["n"] for r in rows if r["kind"] == k) for k in SAY}
    lists = ""
    for kind, head in (("same", "시험한 제품과 이름이 같아요"), ("brand", "상표만 같거나, 어떤 제품인지 알 수 없어요"), ("none", "이번 시험에 없는 상표예요")):
        head += " ({}개)".format(sum(r["kind"] == kind for r in rows))
        lists += "<h3>{}</h3><p>{}</p>".format(head, esc(", ".join(r["name"] for r in rows if r["kind"] == kind)))
    table = "".join('<li><a href="{}/">{}</a></li>'.format(p["slug"], esc(p["name"])) for p in test["products"])
    found = ""
    if test.get("found"):
        f = test["found"]
        found = '<section class="sheet"><h2>{}</h2>{}<p><a href="{}" target="_blank" rel="noopener">{}</a></p></section>'.format(
            esc(f["h"]), "".join("<p>{}</p>".format(esc(p)) for p in f["p"]), esc(f["src"][1]), esc(f["src"][0]))
    first, keep, both = funnel(item)
    body = ('<h1>{label} 추천,<br>다시 물어도<br>또 나올까?</h1>{status}'
            '<p class="lead">AI에게 “{q}”라고 물었더니 첫 주에 나온 이름 {nt}개예요. 사려는 제품이 있으면 눌러보세요.</p>'
            '<div id="board" class="board"><ul class="tags">{tags}</ul></div>'
            '{box}{found}'
            '<details><summary>시험한 제품 {m}개 모두 보기</summary><ul class="all">{table}</ul></details>'
            '<details><summary>이름을 어떻게 나눴는지 보기</summary><p>{n}주 동안 AI가 이름을 모두 {total}번 말했고, 그중 {same}번이 시험한 바로 그 제품이에요. 같은 이름이 여러 번 나온 것까지 센 숫자예요.</p>{field}'
            '<ul class="key"><li class="same">시험한 그 제품 {same}번</li><li class="brand">상표만 같거나 알 수 없음 {brand}번</li><li class="nope">이번 시험에 없음 {none}번</li></ul>{lists}<p>한 주라도 답에 안 나오면 그 주부터 뺐어요. 더 긴 이름 속에 나온 것도 나온 것으로 쳤어요. 같은 제품을 AI가 전혀 다르게 적었으면 다른 이름으로 셌을 수 있어요.</p><p>AI가 한 번도 말하지 않은 시험 제품은 여기에 없어요. 가게 이름이나 린스처럼 이 물건이 아닌 것은 뺐어요. 이름이 애매하면 확인된 것으로 치지 않았어요.</p></details>{others}{src}').format(
        label=esc(item["label"]), status=status(data), q=esc(item["question"]), n=len(weeks), nt=len(first), tags="".join("<li>{}</li>".format(esc(r["name"])) for r in first), box=ask_box(), total=total, same=part["same"], brand=part["brand"], none=part["none"],
        field=field(rows), m=len(test["products"]), found=found, table=table, lists=lists, others=others(item, "../"), src=source(item, test, weeks, data))
    payload = {"page": "item", "root": "../", "items": [pack(item)]}
    shell("{} 추천, 다시 물어도 나온 건 {}개 중 {}개 | 대신 물어봤어요".format(item["label"], len(first), len(keep)),
          "AI가 추천한 {} 이름 {}개 중 {}주 내내 나온 건 {}개, {} 시험 결과까지 있는 건 {}개예요. 사려는 제품은 어떤지 바로 확인해 보세요.".format(item["label"], len(first), len(weeks), len(keep), TESTS["agency"], len(both)),
          path, item["path"], body, payload, "../", "item")


def product_page(item, p, data):
    test, weeks = item["t"], item["w"]
    row = next((r for r in item["rows"] if r["key"] == p["slug"]), None)
    said = weeks_row(row["weeks"], weeks) if row else '<p class="wk">최근 {}주 동안 AI 답에 이 이름이 안 나왔어요.</p>'.format(len(weeks))
    note = '<p class="note">{}</p>'.format(esc(p["note"])) if p["note"] else ""
    body = ('<p class="up"><a href="../">{label} 이름 모두 보기</a></p><article class="ticket"><p class="stamp">시험한 제품이에요<small>{date} 발표</small></p>'
            '<h1>{name}</h1><p>시험 결과가 있다는 뜻이고, 좋은 제품이라는 뜻은 아니에요. 살 때 <b>포장의 이름이 똑같은지</b> 보세요. 같은 상표의 다른 제품에는 이 결과를 쓰면 안 돼요.</p>{note}'
            '<h2>시험 원문에서 볼 것</h2><p>{look}</p><p>한국소비자원이 {m}개를 함께 시험했어요. 등급과 숫자는 원문에서 직접 보세요.</p>'
            '<h2>AI는 계속 말했을까</h2>{said}</article>'
            '<div class="act"><a class="go" href="{url}" target="_blank" rel="noopener">시험 결과 원문 보기</a><a class="line" href="{shop}" target="_blank" rel="noopener">지금 값 보기</a><button type="button" class="line" id="send">같이 살 사람에게 보내기</button></div>{src}').format(
        label=esc(item["label"]), date=day(test["date"]), name=esc(p["name"]), note=note, m=len(test["products"]), look=esc(test["look"]), url=esc(test["url"]),
        said=said, shop=esc(price_url(p["name"])), src=source(item, test, weeks, data))
    shell("{}, 확인된 제품일까? | 대신 물어봤어요".format(p["name"]),
          "{}이 시험한 제품이에요({} 발표). 시험 원문과, AI가 최근 몇 주나 이 이름을 말했는지 보여줘요.".format(TESTS["agency"], day(test["date"])),
          "{}/{}/".format(item["path"], p["slug"]), item["path"] + "-" + p["slug"], body,
          {"page": "product", "path": item["path"], "key": p["slug"], "name": p["name"], "week": weeks[-1], "label": item["label"], "root": "../../"}, "../../", "product")


def ask_box():
    return ('<section class="mine"><h2>내가 받은 AI 답도 맞춰보기</h2><label class="find"><span>AI 답을 통째로 붙여넣거나, 제품 이름을 넣어보세요</span>'
            '<textarea id="f" rows="3" autocomplete="off" spellcheck="false"></textarea></label>'
            '<p class="safe">붙여넣은 글은 어디에도 보내지 않아요.</p><div id="out" aria-live="polite"></div></section>')


def funnel(item):
    """첫 주에 나온 이름, 그중 모든 주에 나온 이름, 그중 시험 결과도 있는 이름"""
    week = item["weeks"][item["w"][0]]
    first = [r for r in item["rows"] if r["weeks"][0] and (r["key"] in week["same"] if r["kind"] == "same" else r["key"] in week["names"])]
    named = {key_of(r["name"]) for r in first if r["kind"] == "same"}
    first = [r for r in first if r["kind"] == "same" or r["key"] not in named]
    first.sort(key=lambda r: (-(week["same"] if r["kind"] == "same" else week["names"])[r["key"]], r["name"]))
    keep = [r for r in first if all(r["weeks"])]
    return first, keep, [r for r in keep if r["kind"] == "same"]


def pack(item):
    """화면에서 이름을 맞출 때 쓰는 자료. 나누는 규칙은 names.py 와 같다"""
    test = item["t"]
    return {"path": item["path"], "label": item["label"], "kind": test["kind"], "week": item["w"][-1], "nw": len(item["w"]), "ws": item["w"],
            "test": {k: test[k] for k in ("title", "date", "url", "look")},
            "first": [r["key"] for r in funnel(item)[0]],
            "p": [[p["brand"], p["name"], p["slug"], p["match"], p["exclude"], p["brand_match"]] for p in test["products"]],
            "r": [[r["key"], r["name"], r["kind"], r["of"], r["weeks"]] for r in item["rows"]]}


def others(item, root):
    return '<nav aria-label="다른 물건"><h2>다른 물건</h2>' + "".join(
        '<a class="line" href="{}{}/">{}</a>'.format(root, i["path"], esc(i["label"])) for i in ITEMS if i is not item) + "</nav>"


def home(data):
    sums = [sum(len(part) for part in parts) for parts in zip(*(funnel(i) for i in ITEMS))]
    cards = ""
    for i in ITEMS:
        n, k, s = (len(part) for part in funnel(i))
        cards += ('<a class="thing" href="{}/"><b>{}</b><span class="bar"><u style="width:{:.1f}%"></u><i style="width:{:.1f}%"></i></span><small>{}개 중 {}개가 계속 나왔고, <b>{}개는 시험 결과도 있음</b></small></a>').format(
            i["path"], esc(i["label"]), 100 * k / n, 100 * s / n, n, k, s)
    weeks = sorted({w for i in ITEMS for w in i["w"]})
    body = ('<h1>AI가 추천한 제품,<br>대신 다시<br>물어봤어요</h1><p class="lead">매주 다시 물어도 또 나오는지, 실제로 시험한 제품인지까지 확인해요. 무엇을 사려고 하세요?</p>{status}'
            '<p id="last" class="note" hidden></p><div class="things">{cards}</div>{box}'
            '<section class="count"><h2>처음 말한 이름 {n1}개,<br>다시 물어도 계속 나온 건 <mark>{n2}개</mark>,<br>시험 결과까지 있는 건 <mark>{n3}개</mark></h2><p>나머지가 나쁜 제품이라는 뜻은 아니에요. AI가 다시 말하지 않았거나, 시험한 기록을 못 찾은 거예요.</p></section>'
            '<footer><h2>어디서 온 정보인가요</h2><p><b>AI 답</b> 출처 {links}. {a} 주부터 {b} 주까지 받은 답이고, 매주 새 답으로 바뀌어요.</p>'
            '<p><b>시험</b> {agency}이 {year}년에 발표한 시험 가운데 원문을 직접 맞춰본 것만 넣었어요.</p>'
            '<p>광고나 제휴를 받지 않아요. 어떤 제품을 사라고 권하지 않아요.</p></footer>').format(
        status=status(data), box=ask_box(), cards=cards, n1=sums[0], n2=sums[1], n3=sums[2], agency=TESTS["agency"], year="~".join(sorted({i["t"]["date"][:4] for i in ITEMS})), a=day(weeks[0]), b=day(weeks[-1]),
        links=", ".join('<a href="https://www.genrank.com/ko-kr/q/{}" target="_blank" rel="noopener">GenRank.com {}</a>'.format(i["slug"], esc(i["label"])) for i in ITEMS))
    shell("AI가 추천한 제품, 대신 다시 물어보고 확인했어요 | 대신 물어봤어요",
          "AI가 추천한 제품이 다시 물어도 또 나오는지, 실제로 시험한 제품인지 대신 확인해요. 한 번 누르면 매주 받은 답과 시험표를 이어서 맞춰주고, 내가 받은 AI 답을 붙여넣어도 돼요.", "", "home", body,
          {"page": "home", "root": "", "items": [pack(i) for i in ITEMS]}, "", "home")


def main():
    global TESTS, ITEMS
    with open(os.path.join(ROOT, "data", "tests.json"), encoding="utf-8") as f:
        TESTS = json.load(f)
    with open(os.path.join(ROOT, "data", "weeks.json"), encoding="utf-8") as f:
        data = json.load(f)
    ITEMS = [i for i in data["items"] if i["path"] in TESTS["items"]]
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    if os.path.isdir(os.path.join(ROOT, "og")):
        shutil.copytree(os.path.join(ROOT, "og"), os.path.join(OUT, "og"))
    for name in ("style.css", "app.js"):
        shutil.copy(os.path.join(HERE, name), OUT)
    for item in ITEMS:
        # 답의 문장으로 확인한 주만 씁니다. 확인하지 못한 주로 "안 나왔다"고 말하지 않습니다
        item["weeks"] = {w: v for w, v in item["weeks"].items() if "seen" in v}
        item["t"], item["w"] = TESTS["items"][item["path"]], sorted(item["weeks"])
        item["rows"] = sort_names(item, item["t"])
    home(data)
    for item in ITEMS:
        item_page(item, data)
        for p in item["t"]["products"]:
            product_page(item, p, data)
    with open(os.path.join(HERE, "missing.html"), encoding="utf-8") as f:
        write("404.html", f.read())
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        "<url><loc>{}{}</loc><lastmod>{}</lastmod></url>\n".format(SITE, u, data["updated"]) for u in URLS) + "</urlset>\n")
    for item in ITEMS:
        n = {k: sum(r["n"] for r in item["rows"] if r["kind"] == k) for k in SAY}
        print("{}: 이름 {}번, 확인 {}번, 상표만 {}번, 없음 {}번".format(item["label"], sum(n.values()), n["same"], n["brand"], n["none"]))
    print("쪽 {}개를 만들었어요".format(len(URLS)))


URLS, ITEMS, TESTS = [], [], {}
with open(os.path.join(HERE, "page.html"), encoding="utf-8") as _f:
    PAGE = _f.read()

if __name__ == "__main__":
    main()
