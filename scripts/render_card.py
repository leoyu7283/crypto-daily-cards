#!/usr/bin/env python3
"""定案版 4:5（1080×1350）白底三欄式科技風圖卡渲染器。

用法：
  /workspace/brief-cards/.venv/bin/python /workspace/brief-cards/render_card.py data.json [--out out.png] [--html out.html]

JSON 欄位：
  pill        左上膠囊文字（預設 "CRYPTO INSIGHT"）
  date        右上日期，如 "2026.12.23"
  tag         右上小標籤，如 "機構・以太幣"
  title       兩行標題，list[str]；可用 [[blue]]…[[/blue]] 標科技藍、[[focus]]…[[/focus]] 標暖橘紅
  subtitle    副標題一句
  section     三欄上方小標（預設 ["KEY FACTS", "關鍵事實"]）
  cards       三欄 list，每欄 {"label": str, "value": str 或 list[str]（多行）, "tone": "blue"|"ink"|"focus", "note": str 或 list[str]}
              tone 預設 "ink"；"focus"（#EA580C）全張最多一欄
  opinion     觀點文字，str 或 list[str]（每項一行，建議手動斷行避免破詞）；同樣支援 [[blue]] / [[focus]] / [[b]]
  opinion_label 預設 "主編筆記"
  opinion_size  觀點內文字級 px（整數，22–38，預設 34）；行高比例：32–38px 用 1.65、27–31px 用 1.58、22–26px 用 1.52
  brand / handle  預設 "Leo Yu｜創作者經濟 IMO" / "@imo_weekly"
  out         輸出 PNG 路徑（可被 --out 覆蓋）

定案規格（2026-12-23 Leo 確認）：
  第一版白底三欄式（light.html）：#F6F8FC 細網格底、白色圓角三欄卡；
  頁尾純文字署名、無左下角小方塊；單一科技藍 #2563EB（不用青綠 #0891B2）；
  可選第三強調色暖橘紅 #EA580C，只給唯一最重要的關鍵字。
"""
import argparse, html, json, os, sys, tempfile

FONT = "/workspace/brief-cards/fonts/NotoSansTC-VF.ttf"

CSS = r"""
@font-face{font-family:'NTC';src:url('file://__FONT__');font-weight:100 900;}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{font-family:'Inter','NTC','Noto Sans CJK TC',sans-serif;color:#0F172A;background:#F6F8FC;position:relative;}
.grid{position:absolute;inset:0;
 background-image:linear-gradient(rgba(15,23,42,0.055) 1px,transparent 1px),linear-gradient(90deg,rgba(15,23,42,0.055) 1px,transparent 1px);
 background-size:45px 45px;}
.wrap{position:relative;height:100%;padding:72px 76px 60px;display:flex;flex-direction:column}
.top{display:flex;justify-content:space-between;align-items:center}
.pill{display:inline-flex;align-items:center;gap:12px;padding:12px 22px;border-radius:999px;
 background:#EFF4FF;border:1.5px solid #DBE6FE;color:#1D4ED8;
 font-family:'JetBrains Mono','NTC',monospace;font-weight:600;font-size:22px;letter-spacing:.12em}
.dot{width:10px;height:10px;border-radius:50%;background:#2563EB;box-shadow:0 0 0 4px rgba(37,99,235,.15)}
.meta{display:flex;align-items:center;gap:16px}
.date{font-family:'JetBrains Mono',monospace;font-weight:500;font-size:24px;color:#475569;letter-spacing:.06em}
.tag{padding:8px 16px;border-radius:8px;background:#F1F5F9;color:#334155;font-size:22px;font-weight:600;letter-spacing:.04em}
h1{margin-top:60px;font-size:70px;font-weight:800;line-height:1.22;letter-spacing:-.01em}
h1 .tline{display:block;white-space:nowrap}
.blue{color:#2563EB}
.focus{color:#EA580C}
.sub{margin-top:26px;font-size:32px;font-weight:500;color:#475569;height:48px;line-height:48px;white-space:nowrap}
.sec{margin-top:66px}
.seclabel{display:flex;align-items:center;gap:16px;font-family:'JetBrains Mono','NTC',monospace;font-size:20px;font-weight:600;letter-spacing:.16em;color:#475569}
.seclabel .ln{flex:1;height:1px;background:#E2E8F0}
.cards{margin-top:22px;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
.card{background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:20px;padding:28px 22px 28px;
 box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 24px -12px rgba(15,23,42,.10);
 display:flex;flex-direction:column;justify-content:flex-start;min-height:290px}
.clabel{align-self:flex-start;font-size:22px;font-weight:600;color:#475569;padding:6px 12px;border-radius:8px;background:#F1F5F9;letter-spacing:.04em}
.big{margin-top:18px;font-size:54px;font-weight:800;line-height:1.15;letter-spacing:-.01em;color:#0F172A}
.big.blue{color:#2563EB}
.big.focus{color:#EA580C}
.big .ln2{display:block;white-space:nowrap}
/* 三欄固定由上往下排：大數字佔固定高度（= 54px × 1.15）並以底線對齊，
   小註固定從同一條上緣往下長，行數 1–3 行都不影響標籤、大數字位置 */
.big{height:62px;display:flex;flex-direction:column;justify-content:flex-end}
.big.multi{height:auto;min-height:62px}
.note{margin-top:12px;font-size:22px;font-weight:500;color:#475569;line-height:1.45;letter-spacing:-.01em}
.note .nline{display:block;white-space:nowrap;height:31.9px;line-height:31.9px}
.op{margin-top:44px;background:#FFFFFF;border:1.5px solid #E2E8F0;border-radius:22px;
 box-shadow:0 1px 2px rgba(15,23,42,.04), 0 8px 24px -12px rgba(15,23,42,.10);
 position:relative;overflow:hidden;padding:40px 44px 44px 48px;flex-shrink:0}
.op::before{content:"";position:absolute;left:0;top:0;bottom:0;width:7px;background:#2563EB}
.oplabel{display:flex;align-items:center;gap:14px}
.oplabel .en{font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:700;letter-spacing:.18em;color:#2563EB}
.oplabel .zh{font-size:26px;font-weight:700;color:#0F172A}
.optext{margin-top:20px;font-size:34px;font-weight:400;color:#334155;line-height:1.65;letter-spacing:.005em}
.optext b{font-weight:700;color:#0F172A}
.optext .blue,.optext .focus{font-weight:700}
.spacer{flex:1;min-height:28px}
.foot{border-top:1.5px solid #E2E8F0;padding-top:28px;display:flex;justify-content:space-between;align-items:center}
.brand{font-size:26px;font-weight:700}
.handle{font-family:'JetBrains Mono',monospace;font-size:24px;font-weight:500;color:#475569;letter-spacing:.02em}
""".replace("__FONT__", FONT)


