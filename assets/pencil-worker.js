/* The drawing and its editable SVG output stay inside this worker. */
'use strict';

let renderPayload;
const progress = message => self.postMessage({type: 'progress', message});

async function loadEngine() {
  try {
    progress('首次使用，正在加载浏览器绘图引擎…');
    const runtime = new URL('./runtime/', self.location.href);
    importScripts(new URL('pyodide.js', runtime).href);
    const py = await loadPyodide({indexURL: runtime.href});
    progress('正在准备铅笔笔触和曲线计算…');
    const files = ['pencil_strokes.py', 'browser_render.py'];
    await Promise.all([
      py.loadPackage(['numpy', 'fonttools']),
      ...files.map(async filename => {
        const response = await fetch(new URL(filename, self.location.href));
        if (!response.ok) throw new Error('无法读取绘图模块。');
        py.FS.writeFile('/home/pyodide/' + filename, await response.text());
      }),
    ]);
    renderPayload = py.runPython('from browser_render import render_payload\nrender_payload');
    self.postMessage({type: 'ready'});
  } catch (error) {
    console.error('Pencil engine initialization failed', error);
    self.postMessage({type: 'failed', message: '绘图引擎加载失败，请检查网络后重试。'});
  }
}

self.onmessage = ({data}) => {
  try {
    const result = renderPayload(JSON.stringify(data.body));
    self.postMessage({type: 'result', id: data.id, result});
  } catch (error) {
    const detail = String(error.message || '').trim().split('\n').pop() || '';
    const message = detail.replace(/^\w+(?:\.\w+)*Error:\s*/, '');
    self.postMessage({type: 'result', id: data.id, error: '生成失败。' + message});
  }
};

loadEngine();
