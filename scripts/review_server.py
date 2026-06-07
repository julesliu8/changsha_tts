"""
review_server.py - 本地 Web 校验工具

在 8082 端口启动一个 Web 服务，提供 IPA 点击输入的校验界面。

用法:
    python review_server.py
    浏览器打开 http://localhost:8082
"""

import json
import sys
import os
from pathlib import Path
from http.server import HTTPServer, SimpleHTTPRequestHandler
import urllib.parse

RESULTS_FILE = Path("e:/changsha_tts/results/initial_ocr_results.json")
PORT = 8082


class ReviewHandler(SimpleHTTPRequestHandler):

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == '/':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(get_html().encode('utf-8'))

        elif parsed.path == '/api/data':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
                self.wfile.write(f.read().encode('utf-8'))

        elif parsed.path.startswith('/image/'):
            # 提供裁剪图像
            img_path = urllib.parse.unquote(parsed.path[7:])
            full_path = Path("e:/changsha_tts") / img_path
            if full_path.exists():
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.end_headers()
                with open(full_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == '/api/save':
            content_length = int(self.headers['Content-Length'])
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body)

            # 更新结果
            with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
                results = json.load(f)

            # 更新指定项
            idx = data['index']
            if 0 <= idx < len(results):
                results[idx]['verified'] = True
                results[idx]['corrected_text'] = data['text']

            with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        elif self.path == '/api/save_batch':
            content_length = int(self.headers['Content-Length'])
            body = self.rfile.read(content_length).decode('utf-8')
            updates = json.loads(body)

            with open(RESULTS_FILE, 'r', encoding='utf-8') as f:
                results = json.load(f)

            for upd in updates:
                idx = upd['index']
                if 0 <= idx < len(results):
                    results[idx]['verified'] = True
                    results[idx]['corrected_text'] = upd['text']

            with open(RESULTS_FILE, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

    def log_message(self, format, *args):
        pass  # 静默日志


def get_html():
    return '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>长沙方言 OCR 校验工具</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "Microsoft YaHei", sans-serif; padding: 20px; background: #f5f5f5; }
h1 { margin-bottom: 10px; }
.stats { margin-bottom: 15px; color: #666; }
.container { display: flex; gap: 20px; }
.main { flex: 1; }
.sidebar { width: 320px; position: sticky; top: 20px; align-self: flex-start; }

.item { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 15px; margin-bottom: 10px; }
.item.verified { border-color: #4caf50; background: #f1f8e9; }
.item.low-conf { border-color: #ff9800; }
.item-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.item-meta { font-size: 12px; color: #999; }
.item-img { max-height: 80px; border: 1px solid #eee; margin-bottom: 8px; image-rendering: pixelated; }
.item-img:hover { max-height: none; transform: scale(2); transform-origin: left top; }
.item-text { display: flex; gap: 8px; align-items: center; }
.item-text input { flex: 1; font-size: 16px; padding: 6px 10px; border: 1px solid #ccc; border-radius: 4px; font-family: "Noto Sans", monospace; }
.item-text input:focus { border-color: #2196f3; outline: none; }
.btn { padding: 6px 12px; border: none; border-radius: 4px; cursor: pointer; font-size: 14px; }
.btn-confirm { background: #4caf50; color: white; }
.btn-confirm:hover { background: #388e3c; }
.btn-skip { background: #ff9800; color: white; }
.btn-skip:hover { background: #f57c00; }
.confidence { font-size: 12px; padding: 2px 6px; border-radius: 10px; }
.conf-high { background: #e8f5e9; color: #2e7d32; }
.conf-mid { background: #fff3e0; color: #e65100; }
.conf-low { background: #ffebee; color: #c62828; }

.ipa-panel { background: white; border: 1px solid #ddd; border-radius: 8px; padding: 15px; }
.ipa-panel h3 { margin-bottom: 10px; font-size: 14px; }
.ipa-section { margin-bottom: 12px; }
.ipa-section-title { font-size: 11px; color: #666; margin-bottom: 4px; }
.ipa-btn { display: inline-block; padding: 5px 8px; margin: 2px; border: 1px solid #ddd; border-radius: 4px; cursor: pointer; font-size: 16px; font-family: "Noto Sans", monospace; background: white; min-width: 32px; text-align: center; }
.ipa-btn:hover { background: #e3f2fd; border-color: #2196f3; }
.ipa-btn:active { background: #bbdefb; }

.filter-bar { margin-bottom: 15px; display: flex; gap: 10px; align-items: center; }
.filter-bar select, .filter-bar button { padding: 6px 12px; border-radius: 4px; border: 1px solid #ccc; }
.progress-bar { height: 4px; background: #e0e0e0; border-radius: 2px; margin-bottom: 15px; }
.progress-fill { height: 100%; background: #4caf50; border-radius: 2px; transition: width 0.3s; }
</style>
</head>
<body>
<h1>长沙方言 OCR 校验工具</h1>
<div class="stats" id="stats"></div>
<div class="progress-bar"><div class="progress-fill" id="progress"></div></div>

<div class="filter-bar">
    <select id="filter">
        <option value="unverified">未校验</option>
        <option value="low-conf">低置信度优先</option>
        <option value="all">全部</option>
        <option value="verified">已校验</option>
    </select>
    <select id="page-filter">
        <option value="all">所有页面</option>
    </select>
    <button onclick="confirmAllHigh()">确认所有高置信度 (>0.95)</button>
</div>

<div class="container">
<div class="main" id="items"></div>
<div class="sidebar">
    <div class="ipa-panel">
        <h3>IPA 输入面板 (点击插入)</h3>
        <div class="ipa-section">
            <div class="ipa-section-title">辅音</div>
            <span class="ipa-btn" onclick="insertIPA('p')">p</span>
            <span class="ipa-btn" onclick="insertIPA('pʰ')">pʰ</span>
            <span class="ipa-btn" onclick="insertIPA('m')">m</span>
            <span class="ipa-btn" onclick="insertIPA('f')">f</span>
            <span class="ipa-btn" onclick="insertIPA('t')">t</span>
            <span class="ipa-btn" onclick="insertIPA('tʰ')">tʰ</span>
            <span class="ipa-btn" onclick="insertIPA('n')">n</span>
            <span class="ipa-btn" onclick="insertIPA('l')">l</span>
            <span class="ipa-btn" onclick="insertIPA('ȵ')">ȵ</span>
            <span class="ipa-btn" onclick="insertIPA('ɕ')">ɕ</span>
            <span class="ipa-btn" onclick="insertIPA('tɕʰ')">tɕʰ</span>
            <span class="ipa-btn" onclick="insertIPA('ɸ')">ɸ</span>
            <span class="ipa-btn" onclick="insertIPA('k')">k</span>
            <span class="ipa-btn" onclick="insertIPA('kʰ')">kʰ</span>
            <span class="ipa-btn" onclick="insertIPA('x')">x</span>
            <span class="ipa-btn" onclick="insertIPA('ŋ')">ŋ</span>
            <span class="ipa-btn" onclick="insertIPA('s')">s</span>
            <span class="ipa-btn" onclick="insertIPA('tsʰ')">tsʰ</span>
            <span class="ipa-btn" onclick="insertIPA('z')">z</span>
            <span class="ipa-btn" onclick="insertIPA('ʃ')">ʃ</span>
            <span class="ipa-btn" onclick="insertIPA('tʃʰ')">tʃʰ</span>
        </div>
        <div class="ipa-section">
            <div class="ipa-section-title">元音</div>
            <span class="ipa-btn" onclick="insertIPA('i')">i</span>
            <span class="ipa-btn" onclick="insertIPA('y')">y</span>
            <span class="ipa-btn" onclick="insertIPA('a')">a</span>
            <span class="ipa-btn" onclick="insertIPA('ɑ')">ɑ</span>
            <span class="ipa-btn" onclick="insertIPA('ᴀ')">ᴀ</span>
            <span class="ipa-btn" onclick="insertIPA('u')">u</span>
            <span class="ipa-btn" onclick="insertIPA('o')">o</span>
            <span class="ipa-btn" onclick="insertIPA('ɤ')">ɤ</span>
            <span class="ipa-btn" onclick="insertIPA('ə')">ə</span>
            <span class="ipa-btn" onclick="insertIPA('ɿ')">ɿ</span>
            <span class="ipa-btn" onclick="insertIPA('e')">e</span>
        </div>
        <div class="ipa-section">
            <div class="ipa-section-title">鼻化/特殊</div>
            <span class="ipa-btn" onclick="insertIPA('õ')">õ</span>
            <span class="ipa-btn" onclick="insertIPA('ɤ̃')">ɤ̃</span>
            <span class="ipa-btn" onclick="insertIPA('iɪ̃')">iɪ̃</span>
            <span class="ipa-btn" onclick="insertIPA('yẽ')">yẽ</span>
            <span class="ipa-btn" onclick="insertIPA('ɛ')">ɛ</span>
            <span class="ipa-btn" onclick="insertIPA('ãn')">ãn</span>
        </div>
        <div class="ipa-section">
            <div class="ipa-section-title">常用修正</div>
            <span class="ipa-btn" onclick="insertIPA('ŋ')">ŋ</span>
            <span class="ipa-btn" onclick="insertIPA('ɕ')">ɕ</span>
            <span class="ipa-btn" onclick="insertIPA('tɕ')">tɕ</span>
            <span class="ipa-btn" onclick="insertIPA('tɕʰ')">tɕʰ</span>
            <span class="ipa-btn" onclick="insertIPA('ə')">ə</span>
            <span class="ipa-btn" onclick="insertIPA('ɿ')">ɿ</span>
            <span class="ipa-btn" onclick="insertIPA('ᴀ')">ᴀ</span>
        </div>
        <div class="ipa-section">
            <div class="ipa-section-title">声调</div>
            <span class="ipa-btn" onclick="insertIPA('0')">0</span>
            <span class="ipa-btn" onclick="insertIPA('1')">1</span>
            <span class="ipa-btn" onclick="insertIPA('2')">2</span>
            <span class="ipa-btn" onclick="insertIPA('3')">3</span>
            <span class="ipa-btn" onclick="insertIPA('4')">4</span>
            <span class="ipa-btn" onclick="insertIPA('5')">5</span>
        </div>
        <div class="ipa-section">
            <div class="ipa-section-title">常用</div>
            <span class="ipa-btn" onclick="insertIPA(' ')">空格</span>
            <span class="ipa-btn" onclick="insertIPA('/')">/ </span>
            <span class="ipa-btn" onclick="clearInput()">清空</span>
            <span class="ipa-btn" onclick="backspace()">退格</span>
        </div>
    </div>
</div>
</div>

<script>
let data = [];
let activeInput = null;
let currentFilter = 'unverified';

async function loadData() {
    const resp = await fetch('/api/data');
    data = await resp.json();
    // 记录原始索引
    data.forEach((item, i) => item._idx = i);
    updateStats();
    populatePageFilter();
    render();
}

function updateStats() {
    const total = data.length;
    const verified = data.filter(d => d.verified).length;
    document.getElementById('stats').textContent =
        `总计: ${total} 条 | 已校验: ${verified} | 待校验: ${total - verified}`;
    document.getElementById('progress').style.width = (verified / total * 100) + '%';
}

function populatePageFilter() {
    const pages = [...new Set(data.map(d => d.page))].sort((a,b) => a-b);
    const sel = document.getElementById('page-filter');
    sel.innerHTML = '<option value="all">所有页面</option>';
    pages.forEach(p => {
        sel.innerHTML += `<option value="${p}">第 ${p} 页</option>`;
    });
}

function getFiltered() {
    let filtered = [...data];
    const pageFilter = document.getElementById('page-filter').value;
    if (pageFilter !== 'all') {
        filtered = filtered.filter(d => d.page == pageFilter);
    }

    const filter = document.getElementById('filter').value;
    if (filter === 'unverified') filtered = filtered.filter(d => !d.verified);
    else if (filter === 'verified') filtered = filtered.filter(d => d.verified);
    else if (filter === 'low-conf') {
        filtered = filtered.filter(d => !d.verified);
        filtered.sort((a,b) => a.confidence - b.confidence);
    }
    return filtered;
}

function render() {
    const filtered = getFiltered();
    const container = document.getElementById('items');

    // 只渲染前 50 条（性能）
    const shown = filtered.slice(0, 50);

    container.innerHTML = shown.map(item => {
        const confClass = item.confidence > 0.9 ? 'conf-high' : item.confidence > 0.7 ? 'conf-mid' : 'conf-low';
        const itemClass = item.verified ? 'item verified' : (item.confidence < 0.8 ? 'item low-conf' : 'item');
        const displayText = item.corrected_text || item.text;

        return `<div class="${itemClass}" id="item-${item._idx}">
            <div class="item-header">
                <span class="item-meta">第 ${item.page} 页 #${item.index || item._idx}</span>
                <span class="confidence ${confClass}">${(item.confidence * 100).toFixed(1)}%</span>
            </div>
            <img class="item-img" src="/image/${item.crop_path}" alt="crop">
            <div class="item-text">
                <input type="text" value="${escapeHtml(displayText)}"
                    data-idx="${item._idx}"
                    onfocus="activeInput=this"
                    onkeydown="if(event.key==='Enter'){confirmItem(${item._idx}, this.value); this.parentElement.parentElement.classList.add('verified');}">
                <button class="btn btn-confirm" onclick="confirmItem(${item._idx}, this.parentElement.querySelector('input').value); this.parentElement.parentElement.classList.add('verified');">✓</button>
            </div>
        </div>`;
    }).join('');

    if (filtered.length > 50) {
        container.innerHTML += `<p style="color:#999;text-align:center;padding:20px;">显示前 50 条，共 ${filtered.length} 条。请使用筛选缩小范围。</p>`;
    }
}

function escapeHtml(str) {
    return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

async function confirmItem(idx, text) {
    await fetch('/api/save', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({index: idx, text: text})
    });
    data[idx].verified = true;
    data[idx].corrected_text = text;
    updateStats();
    render();
}

async function confirmAllHigh() {
    const toConfirm = data.filter(d => !d.verified && d.confidence > 0.95);
    if (!confirm(`确认 ${toConfirm.length} 条高置信度结果？`)) return;

    const updates = toConfirm.map(d => ({index: d._idx, text: d.text}));
    await fetch('/api/save_batch', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(updates)
    });

    toConfirm.forEach(d => { d.verified = true; d.corrected_text = d.text; });
    updateStats();
    render();
}

function insertIPA(str) {
    if (!activeInput) {
        // 聚焦第一个未校验的输入框
        const firstInput = document.querySelector('.item:not(.verified) input');
        if (firstInput) { activeInput = firstInput; activeInput.focus(); }
        else return;
    }
    const start = activeInput.selectionStart;
    const end = activeInput.selectionEnd;
    const val = activeInput.value;
    activeInput.value = val.slice(0, start) + str + val.slice(end);
    activeInput.selectionStart = activeInput.selectionEnd = start + str.length;
    activeInput.focus();
}

function clearInput() {
    if (activeInput) { activeInput.value = ''; activeInput.focus(); }
}

function backspace() {
    if (!activeInput) return;
    const pos = activeInput.selectionStart;
    if (pos > 0) {
        const val = activeInput.value;
        activeInput.value = val.slice(0, pos - 1) + val.slice(pos);
        activeInput.selectionStart = activeInput.selectionEnd = pos - 1;
    }
    activeInput.focus();
}

document.getElementById('filter').onchange = render;
document.getElementById('page-filter').onchange = render;

loadData();
</script>
</body>
</html>'''


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print(f"启动校验服务器: http://localhost:{PORT}")
    print("按 Ctrl+C 停止")
    server = HTTPServer(('0.0.0.0', PORT), ReviewHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务器已停止")