def rich(text: str) -> str:
    """Escape HTML then expand inline markers.

    支援 **文字**（粗體）、[藍]文字[/藍]、[橘]文字[/橘]，並相容舊寫法 [[b]] / [[blue]] / [[focus]]。
    """
    import re
    s = html.escape(str(text), quote=False)
    for tag, op, cl in (("blue", '<span class="blue">', "</span>"),
                        ("focus", '<span class="focus">', "</span>"),
                        ("b", "<b>", "</b>")):
        s = s.replace(f"[[{tag}]]", op).replace(f"[[/{tag}]]", cl)
    s = re.sub(r"\[藍\](.+?)\[/藍\]", r'<span class="blue">\1</span>', s)
    s = re.sub(r"\[橘\](.+?)\[/橘\]", r'<span class="focus">\1</span>', s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return s


def lines(v) -> list:
    if v is None:
        return []
    return [str(x) for x in v] if isinstance(v, (list, tuple)) else [str(v)]


def build_html(d: dict) -> str:
    cards = d.get("cards", [])
    if len(cards) != 3:
        raise SystemExit(f"cards 必須剛好 3 欄，目前 {len(cards)} 欄")
    focus_n = sum(1 for c in cards if c.get("tone") == "focus")
    focus_n += json.dumps(d, ensure_ascii=False).count("[[focus]]")
    if focus_n > 1:
        print(f"[warn] 暖橘紅強調出現 {focus_n} 次，定案規格建議全張只用一次", file=sys.stderr)

    title = "".join(f'<span class="tline">{rich(t)}</span>' for t in lines(d.get("title")))
    sec = d.get("section", ["KEY FACTS", "關鍵事實"])
    cards_html = []
    for c in cards:
        tone = c.get("tone", "ink")
        tone_cls = tone if tone in ("blue", "focus") else ""
        val = "".join(f'<span class="ln2">{rich(v)}</span>' for v in lines(c.get("value")))
        note = "".join(f'<span class="nline">{rich(n)}</span>' for n in lines(c.get("note")))
        size = c.get("size")
        style = f' style="font-size:{int(size)}px"' if size else ""
        cards_html.append(
            f'<div class="card"><div class="clabel">{rich(c.get("label",""))}</div>'
            f'<div class="big {tone_cls}{' multi' if len(lines(c.get('value'))) > 1 else ''}"{style}>{val}</div><div class="note">{note}</div></div>')
    op = "<br>".join(rich(o) for o in lines(d.get("opinion")))
    op_style = ""
    if d.get("opinion_size") is not None:
        try:
            osz = int(round(float(d.get("opinion_size"))))
        except (TypeError, ValueError):
            osz = 34
        osz = min(38, max(22, osz))
        olh = 1.65 if osz >= 32 else 1.58 if osz >= 27 else 1.52
        op_style = f' style="font-size:{osz}px;line-height:{olh}"'
        if osz != 34:
            print(f"[info] 觀點字級 {osz}px（行高 {olh}）", file=sys.stderr)
    tag = f'<span class="tag">{rich(d["tag"])}</span>' if d.get("tag") else ""
    return f"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<div class="grid"></div>
<div class="wrap">
  <div class="top">
    <div class="pill"><span class="dot"></span>{rich(d.get("pill", "CRYPTO INSIGHT"))}</div>
    <div class="meta"><span class="date">{rich(d.get("date", ""))}</span>{tag}</div>
  </div>
  <h1>{title}</h1>
  <div class="sub">{rich(d.get("subtitle", ""))}</div>
  <div class="sec">
    <div class="seclabel">{"".join(f"<span>{rich(x)}</span>" for x in sec)}<span class="ln"></span></div>
    <div class="cards">{"".join(cards_html)}</div>
  </div>
  <div class="op">
    <div class="oplabel"><span class="en">LEO'S NOTE</span><span class="zh">{rich(d.get("opinion_label", "主編筆記"))}</span></div>
    <div class="optext"{op_style}>{op}</div>
  </div>
  <div class="spacer"></div>
  <div class="foot">
    <div class="brand">{rich(d.get("brand", "Leo Yu｜創作者經濟 IMO"))}</div>
    <div class="handle">{rich(d.get("handle", "@imo_weekly"))}</div>
  </div>
</div>
</body></html>"""


def render(html_path: str, png_path: str) -> dict:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        pg.goto("file://" + os.path.abspath(html_path))
        pg.evaluate("document.fonts.ready")
        pg.evaluate("""() => {
          for (const e of document.querySelectorAll('h1 .tline')) {
            let size = parseFloat(getComputedStyle(e).fontSize);
            while (size > 36 && e.scrollWidth > e.clientWidth + 1) { size -= 1; e.style.fontSize = size + 'px'; }
          }
          const sub = document.querySelector('.sub');
          if (sub) {
            let size = 32;
            sub.style.fontSize = size + 'px';
            while (size > 16 && sub.scrollWidth > sub.clientWidth + 1) { size -= 1; sub.style.fontSize = size + 'px'; }
          }
          for (const e of document.querySelectorAll('.note .nline')) {
            let size = 22;
            e.style.fontSize = size + 'px';
            while (size > 14 && e.scrollWidth > e.clientWidth + 1) { size -= 1; e.style.fontSize = size + 'px'; }
          }
          for (const e of document.querySelectorAll('.big')) {
            let size = parseFloat(getComputedStyle(e).fontSize);
            const over = () => [...e.querySelectorAll('.ln2')].some(x => x.scrollWidth > e.clientWidth + 1);
            while (size > 28 && over()) { size -= 1; e.style.fontSize = size + 'px'; }
          }
        }""")
        pg.wait_for_timeout(400)
        pg.screenshot(path=png_path)
        info = pg.evaluate("""() => {
          const q = s => document.querySelector(s).getBoundingClientRect();
          const warns = [];
          for (const h of document.querySelectorAll('h1')) {
            const lines = h.querySelectorAll('.tline');
            const lh = parseFloat(getComputedStyle(h).lineHeight);
            if (h.getBoundingClientRect().height > lh * Math.max(lines.length, 1) + 4) warns.push('標題有非預期換行');
            for (const e of lines) {
              if (e.scrollWidth > e.clientWidth + 1) warns.push('文字溢出: ' + e.textContent);
            }
          }
          for (const e of document.querySelectorAll('.big .ln2, .note .nline, .sub')) {
            if (e.scrollWidth > e.clientWidth + 1) warns.push('文字溢出: ' + e.textContent);
          }
          const op = document.querySelector('.optext');
          const lh = parseFloat(getComputedStyle(op).lineHeight);
          const n = op.innerHTML.split('<br>').length;
          if (op.getBoundingClientRect().height > lh * n + 4) warns.push('觀點文字有非預期換行');
          for (const e of document.querySelectorAll('.op, .card, .sec')) {
            if (e.scrollHeight > e.clientHeight + 1) warns.push('區塊內容被壓縮或裁切: ' + e.className);
          }
          return {opBottom: q('.op').bottom, footTop: q('.foot').top, warns};
        }""")
        b.close()
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out")
    ap.add_argument("--html")
    a = ap.parse_args()
    d = json.load(open(a.data, encoding="utf-8"))
    out = a.out or d.get("out") or os.path.splitext(a.data)[0] + ".png"
    html_path = a.html or os.path.splitext(out)[0] + ".html"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(html_path, "w", encoding="utf-8").write(build_html(d))
    info = render(html_path, out)
    from PIL import Image
    size = Image.open(out).size
    gap = info["footTop"] - info["opBottom"]
    if gap < 16:
        info["warns"].append(f"觀點框與頁尾間距過近 ({gap:.0f}px)")
    print(json.dumps({"png": out, "html": html_path, "size": size, "gap_op_foot": round(gap), "warns": info["warns"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
