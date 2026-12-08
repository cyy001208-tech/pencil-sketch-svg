// Keep a single engine in memory and at most one pending set of parameters.
let worker = null;
let ready = false;
let active = null;
let pending = null;
let nextId = 0;
let deadline;
let staleDeadline;
let progressMessage = '';

function finish(job, error, result) {
  if (!job) return;
  job.signal.removeEventListener('abort', job.abort);
  if (error) job.reject(error);
  else job.resolve(result);
}

function stopEngine() {
  clearTimeout(deadline);
  clearTimeout(staleDeadline);
  worker?.terminate();
  worker = null;
  ready = false;
  active = null;
}

function fail(message) {
  const error = new Error(message);
  finish(active, error);
  finish(pending, error);
  pending = null;
  stopEngine();
}

function dispatch() {
  if (!pending || active) return;
  if (!worker) {
    try {
      worker = new Worker(new URL('./pencil-worker.js', import.meta.url));
    } catch {
      fail('浏览器未能启动绘图引擎，请刷新后重试。');
      return;
    }
    ready = false;
    progressMessage = '正在加载浏览器绘图引擎…';
    worker.onmessage = ({data}) => {
      if (data.type === 'progress') {
        progressMessage = data.message;
        pending?.onProgress(progressMessage);
      } else if (data.type === 'ready') {
        clearTimeout(deadline);
        ready = true;
        dispatch();
      } else if (data.type === 'failed') {
        fail(data.message);
      } else if (data.type === 'result' && active?.id === data.id) {
        clearTimeout(deadline);
        clearTimeout(staleDeadline);
        finish(active, data.error ? new Error(data.error) : null, data.result);
        active = null;
        dispatch();
      }
    };
    worker.onerror = () => fail('浏览器绘图引擎未能运行，请重试。');
    deadline = setTimeout(() => fail('绘图引擎加载超时，请检查网络后重试。'), 120000);
  }
  if (!ready) {
    pending.onProgress(progressMessage);
    return;
  }
  active = pending;
  pending = null;
  active.onProgress('正在生成铅笔笔触…');
  deadline = setTimeout(() => fail('计算用时过长，可以先选择少数路径再生成。'), 50000);
  worker.postMessage({body: active.body, id: active.id});
}

export function renderInBrowser(body, signal, onProgress) {
  return new Promise((resolve, reject) => {
    const abortError = new DOMException('已更新绘图参数。', 'AbortError');
    if (signal.aborted) { reject(abortError); return; }
    const job = {id: ++nextId, body, signal, onProgress, resolve, reject};
    job.abort = () => {
      finish(job, abortError);
      if (pending === job) pending = null;
      if (active === job) {
        // Ordinary renders finish quickly. Retire a long obsolete render so
        // editing another path never has to wait for that old drawing.
        staleDeadline = setTimeout(() => { stopEngine(); dispatch(); }, 1500);
      }
    };
    signal.addEventListener('abort', job.abort, {once: true});
    if (pending) pending.abort();
    pending = job;
    dispatch();
  });
}
