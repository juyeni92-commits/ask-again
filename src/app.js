/* 이름 찾기, 시험한 제품인지 나눠 보여주기 */
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("data").textContent), $ = function (id) { return document.getElementById(id); };
  var clean = function (s) { return s.toLowerCase().replace(/[^0-9a-z가-힣]/g, ""); };
  var josa = function (s, a, b) { var t = s.replace(/[^0-9A-Za-z가-힣]/g, ""), c = t.charCodeAt(t.length - 1) - 44032; return s + (c >= 0 && c < 11172 && c % 28 ? a : b); };
  var day = function (iso) { var d = iso.split("-"); return +d[1] + "월 " + +d[2] + "일"; };
  function node(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function link(cls, href, text) { var a = node("a", cls, text); a.href = href; if (/^https/.test(href)) { a.target = "_blank"; a.rel = "noopener"; } return a; }
  var store = { get: function () { try { return JSON.parse(localStorage.getItem("ask-again:last")); } catch (e) { return null; } },
    set: function (v) { try { localStorage.setItem("ask-again:last", JSON.stringify(v)); } catch (e) { /* 저장이 막힌 브라우저 */ } } };

  function send(button, title, text, url) {
    if (navigator.share) { navigator.share({ title: title, text: text, url: url }).catch(function () {}); return; }
    var old = button.textContent, say = function (t) { button.textContent = t; setTimeout(function () { button.textContent = old; }, 2500); };
    if (!navigator.clipboard) { window.prompt("이 주소를 보내세요", url); return; }
    navigator.clipboard.writeText(text + " " + url).then(function () { say("복사했어요. 붙여넣어 보내세요"); }, function () { window.prompt("이 주소를 보내세요", url); });
  }

  /* AI 답의 글에서 제품 이름을 찾는다. src/names.py 와 같은 규칙 */
  var ITEMS = D.items || [], NOW = D.page === "item" ? ITEMS[0] : null, STOP = "\\n,.:;|/·";
  var TAIL = /^(은|는|이|가|을|를|과|와|의|도|로|나|만|에)?(?![0-9A-Za-z가-힣])/;
  var esc = function (s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); };
  var rule = function (s, f) { try { return new RegExp(s, f); } catch (e) { return /(?!)/g; } };   // 오래된 브라우저가 모르는 규칙은 건너뛴다

  function tidy(t) {
    return t.split("### References")[0].replace(/\\/g, "").replace(/\]\([^)]*\)/g, "]").replace(/\([^()\n]{0,20}\)/g, " ")
      .replace(/[*`\[\]‘’“”'"#]/g, " ").replace(/[ \t]+/g, " ");
  }
  function each(re, text, f) { var m; re.lastIndex = 0; while ((m = re.exec(text))) { if (m[0]) f(m[0], m.index, m.index + m[0].length); else re.lastIndex++; } }
  function tested(text, item) {
    var found = [];
    item.p.forEach(function (p, i) {
      each(rule(p[3].replace(/\.\*/g, "[^" + STOP + "]{0,22}?"), "gi"), text, function (hit, a, b) {
        var rest = rule("^[^" + STOP + "]{0,14}").exec(text.slice(b)), head = text.slice(Math.max(0, a - 26), a).split(rule("[" + STOP + "]")).pop();
        if (p[4] && rule(p[4], "i").test(hit + (rest ? rest[0] : ""))) return;
        if (rule(p[5], "i").test(head + hit)) found.push([i, a, b]);
      });
    });
    return found;
  }
  function which(text) {
    var best = NOW, top = 0;
    if (!NOW) ITEMS.forEach(function (i) {
      var n = (text.match(rule(i.kind, "g")) || []).length;
      if (n > top) { top = n; best = i; }
    });
    return best;
  }
  function scan(raw, item) {
    var text = tidy(raw), got = {}, order = [], used = [];
    var free = function (a, b) { return !used.some(function (u) { return a < u[1] && b > u[0]; }); };
    var add = function (key, name, kind, of, a, b) { used.push([a, b]); if (!got[key]) { got[key] = { key: key, name: name, kind: kind, of: of, at: a }; order.push(got[key]); } };
    tested(text, item).forEach(function (f) { var p = item.p[f[0]]; add(p[2], p[1], "same", [f[0]], f[1], f[2]); });
    /* 매주 모은 이름. 긴 이름부터 찾는다 */
    item.r.filter(function (r) { return r[2] !== "same" && clean(r[1]).length > 1 && r[1] !== "요즘"; }).sort(function (a, b) { return b[1].length - a[1].length; }).forEach(function (r) {
      each(rule(tidy(r[1]).trim().split(/\s+/).map(esc).join("\\s*"), "gi"), text, function (hit, a, b) {
        if (/[0-9A-Za-z가-힣]/.test(text.charAt(a - 1)) || !TAIL.test(text.slice(b)) || !free(a, b)) return;
        add(r[0], r[1], r[2], r[3], a, b);
      });
    });
    /* 시험에 없는 상표. 여러 이름에 거듭 나온 첫 낱말만 상표로 본다 */
    var first = {};
    item.r.forEach(function (r) { var t = r[1].split(" ")[0]; if (r[2] === "none" && /^[가-힣]{2,}$/.test(t) && !/^(비건|유기농|요거트|그릭|캡슐|올인원|무가당|수제|식기세척기|세탁세제)$/.test(t)) first[t] = (first[t] || 0) + 1; });
    Object.keys(first).filter(function (t) { return first[t] > 1; }).forEach(function (t) {
      each(rule(esc(t), "gi"), text, function (hit, a, b) {
        if (free(a, b) && !/[0-9A-Za-z가-힣]/.test(text.charAt(a - 1)) && TAIL.test(text.slice(b)) && !order.some(function (x) { return x.name.indexOf(t) === 0; })) add("none:" + t, t, "none", [], a, b);
      });
    });
    /* 상표는 시험표에 있지만 처음 보는 이름 */
    item.p.forEach(function (p) {
      each(rule(p[5], "gi"), text, function (hit, a, b) {
        if (!free(a, b) || /[가-힣A-Za-z]/.test(text.charAt(a - 1)) || (hit === "요즘" && !/^ ?(그릭|요거트|플레인)/.test(text.slice(b)))) return;
        var of = []; item.p.forEach(function (q, n) { if (q[0] === p[0]) of.push(n); });
        add("brand:" + p[0], p[0], "brand", of, a, b);
      });
    });
    /* 자세한 이름이 나왔으면 상표만 적힌 것은 뺀다 */
    return order.filter(function (x) {
      var bare = x.kind === "brand" && item.p.some(function (p) { return clean(p[0]) === clean(x.name); });
      return !bare || !order.some(function (y) { return y !== x && y.kind !== "none" && y.of.some(function (i) { return x.of.indexOf(i) >= 0; }); });
    }).sort(function (a, b) { return a.at - b.at; });
  }
  window.askAgain = { scan: scan, tested: function (t, i) { return tested(tidy(t), i); }, items: ITEMS };

  var home = function (item) { return D.page === "home" ? item.path + "/" : ""; };
  function rows(list, item) {
    var ul = node("ul", "tested");
    list.forEach(function (x) {
      var p = item.p[x.of[0]], li = node("li"), a = link("", home(item) + p[2] + "/");
var seen = item.r.filter(function (r) { return r[0] === p[2]; })[0], n = seen ? seen[4].filter(Boolean).length : 0;
      a.appendChild(node("b", "", p[1])); a.appendChild(node("small", "", n ? "AI가 " + item.nw + "주 중 " + n + "주에 말했어요" : "최근 " + item.nw + "주 동안 AI는 말하지 않았어요"));
      li.appendChild(a); ul.appendChild(li);
    });
    return ul;
  }

  /* 이름을 늘어놓고, 한 번 누르면 시험 결과가 있는 이름과 아직 모르는 이름으로 갈라진다.
     모르는 이름은 떨어뜨리거나 지우지 않는다. 시험을 안 한 것이지, 시험에서 떨어진 것이 아니기 때문이다 */
  function board(box, list, item, note) {
    var ul = node("ul", "tags"), go = node("button", "go", "시험표와 한 번에 맞춰보기"), calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    box.textContent = "";
    list.forEach(function (x) { ul.appendChild(node("li", "", x.name)); });
    go.type = "button"; box.appendChild(ul); box.appendChild(go);
    go.onclick = function () {
      go.disabled = true;
      var tags = [].slice.call(ul.children), step = calm ? 0 : 90;
      tags.forEach(function (li, i) {
        setTimeout(function () {
          li.className = list[i].kind === "same" ? "yes" : "ask";
          if (!calm && li.animate) li.animate([{ transform: "rotateX(90deg)" }, { transform: "rotateX(0) scale(1.05)", offset: .7 }, { transform: "none" }], { duration: 260 });
        }, i * step);
      });
      /* 시험 결과가 있는 이름을 위로 모은다 */
      setTimeout(function () {
        var before = tags.map(function (li) { return li.getBoundingClientRect(); });
        tags.slice().sort(function (p, q) { return (q.className === "yes") - (p.className === "yes") || tags.indexOf(p) - tags.indexOf(q); }).forEach(function (li) { ul.appendChild(li); });
        if (!calm) tags.forEach(function (li, i) {
          var r = li.getBoundingClientRect();
          if (li.animate) li.animate([{ transform: "translate(" + (before[i].left - r.left) + "px," + (before[i].top - r.top) + "px)" }, { transform: "none" }], { duration: 520, easing: "cubic-bezier(.4,0,.2,1)" });
        });
      }, calm ? 0 : tags.length * step + 300);
      setTimeout(function () { result(box, list, item, note); }, calm ? 0 : tags.length * step + 1050);
    };
    return go;
  }
  function result(box, list, item, note) {
    var is = function (k) { return list.filter(function (x) { return x.kind === k; }); }, same = is("same"), ask = list.length - same.length;
    box.textContent = "";
    if (same.length) {
      box.appendChild(node("h2", "left", list.length === 1 ? "시험 결과가 있어요" : same.length + "개는 시험 결과가 있어요"));
      box.appendChild(node("p", "lead", item.test.date.slice(0, 4) + "년 " + day(item.test.date) + "에 발표한 시험이에요. 결과가 있다는 뜻이고, 더 좋다는 뜻은 아니에요."));
      box.appendChild(rows(same, item));
    }
    if (ask) {
      var part = node("div", "ask");
      part.appendChild(node("h2", "left", (list.length === 1 ? "" : same.length ? ask + "개는 " : ask + "개 모두 ") + "아직 몰라요"));
      part.appendChild(node("p", "lead", "시험에서 떨어진 게 아니라, 시험한 기록을 못 찾은 거예요. 시험한 제품보다 더 좋을 수도 있어요."));
      [["brand", "상표만 같거나, 어떤 제품인지 알 수 없어요"], ["none", "이번 시험에 들어가지 않은 상표예요"]].forEach(function (k) {
        var l = is(k[0]); if (!l.length) return;
        part.appendChild(node("h3", "", k[1])); var ul = node("ul", "tags"); l.forEach(function (x) { ul.appendChild(node("li", "ask", x.name)); }); part.appendChild(ul);
      });
      part.appendChild(node("p", "note", "살 때 볼 것: " + item.test.look + ". 시험한 제품의 원문과 견줘보세요."));
      box.appendChild(part);
    }
    /* 시험은 했지만 이 이름들에 없던 제품. 위의 수와 더하면 시험한 제품 수가 된다 */
    var rest = item.p.filter(function (p, i) { return !same.some(function (x) { return x.of[0] === i; }); });
    if (rest.length && list.length > 1) {
      var more = node("p", "rest"); more.appendChild(node("b", "", "시험한 제품은 모두 " + item.p.length + "개예요. " + (same.length ? "나머지 " : "") + rest.length + "개는 위 이름 " + list.length + "개에 없었어요."));
      rest.forEach(function (p, i) { if (i) more.appendChild(document.createTextNode(", ")); more.appendChild(link("", home(item) + p[2] + "/", p[1])); });
      box.appendChild(more);
    }
    if (note) box.appendChild(node("p", "note", note));
    box.appendChild(link("go", item.test.url, "시험 결과 원문 보기"));
  }

  function answer(text, item) {
    var out = $("out"), found = scan(text, item), note = "";
    out.textContent = "";
    if (!found.length) { out.appendChild(node("p", "note", "아는 " + item.label + " 이름을 찾지 못했어요. 제품 이름이 들어 있는 부분을 붙여넣어 주세요.")); return; }
    if (/소비자원|비교공감|소비자24/.test(text)) {
      if (item.path === "laundry-capsule" && /159\s*원/.test(text)) note = "이 답에 나온 159원은 2019년에 발표한 시험의 값과 같아요. 지금은 2026년 시험 결과가 있어요.";
      else if (!/20\d\d/.test(text)) note = "이 답은 소비자원 시험을 말했지만, 언제 한 시험인지 안 적혀 있어요.";
    }
    var box = node("div", "board"); out.appendChild(node("p", "lead", "찾은 이름 " + found.length + "개예요. 처음 보는 상표는 못 찾았을 수 있어요.")); out.appendChild(box);
    board(box, found, item, note).click();
  }
  function names(q) {
    var list = [], where = null;
    ITEMS.forEach(function (i) {
      if (where) return;
      var seen = {};
      i.p.forEach(function (p, k) { if (clean(p[1]).indexOf(q) >= 0) { seen[p[2]] = 1; list.push({ kind: "same", of: [k], name: p[1] }); } });
      i.r.forEach(function (r) { if (r[2] !== "same" && list.length < 30 && clean(r[1]).indexOf(q) >= 0) list.push({ kind: r[2], of: r[3], name: r[1] }); });
      if (list.length) where = i;
    });
    if (!where) return false;
    var box = node("div", "board"); $("out").appendChild(box); result(box, list, where); return true;
  }

  if ($("f")) $("f").addEventListener("input", function () {
    var text = this.value, q = clean(text), item, out = $("out");
    out.textContent = ""; if (!q) return;
    if (text.length <= 40 && text.indexOf("\n") < 0 && names(q)) return;
    if (q.length < 2) return;
    item = which(text);
    if (item) { answer(text, item); return; }
    out.appendChild(node("p", "note", "어떤 물건인가요? 지금은 이 " + ITEMS.length + "가지만 맞춰볼 수 있어요."));
    ITEMS.forEach(function (i) { var b = node("button", "line", i.label); b.type = "button"; b.onclick = function () { answer(text, i); }; out.appendChild(b); });
  });

  if (D.page === "home") {
    var last = store.get(), item = last && last.kind === "same" && ITEMS.filter(function (i) { return i.path === last.path; })[0];
    if (item) {
      var now = item.r.filter(function (r) { return r[0] === last.key; })[0], p = $("last");
      p.appendChild(document.createTextNode("지난번에 본 "));
      p.appendChild(link("", item.path + "/" + last.key + "/", last.name));
      p.appendChild(document.createTextNode(item.week > last.week ? ". 그 뒤 새로 받은 " + day(item.week) + " 주 답에는 " + (now && now[4][now[4].length - 1] ? "또 나왔어요." : "안 나왔어요.")
        : ". 다음 새 답이 오면 또 나왔는지 여기서 알려줄게요."));
      p.hidden = false;
    }
  }

  if (D.page === "product") {
    store.set({ path: D.path, key: D.key, name: D.name, kind: "same", week: D.week });
    $("send").onclick = function () { send(this, D.name, D.name + ", 시험한 제품인지 찾아봤어요.", location.href.split("#")[0]); };
  }

  if (D.page !== "item") return;
  D = NOW;
  board($("board"), D.top.map(function (k) { var r = D.r.filter(function (x) { return x[0] === k; })[0]; return { key: r[0], name: r[1], kind: r[2], of: r[3] }; }), D);
})();
