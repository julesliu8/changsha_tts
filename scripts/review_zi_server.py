"""Single-field zi.tools-assisted training annotation server on port 8080."""

import json
import mimetypes
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path("e:/changsha_tts")
RESULTS_FILE = ROOT / "results" / "initial_ocr_results.json"
PORT = 8080


def crop_order(item):
    match = re.search(r"(\d+)(?=\.[^.]+$)", str(item.get("crop_path", "")))
    return int(match.group(1)) if match else 10**9


def load_items():
    items = json.loads(RESULTS_FILE.read_text(encoding="utf-8"))
    items.sort(key=lambda item: (int(item.get("page", 0)), crop_order(item)))
    return items


def save_items(items):
    RESULTS_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
    )


HTML = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>长沙 OCR · zi 辅助校对</title>
<style>
body{margin:0;font-family:"Microsoft YaHei",sans-serif;background:#f5f6f7;color:#202124}
header{position:sticky;top:0;z-index:3;background:#fff;border-bottom:1px solid #ddd;padding:12px 18px}
.stats,.meta,.hint{color:#646b72;font-size:13px}.layout{max-width:1260px;margin:16px auto;padding:0 14px;display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}select,button,textarea{font:inherit}select,button{background:#fff;border:1px solid #c8ccd0;border-radius:6px;padding:7px 10px}button{cursor:pointer}.primary{background:#1769aa;color:#fff;border-color:#1769aa}
.item{background:#fff;border:1px solid #ddd;border-radius:8px;padding:13px;margin-bottom:11px}.item.done{border-color:#56a663;background:#f3fbf4}.item.skipped{border-color:#999;background:#f0f0f0;opacity:.82}
.meta{display:flex;justify-content:space-between;gap:8px;margin-bottom:8px}.status{font-weight:700}.done-text{color:#237a35}.skip-text{color:#666}.todo-text{color:#a34b00}
img{display:block;max-width:100%;max-height:130px;border:1px solid #e1e1e1;margin-bottom:9px}textarea{box-sizing:border-box;width:100%;min-height:58px;padding:9px;border:1px solid #bbb;border-radius:6px;font-size:18px;line-height:1.45}
.candidates{margin-top:8px;padding:8px;background:#f7f9fc;border:1px solid #e0e5eb;border-radius:6px}.candidate{margin:2px;padding:5px 8px;color:#24445f;border-color:#aab7c8}.actions{display:flex;gap:7px;margin-top:9px;flex-wrap:wrap}
.panel{position:sticky;top:76px;align-self:start;background:#fff;border:1px solid #ddd;border-radius:8px;padding:11px}.panel h2{font-size:15px;margin:0 0 8px}.group{margin-bottom:10px}.group-title{font-size:12px;color:#666;margin-bottom:4px}.ipa{min-width:31px;margin:2px;padding:5px 7px;font-size:16px}.empty{text-align:center;padding:30px;color:#666}
@media(max-width:850px){.layout{display:block}.panel{position:static;margin-top:12px}}
</style></head><body>
<header><strong>长沙 OCR · zi 辅助人工校对</strong><div id="stats" class="stats">加载中...</div></header>
<div class="layout"><main>
<div class="toolbar"><select id="page"></select><select id="filter">
<option value="todo">未处理</option><option value="all">全部</option>
<option value="done">已通过</option><option value="skipped">已跳过</option>
</select><button onclick="render()">刷新</button></div><div id="list"></div>
</main><aside class="panel"><h2>IPA 输入</h2>
<div class="group"><div class="group-title">常用组合</div>
<button class="ipa" onclick="insertIPA('iɪ̃')">iɪ̃</button><button class="ipa" onclick="insertIPA('õ')">õ</button><button class="ipa" onclick="insertIPA('ɤ̃')">ɤ̃</button><button class="ipa" onclick="insertIPA('yẽ')">yẽ</button><button class="ipa" onclick="insertIPA('ãn')">ãn</button></div>
<div class="group"><div class="group-title">声母</div>
<button class="ipa" onclick="insertIPA('p')">p</button><button class="ipa" onclick="insertIPA('pʰ')">pʰ</button><button class="ipa" onclick="insertIPA('m')">m</button><button class="ipa" onclick="insertIPA('f')">f</button><button class="ipa" onclick="insertIPA('t')">t</button><button class="ipa" onclick="insertIPA('tʰ')">tʰ</button><button class="ipa" onclick="insertIPA('n')">n</button><button class="ipa" onclick="insertIPA('l')">l</button><button class="ipa" onclick="insertIPA('ȵ')">ȵ</button><button class="ipa" onclick="insertIPA('ɕ')">ɕ</button><button class="ipa" onclick="insertIPA('tɕʰ')">tɕʰ</button><button class="ipa" onclick="insertIPA('ɸ')">ɸ</button><button class="ipa" onclick="insertIPA('k')">k</button><button class="ipa" onclick="insertIPA('kʰ')">kʰ</button><button class="ipa" onclick="insertIPA('x')">x</button><button class="ipa" onclick="insertIPA('ŋ')">ŋ</button><button class="ipa" onclick="insertIPA('s')">s</button><button class="ipa" onclick="insertIPA('tsʰ')">tsʰ</button><button class="ipa" onclick="insertIPA('z')">z</button><button class="ipa" onclick="insertIPA('ʃ')">ʃ</button><button class="ipa" onclick="insertIPA('tʃʰ')">tʃʰ</button></div>
<div class="group"><div class="group-title">韵母/声调</div>
<button class="ipa" onclick="insertIPA('i')">i</button><button class="ipa" onclick="insertIPA('y')">y</button><button class="ipa" onclick="insertIPA('ᴀ')">ᴀ</button><button class="ipa" onclick="insertIPA('ɛ')">ɛ</button><button class="ipa" onclick="insertIPA('u')">u</button><button class="ipa" onclick="insertIPA('o')">o</button><button class="ipa" onclick="insertIPA('ɑ')">ɑ</button><button class="ipa" onclick="insertIPA('ə')">ə</button><button class="ipa" onclick="insertIPA('ɤ')">ɤ</button><button class="ipa" onclick="insertIPA('ɿ')">ɿ</button><button class="ipa" onclick="insertIPA('̃')">̃</button><button class="ipa" onclick="insertIPA('0')">0</button><button class="ipa" onclick="insertIPA('1')">1</button><button class="ipa" onclick="insertIPA('2')">2</button><button class="ipa" onclick="insertIPA('3')">3</button><button class="ipa" onclick="insertIPA('4')">4</button><button class="ipa" onclick="insertIPA('5')">5</button></div>
<div class="group"><button onclick="insertIPA(' ')">空格</button><button onclick="backspace()">退格</button><button onclick="clearInput()">清空</button></div>
</aside></div><script>
let items=[],activeInput=null;
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const jsEsc=s=>String(s??'').replaceAll('\\','\\\\').replaceAll("'","\\'");
async function load(){items=await(await fetch('/api/data')).json();const pages=[...new Set(items.map(x=>x.page))].sort((a,b)=>a-b);page.innerHTML='<option value="all">全部页</option>'+pages.map(p=>`<option value="${p}">第 ${p} 页</option>`).join('');render()}
function selected(){let out=items.map((x,i)=>({...x,_idx:i}));if(page.value!=='all')out=out.filter(x=>String(x.page)===page.value);if(filter.value==='todo')out=out.filter(x=>!x.verified&&!x.skipped);if(filter.value==='done')out=out.filter(x=>x.verified);if(filter.value==='skipped')out=out.filter(x=>x.skipped);return out}
function status(x){return x.verified?'<span class="status done-text">已通过</span>':x.skipped?'<span class="status skip-text">已跳过</span>':'<span class="status todo-text">未处理</span>'}
function candidates(x){const vals=x.zitools_word_candidates||[];const buttons=vals.slice(0,24).map(v=>`<button class="candidate" onclick="useCandidate(${x._idx},'${jsEsc(v)}')">${esc(v)}</button>`).join('');return `<div class="candidates"><div class="hint">zi.tools 自动候选 · ${esc(x.zitools_status||'未生成')}</div>${buttons||'<span class="hint">暂无候选</span>'}</div>`}
function render(){activeInput=null;const done=items.filter(x=>x.verified).length,skipped=items.filter(x=>x.skipped).length;stats.textContent=`总计 ${items.length} · 已通过 ${done} · 已跳过 ${skipped} · 未处理 ${items.length-done-skipped}`;const out=selected();list.innerHTML=out.length?out.slice(0,100).map(x=>`<section class="item ${x.verified?'done':''} ${x.skipped?'skipped':''}"><div class="meta"><span>${status(x)} · 第 ${x.page} 页</span><span>${esc(x.crop_path)}</span></div><img src="/image/${encodeURIComponent(x.crop_path)}"><textarea id="text-${x._idx}" onfocus="activeInput=this">${esc(x.corrected_text||x.text||'')}</textarea>${candidates(x)}<div class="actions"><button class="primary" onclick="saveOne(${x._idx})">通过</button><button onclick="skipOne(${x._idx})">跳过</button><button onclick="restoreOne(${x._idx})">恢复预测</button></div></section>`).join(''):'<div class="empty">当前筛选下没有条目</div>'}
function useCandidate(i,v){const input=document.getElementById(`text-${i}`);const current=input.value||'',head=items[i].headword||'';const suffix=(current.startsWith(head)?current.slice(head.length):current).match(/[\u3400-\u9fff\u{20000}-\u{3134f}].*/u);input.value=v+(suffix?` ${suffix[0]}`:'');activeInput=input;input.focus()}
async function post(path,i,text){await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({index:i,text})})}
async function saveOne(i){const text=document.getElementById(`text-${i}`).value;await post('/api/save',i,text);items[i].verified=true;items[i].skipped=false;items[i].corrected_text=text;render()}
async function skipOne(i){await post('/api/skip',i,'');items[i].verified=false;items[i].skipped=true;render()}
function restoreOne(i){const input=document.getElementById(`text-${i}`);input.value=items[i].text||'';input.focus()}
function input(){if(activeInput)return activeInput;activeInput=document.querySelector('textarea');activeInput?.focus();return activeInput}
function insertIPA(s){const x=input();if(!x)return;const a=x.selectionStart??x.value.length,b=x.selectionEnd??x.value.length;x.value=x.value.slice(0,a)+s+x.value.slice(b);x.selectionStart=x.selectionEnd=a+s.length;x.focus()}
function backspace(){const x=input();if(!x)return;const a=x.selectionStart??x.value.length,b=x.selectionEnd??x.value.length;if(a!==b)x.value=x.value.slice(0,a)+x.value.slice(b);else if(a>0)x.value=x.value.slice(0,a-1)+x.value.slice(a);x.selectionStart=x.selectionEnd=Math.max(0,a-(a===b?1:0));x.focus()}
function clearInput(){const x=input();if(x){x.value='';x.focus()}}
page.onchange=render;filter.onchange=render;load();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send_body(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send_body(200, HTML.encode("utf-8"), "text/html; charset=utf-8")
        elif parsed.path == "/api/data":
            body = json.dumps(load_items(), ensure_ascii=False).encode("utf-8")
            self.send_body(200, body, "application/json; charset=utf-8")
        elif parsed.path.startswith("/image/"):
            requested = Path(unquote(parsed.path[len("/image/"):]))
            path = requested if requested.is_absolute() else ROOT / requested
            path = path.resolve()
            if not str(path).lower().startswith(str(ROOT).lower()) or not path.exists():
                self.send_body(404, b"not found", "text/plain")
            else:
                self.send_body(
                    200,
                    path.read_bytes(),
                    mimetypes.guess_type(path.name)[0] or "application/octet-stream",
                )
        else:
            self.send_body(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path not in {"/api/save", "/api/skip"}:
            self.send_body(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        items = load_items()
        index = int(payload["index"])
        if 0 <= index < len(items):
            if self.path == "/api/save":
                items[index]["corrected_text"] = payload.get("text", "").strip()
                items[index]["verified"] = True
                items[index]["skipped"] = False
            else:
                items[index]["verified"] = False
                items[index]["skipped"] = True
            save_items(items)
        self.send_body(200, b'{"ok":true}', "application/json")

    def log_message(self, *_):
        return


if __name__ == "__main__":
    print(f"zi-assisted review server: http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
