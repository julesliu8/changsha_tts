import csv
import json
import mimetypes
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
CSV_FILE = ROOT / "results" / "verified_lexicon.csv"
PORT = 8080

HEADWORD_RE = re.compile(r"^[①②③④⑤⑥⑦⑧⑨⑩\s]*([\u3400-\u9fff\U00020000-\U0003134f]+)")
CHINESE_RE = re.compile(r"[\u3400-\u9fff\U00020000-\U0003134f]")


def split_entry(text):
    text = (text or "").strip()
    match = HEADWORD_RE.match(text)
    headword = match.group(1) if match else ""
    rest = text[match.end():].strip() if match else text
    definition_at = CHINESE_RE.search(rest)
    if definition_at:
        ipa = rest[:definition_at.start()].strip()
        definition = rest[definition_at.start():].strip()
    else:
        ipa, definition = rest, ""
    return headword, ipa, definition


def entry_fields(item):
    fields = item.get("entry_fields") or {}
    parsed = split_entry(item.get("corrected_text") or item.get("text") or "")
    return (
        fields.get("headword", parsed[0]),
        fields.get("ipa", parsed[1]),
        fields.get("definition", parsed[2]),
    )


def compose_entry(headword, ipa, definition):
    return " ".join(value for value in (headword, ipa, definition) if value).strip()


def crop_order(item):
    match = re.search(r"(\d+)(?=\.[^.]+$)", str(item.get("crop_path", "")))
    return int(match.group(1)) if match else 10**9


def write_csv(items):
    CSV_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CSV_FILE, "w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["词条", "ipa", "释义"])
        for item in items:
            if item.get("final_verified"):
                writer.writerow(entry_fields(item))


def load_items():
    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        items = [item for item in json.load(f) if 1 <= int(item.get("page", 0)) <= 30]
    items.sort(key=lambda item: (int(item.get("page", 0)), crop_order(item)))
    for item in items:
        headword, ipa, definition = entry_fields(item)
        item.setdefault("final_verified", False)
        item.setdefault("final_skipped", False)
        item["entry_fields"] = {
            "headword": headword,
            "ipa": ipa,
            "definition": definition,
        }
    return items


def save_items(items):
    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    write_csv(items)


HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>长沙 OCR 校对</title>
<style>
body { margin: 0; font-family: "Microsoft YaHei", Arial, sans-serif; background: #f6f7f8; color: #202124; }
header { position: sticky; top: 0; background: #fff; border-bottom: 1px solid #ddd; padding: 12px 18px; z-index: 3; }
.stats { color: #5f6368; font-size: 14px; margin-top: 4px; }
main { max-width: 1240px; margin: 18px auto; padding: 0 16px 40px; display: grid; grid-template-columns: minmax(0, 1fr) 300px; gap: 16px; }
.toolbar { display: flex; gap: 8px; align-items: center; margin-bottom: 12px; flex-wrap: wrap; }
select, button, textarea { font: inherit; }
select, button { border: 1px solid #c7c7c7; background: #fff; border-radius: 6px; padding: 7px 10px; }
button { cursor: pointer; }
button.primary { background: #1769aa; color: #fff; border-color: #1769aa; }
.item { background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 14px; margin-bottom: 12px; }
.item.done { border-color: #56a663; background: #f3fbf4; }
.item.skipped { border-color: #aaa; background: #f1f1f1; opacity: .78; }
.meta { display: flex; justify-content: space-between; gap: 10px; color: #5f6368; font-size: 13px; margin-bottom: 10px; }
img { display: block; max-width: 100%; max-height: 120px; border: 1px solid #e0e0e0; background: #fff; margin-bottom: 10px; }
textarea { width: 100%; min-height: 58px; resize: vertical; padding: 9px; border: 1px solid #c7c7c7; border-radius: 6px; font-size: 18px; line-height: 1.45; box-sizing: border-box; }
textarea:focus { outline: 2px solid #8ab4f8; border-color: #1769aa; }
.actions { display: flex; gap: 8px; margin-top: 9px; }
.candidates { margin: 8px 0; padding: 8px; background: #f7f9fc; border: 1px solid #e1e6ee; border-radius: 6px; }
.candidate-title { font-size: 12px; color: #5f6368; margin-bottom: 5px; }
.candidate { margin: 2px; padding: 4px 7px; border-color: #aab7c8; color: #24445f; }
.priority-row { display: flex; gap: 5px; flex-wrap: wrap; margin: 0 0 9px; }
.priority-badge { display: inline-block; padding: 3px 6px; border-radius: 4px; background: #fff0e5; border: 1px solid #f2994a; color: #7a3500; font-size: 12px; }
.priority-score { background: #b3261e; border-color: #b3261e; color: #fff; font-weight: 700; }
.status-missing { color: #b3261e; }
.status-multiple { color: #9a6700; }
.empty { padding: 32px; text-align: center; color: #5f6368; }
.panel { position: sticky; top: 74px; align-self: start; background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 12px; }
.panel h2 { font-size: 15px; margin: 0 0 10px; }
.group { margin-bottom: 12px; }
.group-title { font-size: 12px; color: #5f6368; margin-bottom: 5px; }
.ipa { display: inline-block; min-width: 31px; margin: 2px; padding: 5px 7px; border: 1px solid #d0d0d0; border-radius: 5px; background: #fff; text-align: center; font-size: 17px; line-height: 1.1; }
.ipa:hover { background: #e8f0fe; border-color: #8ab4f8; }
@media (max-width: 860px) { main { display: block; } .panel { position: static; margin-top: 16px; } }
</style>
</head>
<body>
<header>
  <strong>长沙 OCR 校对 · IPA 面板版</strong>
  <div class="stats" id="stats">加载中...</div>
</header>
<main>
  <section>
    <div class="toolbar">
      <select id="page"></select>
      <select id="filter">
        <option value="todo">未校对</option>
        <option value="priority">需要重点标注</option>
        <option value="all">全部</option>
        <option value="done">已校对</option>
        <option value="skipped">已跳过</option>
      </select>
      <button onclick="render()">刷新</button>
    </div>
    <div id="list"></div>
  </section>
  <aside class="panel">
    <h2>IPA 输入</h2>
    <div class="group">
      <div class="group-title">常用组合</div>
      <button class="ipa" onclick="insertIPA('õ')">õ</button>
      <button class="ipa" onclick="insertIPA('ɤ̃')">ɤ̃</button>
      <button class="ipa" onclick="insertIPA('iɪ̃')">iɪ̃</button>
      <button class="ipa" onclick="insertIPA('yẽ')">yẽ</button>
      <button class="ipa" onclick="insertIPA('ɛ')">ɛ</button>
      <button class="ipa" onclick="insertIPA('ãn')">ãn</button>
    </div>
    <div class="group">
      <div class="group-title">声母</div>
      <button class="ipa" onclick="insertIPA('p')">p</button>
      <button class="ipa" onclick="insertIPA('pʰ')">pʰ</button>
      <button class="ipa" onclick="insertIPA('m')">m</button>
      <button class="ipa" onclick="insertIPA('f')">f</button>
      <button class="ipa" onclick="insertIPA('t')">t</button>
      <button class="ipa" onclick="insertIPA('tʰ')">tʰ</button>
      <button class="ipa" onclick="insertIPA('n')">n</button>
      <button class="ipa" onclick="insertIPA('l')">l</button>
      <button class="ipa" onclick="insertIPA('ȵ')">ȵ</button>
      <button class="ipa" onclick="insertIPA('ɕ')">ɕ</button>
      <button class="ipa" onclick="insertIPA('tɕʰ')">tɕʰ</button>
      <button class="ipa" onclick="insertIPA('ɸ')">ɸ</button>
      <button class="ipa" onclick="insertIPA('k')">k</button>
      <button class="ipa" onclick="insertIPA('kʰ')">kʰ</button>
      <button class="ipa" onclick="insertIPA('x')">x</button>
      <button class="ipa" onclick="insertIPA('ŋ')">ŋ</button>
      <button class="ipa" onclick="insertIPA('s')">s</button>
      <button class="ipa" onclick="insertIPA('tsʰ')">tsʰ</button>
      <button class="ipa" onclick="insertIPA('z')">z</button>
      <button class="ipa" onclick="insertIPA('ʃ')">ʃ</button>
      <button class="ipa" onclick="insertIPA('tʃʰ')">tʃʰ</button>
    </div>
    <div class="group">
      <div class="group-title">单元音/特殊</div>
      <button class="ipa" onclick="insertIPA('i')">i</button>
      <button class="ipa" onclick="insertIPA('y')">y</button>
      <button class="ipa" onclick="insertIPA('ᴀ')">ᴀ</button>
      <button class="ipa" onclick="insertIPA('ɛ')">ɛ</button>
      <button class="ipa" onclick="insertIPA('u')">u</button>
      <button class="ipa" onclick="insertIPA('o')">o</button>
      <button class="ipa" onclick="insertIPA('ɑ')">ɑ</button>
      <button class="ipa" onclick="insertIPA('ə')">ə</button>
      <button class="ipa" onclick="insertIPA('ɤ')">ɤ</button>
      <button class="ipa" onclick="insertIPA('ɿ')">ɿ</button>
      <button class="ipa" onclick="insertIPA('õ')">õ</button>
      <button class="ipa" onclick="insertIPA('ɤ̃')">ɤ̃</button>
      <button class="ipa" onclick="insertIPA('̃')">̃</button>
    </div>
    <div class="group">
      <div class="group-title">韵母组合</div>
      <button class="ipa" onclick="insertIPA('iᴀ')">iᴀ</button>
      <button class="ipa" onclick="insertIPA('uᴀ')">uᴀ</button>
      <button class="ipa" onclick="insertIPA('iɛ')">iɛ</button>
      <button class="ipa" onclick="insertIPA('yɛ')">yɛ</button>
      <button class="ipa" onclick="insertIPA('iɪ̃')">iɪ̃</button>
      <button class="ipa" onclick="insertIPA('yẽ')">yẽ</button>
      <button class="ipa" onclick="insertIPA('ɛ')">ɛ</button>
      <button class="ipa" onclick="insertIPA('ãn')">ãn</button>
      <button class="ipa" onclick="insertIPA('uɤ')">uɤ</button>
      <button class="ipa" onclick="insertIPA('io')">io</button>
      <button class="ipa" onclick="insertIPA('uo')">uo</button>
      <button class="ipa" onclick="insertIPA('ai')">ai</button>
      <button class="ipa" onclick="insertIPA('iai')">iai</button>
      <button class="ipa" onclick="insertIPA('uai')">uai</button>
      <button class="ipa" onclick="insertIPA('ei')">ei</button>
      <button class="ipa" onclick="insertIPA('uei')">uei</button>
      <button class="ipa" onclick="insertIPA('yei')">yei</button>
      <button class="ipa" onclick="insertIPA('ɑu')">ɑu</button>
      <button class="ipa" onclick="insertIPA('iɑu')">iɑu</button>
      <button class="ipa" onclick="insertIPA('əu')">əu</button>
      <button class="ipa" onclick="insertIPA('iəu')">iəu</button>
      <button class="ipa" onclick="insertIPA('iãn')">iãn</button>
      <button class="ipa" onclick="insertIPA('uãn')">uãn</button>
      <button class="ipa" onclick="insertIPA('uõ')">uõ</button>
      <button class="ipa" onclick="insertIPA('ən')">ən</button>
      <button class="ipa" onclick="insertIPA('in')">in</button>
      <button class="ipa" onclick="insertIPA('uən')">uən</button>
      <button class="ipa" onclick="insertIPA('yn')">yn</button>
    </div>
    <div class="group">
      <div class="group-title">声调/编辑</div>
      <button class="ipa" onclick="insertIPA('0')">0</button>
      <button class="ipa" onclick="insertIPA('1')">1</button>
      <button class="ipa" onclick="insertIPA('2')">2</button>
      <button class="ipa" onclick="insertIPA('3')">3</button>
      <button class="ipa" onclick="insertIPA('4')">4</button>
      <button class="ipa" onclick="insertIPA('5')">5</button>
      <button class="ipa" onclick="insertIPA(' ')">空格</button>
      <button class="ipa" onclick="backspace()">退格</button>
      <button class="ipa" onclick="clearInput()">清空</button>
    </div>
  </aside>
</main>
<script>
let items = [];
let activeInput = null;

async function load() {
  items = await (await fetch('/api/data')).json();
  const pages = [...new Set(items.map(x => x.page))].sort((a,b) => a-b);
  page.innerHTML = '<option value="all">全部页</option>' + pages.map(p => `<option value="${p}">第 ${p} 页</option>`).join('');
  page.value = 'all';
  render();
}

function esc(s) {
  return String(s ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
}

function filtered() {
  let out = items.map((x, i) => ({...x, _idx: i}));
  if (page.value !== 'all') out = out.filter(x => String(x.page) === page.value);
  if (filter.value === 'todo') out = out.filter(x => !x.verified && !x.skipped);
  if (filter.value === 'priority') out = out.filter(x => !x.verified && !x.skipped && x.needs_priority_annotation);
  if (filter.value === 'done') out = out.filter(x => x.verified);
  if (filter.value === 'skipped') out = out.filter(x => x.skipped);
  if (filter.value === 'todo' || filter.value === 'priority') {
    out.sort((a, b) => (b.priority_score || 0) - (a.priority_score || 0) || a.page - b.page || a.crop_path.localeCompare(b.crop_path));
  }
  return out;
}

function updateStats() {
  const done = items.filter(x => x.verified).length;
  const skipped = items.filter(x => x.skipped).length;
  stats.textContent = `总计 ${items.length} 条，已校对 ${done} 条，已跳过 ${skipped} 条，剩余 ${items.length - done - skipped} 条`;
}

function render() {
  activeInput = null;
  updateStats();
  const out = filtered();
  if (!out.length) {
    list.innerHTML = '<div class="empty">当前筛选下没有条目</div>';
    return;
  }
  list.innerHTML = out.slice(0, 80).map(x => {
    const text = x.corrected_text || x.text || '';
    const conf = ((x.confidence || 0) * 100).toFixed(1);
    const priority = renderPriority(x);
    return `<section class="item ${x.verified ? 'done' : ''} ${x.skipped ? 'skipped' : ''}" id="item-${x._idx}">
      <div class="meta"><span>第 ${x.page} 页 · ${esc(x.crop_path)}</span><span>置信度 ${conf}%</span></div>
      ${priority}
      <img src="/image/${encodeURIComponent(x.crop_path)}">
      <textarea id="text-${x._idx}" onfocus="activeInput=this">${esc(text)}</textarea>
      ${renderCandidates(x)}
      <div class="actions">
        <button class="primary" onclick="saveOne(${x._idx})">保存校对</button>
        <button onclick="skipOne(${x._idx})">跳过无意义片段</button>
        <button onclick="copyOriginal(${x._idx})">恢复预测</button>
      </div>
    </section>`;
  }).join('') + (out.length > 80 ? '<div class="empty">只显示前 80 条，保存后会继续出现后面的。</div>' : '');
}

function renderPriority(item) {
  if (!item.needs_priority_annotation || item.verified || item.skipped) return '';
  const reasons = item.priority_reasons || [];
  return `<div class="priority-row">
    <span class="priority-badge priority-score">需要重点标注 · ${esc(item.priority_score || 0)}</span>
    ${reasons.map(reason => `<span class="priority-badge">${esc(reason.label)}</span>`).join('')}
  </div>`;
}

function renderCandidates(item) {
  const bookCandidates = item.book_word_candidates || [];
  const ziCandidates = item.zitools_word_candidates || [];
  const candidates = bookCandidates.length ? bookCandidates : ziCandidates;
  const source = bookCandidates.length ? '已校对书本音系' : ziCandidates.length ? 'zi.tools 转换候选' : '候选';
  const status = bookCandidates.length ? item.book_candidate_status : item.zitools_status || 'missing';
  const labels = {single: '单一候选', multiple: '多音字候选', partial: '部分字已有读音', missing: '未收录'};
  const buttons = candidates.slice(0, 16).map(value =>
    `<button class="candidate" onclick="useCandidate(${item._idx}, '${jsEsc(value)}')">${esc(value)}</button>`
  ).join('');
  const references = (item.book_char_references || []).map(ref =>
    `<span class="candidate-title">${esc(ref.char)}：${ref.readings.length ? esc(ref.readings.join(' / ')) : '未收录'}</span>`
  ).join('；');
  return `<div class="candidates">
    <div class="candidate-title status-${status}">${source} · ${labels[status] || status}</div>
    ${buttons || references || '<span class="candidate-title">无词条候选，请以书页为准。</span>'}
    ${bookCandidates.length ? '' : references ? `<div class="candidate-title">前五页旁注：${references}</div>` : ''}
  </div>`;
}

function jsEsc(s) {
  return String(s ?? '').replaceAll('\\', '\\\\').replaceAll("'", "\\'");
}

function useCandidate(idx, value) {
  const input = document.getElementById(`text-${idx}`);
  const headword = items[idx].headword || '';
  const current = input.value || '';
  const rest = current.startsWith(headword) ? current.slice(headword.length) : current;
  const match = rest.match(/[\u3400-\u9fff\u{20000}-\u{3134f}]/u);
  const suffix = match ? rest.slice(match.index).trimStart() : '';
  input.value = value + (suffix ? ` ${suffix}` : '');
  activeInput = input;
  input.focus();
}

async function saveOne(idx) {
  const text = document.getElementById(`text-${idx}`).value;
  await fetch('/api/save', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({index: idx, text})});
  items[idx].verified = true;
  items[idx].skipped = false;
  items[idx].corrected_text = text;
  render();
}

async function skipOne(idx) {
  await fetch('/api/skip', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({index: idx})});
  items[idx].verified = false;
  items[idx].skipped = true;
  render();
}

function copyOriginal(idx) {
  const input = document.getElementById(`text-${idx}`);
  input.value = items[idx].text || '';
  input.focus();
}

function ensureInput() {
  if (activeInput) return activeInput;
  const first = document.querySelector('.item:not(.done) textarea') || document.querySelector('textarea');
  if (first) {
    activeInput = first;
    first.focus();
  }
  return activeInput;
}

function insertIPA(str) {
  const input = ensureInput();
  if (!input) return;
  const start = input.selectionStart ?? input.value.length;
  const end = input.selectionEnd ?? input.value.length;
  input.value = input.value.slice(0, start) + str + input.value.slice(end);
  input.selectionStart = input.selectionEnd = start + str.length;
  input.focus();
}

function clearInput() {
  const input = ensureInput();
  if (!input) return;
  input.value = '';
  input.focus();
}

function backspace() {
  const input = ensureInput();
  if (!input) return;
  const start = input.selectionStart ?? input.value.length;
  const end = input.selectionEnd ?? input.value.length;
  if (start !== end) {
    input.value = input.value.slice(0, start) + input.value.slice(end);
    input.selectionStart = input.selectionEnd = start;
  } else if (start > 0) {
    input.value = input.value.slice(0, start - 1) + input.value.slice(start);
    input.selectionStart = input.selectionEnd = start - 1;
  }
  input.focus();
}

page.onchange = render;
filter.onchange = render;
load();
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif parsed.path == "/api/data":
            body = json.dumps(load_items(), ensure_ascii=False).encode("utf-8")
            self.send(200, body, "application/json; charset=utf-8")
        elif parsed.path.startswith("/image/"):
            rel = unquote(parsed.path[len("/image/"):]).replace("\\", "/")
            path = (ROOT / rel).resolve()
            if not str(path).lower().startswith(str(ROOT).lower()) or not path.exists():
                self.send(404, b"not found", "text/plain")
                return
            self.send(200, path.read_bytes(), mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        else:
            self.send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path not in {"/api/save", "/api/skip"}:
            self.send(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        items = load_items()
        idx = int(payload["index"])
        if 0 <= idx < len(items):
            if self.path == "/api/save":
                fields = payload["fields"]
                items[idx]["entry_fields"] = {
                    "headword": fields.get("headword", "").strip(),
                    "ipa": fields.get("ipa", "").strip(),
                    "definition": fields.get("definition", "").strip(),
                }
                items[idx]["corrected_text"] = compose_entry(*entry_fields(items[idx]))
                items[idx]["final_verified"] = True
                items[idx]["final_skipped"] = False
            else:
                items[idx]["final_verified"] = False
                items[idx]["final_skipped"] = True
            save_items(items)
        self.send(200, b'{"ok": true}', "application/json")

    def log_message(self, *_):
        return

    def send(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print(f"Review server: http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
