# -*- coding: utf-8 -*-
"""
AI 답의 문장에서 시험한 제품을 찾고, 나머지 이름을 나눕니다. 애매하면 시험한 제품으로 치지 않습니다.

  same   답에 시험한 제품의 이름이 나옴
  brand  상표는 시험표에 있지만 다른 제품이거나, 어떤 제품인지 알 수 없음
  none   이번 시험에 없는 상표

GenRank가 정리한 이름(entities)은 비슷한 제품이 하나로 묶이기도 해서, 시험한 제품인지는 답의 문장으로만 정합니다.
src/app.js 의 tidy, tested 도 같은 규칙입니다.
"""
import re

STOP = r"\n,.:;|/·"


def tidy(text):
    """괄호 안의 말, 주소, 꾸밈 기호를 지웁니다."""
    text = re.split(r"### References", text)[0].replace("\\", "")
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"\([^()\n]{0,20}\)", " ", text)
    text = re.sub(r"[*`\[\]‘’“”'\"#]", " ", text)
    return re.sub(r"[ \t]+", " ", text)


def tested(text, products):
    """tidy를 거친 글에서 시험한 제품을 찾습니다. [(제품 번호, 시작, 끝)]"""
    found = []
    for i, p in enumerate(products):
        for m in re.finditer(p["match"].replace(".*", "[^" + STOP + "]{0,22}?"), text, re.I):
            rest = re.match("[^" + STOP + "]{0,14}", text[m.end():]).group(0)
            if p["exclude"] and re.search(p["exclude"], m.group(0) + rest, re.I):
                continue
            head = re.split("[" + STOP + "]", text[max(0, m.start() - 26):m.start()])[-1]
            if re.search(p["brand_match"], head + m.group(0), re.I):
                found.append((i, m.start(), m.end()))
    return found


def brand_of(name, products):
    return [i for i, p in enumerate(products) if re.search(p["brand_match"], name, re.I)]


def key_of(name):
    """띄어쓰기와 기호만 다른 이름을 같은 이름으로 봅니다."""
    return re.sub(r"[\s\W]", "", name).lower()


def sort_answer(text, entities, products, not_product, not_item):
    """답 하나를 나눕니다. (시험한 제품 slug 모음, {이름 열쇠: 이름})"""
    text = tidy(text)
    hit = {i for i, _, _ in tested(text, products)}
    flat, rest = key_of(text), {}
    for name in entities:
        if not name or not key_of(name) or name in not_product or re.search(not_item, name):
            continue
        brand = brand_of(name, products)
        if brand and hit & set(brand) and key_of(name) not in flat:
            continue                      # 같은 제품을 GenRank가 다른 이름으로 정리한 것
        if brand and any(re.search(products[i]["match"], name, re.I) for i in brand):
            if hit & set(brand):
                continue                  # 이미 시험한 제품으로 셈
            name = products[brand[0]]["brand"]   # 답의 문장에는 상표만 있음
        rest[key_of(name)] = name
    return {products[i]["slug"] for i in hit}, rest


def seen_in(names, texts):
    """이름들 가운데 답의 문장에 실제로 나온 것을 고릅니다. names 는 {이름 열쇠: 이름}.

    GenRank가 정리한 이름 목록에는 빠지는 이름이 있어서, "안 나왔다"는 말은 문장을 직접 보고 정합니다.
    "퍼실"은 "퍼실 디스크"로만 나와도 나온 것입니다.
    """
    seen = set()
    for text in texts:
        flat, starts = "", set()
        for word in re.findall(r"\w+", text.replace("_", " ").lower()):
            starts.add(len(flat))
            flat += word
        for key in names:
            at = flat.find(key)
            while at >= 0 and at not in starts:
                at = flat.find(key, at + 1)
            if at >= 0:
                seen.add(key)
    return seen


def sort_names(item, test):
    """저장해 둔 주별 결과를 이름마다 모읍니다."""
    weeks, rows, products = sorted(item["weeks"]), {}, test["products"]
    slot = {p["slug"]: i for i, p in enumerate(products)}
    for w, week in enumerate(weeks):
        saved = item["weeks"][week]
        for slug, n in saved["same"].items():
            row = rows.setdefault("same:" + slug, {"key": slug, "name": products[slot[slug]]["name"], "kind": "same", "of": [slot[slug]], "n": 0, "weeks": [0] * len(weeks)})
            row["n"] += n
            row["weeks"][w] = 1
        for key, n in saved["names"].items():
            of = brand_of(item["names"][key], products)
            row = rows.setdefault(key, {"key": key, "name": item["names"][key], "kind": "brand" if of else "none", "of": of, "n": 0, "weeks": [0] * len(weeks)})
            row["n"] += n
            row["weeks"][w] = 1
    # 답의 문장에 나온 이름은, GenRank의 이름 목록에 없던 주에도 나온 것입니다
    for w, week in enumerate(weeks):
        for key in item["weeks"][week].get("seen", []):
            if key in rows:
                rows[key]["weeks"][w] = 1
    return sorted(rows.values(), key=lambda r: (-r["n"], r["name"]))
