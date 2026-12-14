'use strict';
// Pythonの常駐ワーカー（`python -m text_compositor.worker`）を、サブプロセスとして起動し、標準入出力のJSON行
// （プロトコル1。仕様書14章）で依頼するクライアント（#190）。
//
// ワーカーは、依頼を1つずつ順に処理するため、ここでも1つずつ直列に送る。ワーカーが終了した場合（クラッシュ等）は、
// 待っている依頼を例外で失敗させ、次の依頼のときに、起動し直す。依頼が時間切れになった場合は、ワーカーが
// ビルドの途中の可能性があるため、終了させて、次の依頼のときに、起動し直す。

const { spawn } = require('node:child_process');
const readline = require('node:readline');
const { tr, language } = require('./i18n');

// 診断などの文の言語（#715）を渡す依頼。画面の言語（`i18n.js`）と同じにする。呼び出し元が`lang`を書いていれば、それを優先する
const LANG_METHODS = new Set(['render_html', 'open', 'build', 'export_github', 'list_chapters']);

class WorkerError extends Error {
  constructor(message, options) {
    super(message, options);
    this.name = 'WorkerError';
  }
}

/** ワーカーが、プロトコルの誤りとして依頼を拒否した（`error`キーつきの応答）。依頼は処理されていない。 */
class WorkerProtocolError extends WorkerError {
  constructor(code, message) {
    super(`${code}: ${message}`);
    this.name = 'WorkerProtocolError';
    this.code = code;
  }
}

const STDERR_TAIL_LINES = 40;

/** `render_html`・`open`の応答を、呼び出し元へ返す形にする。プロトコルの誤り（`error`キー）は、例外にする。 */
function htmlResult(response) {
  if (response.error) throw new WorkerProtocolError(response.error.code ?? 'error', response.error.message ?? '');
  return {
    ok: response.ok === true,
    html: response.html ?? null,
    diagnostics: response.diagnostics ?? [],
    timings_ms: response.timings_ms ?? {},
    // 原稿が参照している、ローカルのファイル（画像など）。変更を検知して、自動で更新するために使う（#170）
    dependencies: response.dependencies ?? [],
  };
}

class WorkerClient {
  /**
   * @param {{file: string, args: string[], env?: Record<string,string>, cwd?: string}} launch
   * @param {{startTimeoutMs?: number, requestTimeoutMs?: number, services?: Record<string, (payload: object) => Promise<any>>,
   *   onEvent?: (message: object) => void, onReady?: (info: {restarted: boolean}) => any,
   *   onExit?: (info: {code: number|null, signal: string|null}) => void}} [options]
   *   services: ワーカーが、依頼の処理中に、こちらへ頼んでくる処理（`render_mermaid`など。#207）。名前は、イベントの名前。
   *   onEvent: ワーカーからの、応答を待たない通知（`rendered`・`changed`。#284）。
   *   onReady: ワーカーが準備できるたびに呼ぶ（起動し直した後は`restarted`が真）。ワーカーは起動し直すと、文書も自動更新の設定も忘れる。
   *   onExit: 準備できていたワーカーが、`dispose`されずに終了したときに呼ぶ。次の依頼は、起動し直して処理される。
   */
  constructor(launch, options = {}) {
    this._onExit = options.onExit;
    this._onEvent = options.onEvent;
    this._onReady = options.onReady;
    this._launch = launch;
    this._startTimeoutMs = options.startTimeoutMs ?? 60_000;
    this._requestTimeoutMs = options.requestTimeoutMs ?? 300_000;
    this._services = options.services ?? {};
    this._proc = null;
    this._ready = null;
    this._pending = new Map();
    this._stderr = [];
    this._nextId = 0;
    this._queue = Promise.resolve();
    this._disposed = false;
    this.startCount = 0;
  }

  /** ワーカーのプロセスが動いているか。 */
  get isRunning() {
    return this._proc !== null && this._proc.exitCode === null && !this._proc.killed;
  }

  /** ワーカーの標準エラーの末尾（診断用）。 */
  get stderrTail() {
    return this._stderr.join('\n');
  }

  /** ワーカーを先に起動しておく（最初の依頼の待ち時間を短くする）。 */
  warmUp() {
    return this._ensureStarted();
  }

  /**
   * Markdown（または図の単体ファイル）をHTMLにする。ビルドの失敗は、結果（ok: false）で返す。
   * ワーカー自体の異常は、例外で返す。
   * @param {{path: string, output?: string, plugins?: object, variables?: object, config?: object, lint?: object}} params
   * @returns {Promise<{ok: boolean, html: string|null, diagnostics: object[], timings_ms: object, dependencies: string[]}>}
   */
  async renderHtml(params) {
    return htmlResult(await this._request('render_html', params));
  }

  /**
   * `sysml`の図を`mermaid`にした、GitHub向けのMarkdownを書き出す（#704）。変換の失敗は、結果（ok: false）で返す。
   * @returns {Promise<{ok: boolean, output: string|null, diagnostics: object[]}>}
   */
  async exportGithub(path, output) {
    const response = await this._request('export_github', { path, output });
    if (response.error) throw new WorkerProtocolError(response.error.code ?? 'error', response.error.message ?? '');
    return { ok: response.ok === true, output: response.output ?? null, diagnostics: response.diagnostics ?? [] };
  }

  /**
   * 文書（`doc`。Viewerではタブの番号）を開く（#284）。結果は`renderHtml`と同じ。以後、自動更新が入っている間は、
   * 原稿と参照ファイルの変更を、ワーカーが監視し、変換し直した結果を`onEvent`の`rendered`で知らせる。
   * @param {{doc: string, path: string} & object} params `path`以外は、`renderHtml`と同じ
   */
  async open(params) {
    // 他の依頼と違い、前の依頼の応答を待たずに送る。同じ`doc`の`open`が重なったとき、ワーカーが、古いものを
    // `superseded`で返し、最後の1件だけを処理するため。ここで直列にすると、重なりが、ワーカーに見えない。
    // 呼び出し元は、`superseded`（`WorkerProtocolError`の`code`）を、捨てられた依頼として扱うこと。
    return htmlResult(await this._send('open', params));
  }

  /** `open`した文書を閉じる（記憶と監視を捨てる）。実行中の変換は取り消せないため、閉じた`doc`の`rendered`は無視すること。 */
  async closeDoc(doc) {
    await this._expectOk('close_doc', { doc });
  }

  /** 文書ではないファイル（プロジェクトの設定ファイル）を、名前をつけて監視する。変更は、`onEvent`の`changed`で知らせる。空配列で解除。 */
  async watch(name, files) {
    await this._expectOk('watch', { name, files });
  }

  /** 自動更新のON/OFF。ワーカー全体で1つ。ワーカーを起動し直すと、既定のOFFに戻るため、`onReady`で送り直すこと。 */
  async setAutoReload(value) {
    await this._expectOk('set_auto_reload', { value: Boolean(value) });
  }

  /**
   * 設定ファイルの`chapters`を、ファイルの一覧にする（#373）。章のファイルの中身は読まない。
   * 設定を読めないときは、`WorkerProtocolError`（`code`は`bad_config`。メッセージは、利用者へ見せられる）。
   * @returns {Promise<{items: object[], warnings: string[]}>}
   */
  async listChapters(configPath) {
    const response = await this._request('list_chapters', { path: configPath });
    if (response.error) throw new WorkerProtocolError(response.error.code ?? 'error', response.error.message ?? '');
    return { items: response.result?.items ?? [], warnings: response.result?.warnings ?? [] };
  }

  /** 生存確認。 */
  async ping() {
    const response = await this._request('ping', {});
    if (response.error) throw new WorkerProtocolError(response.error.code ?? 'error', response.error.message ?? '');
    return response.ok === true;
  }

  /** ワーカーに終了を依頼し、応答がなければ、強制終了する。 */
  async dispose() {
    if (this._disposed) return;
    this._disposed = true;
    const proc = this._proc;
    if (!proc || !this.isRunning) return;
    const exited = new Promise((resolve) => proc.once('exit', resolve));
    try {
      proc.stdin.write('{"id":0,"method":"shutdown"}\n');
    } catch {
      /* すでに閉じている */
    }
    const timer = setTimeout(() => killTree(proc), 5000);
    await exited;
    clearTimeout(timer);
  }

  // ---------------------------------------------------------------------

  async _expectOk(method, params) {
    const response = await this._request(method, params);
    if (response.error) throw new WorkerProtocolError(response.error.code ?? 'error', response.error.message ?? '');
  }

  /** ワーカーからの、応答を待たない一方向の通知（`rendered`・`changed`）を、呼び出し元へ渡す。 */
  _emit(message) {
    try {
      this._onEvent?.(message);
    } catch {
      /* 通知の処理の失敗で、ワーカーとの通信を止めない */
    }
  }

  _request(method, params) {
    if (this._disposed) return Promise.reject(new WorkerError(tr('ワーカーは、すでに終了しています。', 'The worker has already exited.')));
    // 依頼は、直列に処理する。前の依頼が失敗しても、次の依頼は、続けて処理する。
    const run = () => this._send(method, params);
    const result = this._queue.then(run, run);
    this._queue = result.catch(() => {});
    return result;
  }

  async _send(method, params) {
    await this._ensureStarted();
    const proc = this._proc;
    const id = ++this._nextId;
    const response = new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this._pending.delete(id);
        this._discard(proc);
        reject(new WorkerError(tr(`ワーカーが ${Math.round(this._requestTimeoutMs / 1000)} 秒以内に応答しませんでした。`, `The worker did not respond within ${Math.round(this._requestTimeoutMs / 1000)} seconds.`)));
      }, this._requestTimeoutMs);
      this._pending.set(id, {
        resolve: (value) => { clearTimeout(timer); resolve(value); },
        reject: (error) => { clearTimeout(timer); reject(error); },
      });
    });
    try {
      const sent = LANG_METHODS.has(method) ? { lang: language(), ...params } : params;
      proc.stdin.write(`${JSON.stringify({ id, method, params: sent })}\n`);
    } catch (error) {
      this._pending.get(id)?.reject(new WorkerError(tr('ワーカーへの書き込みに失敗しました。', 'Writing to the worker failed.') + this._tail(), { cause: error }));
      this._pending.delete(id);
    }
    return response;
  }

  _ensureStarted() {
    if (this._disposed) return Promise.reject(new WorkerError(tr('ワーカーは、すでに終了しています。', 'The worker has already exited.')));
    if (this._ready && this.isRunning) return this._ready;
    this._ready = this._start();
    // 起動に失敗しても、未処理の拒否として扱われないようにする（呼び出し側が、await して受け取る）
    this._ready.catch(() => {});
    return this._ready;
  }

  _start() {
    const { file, args, env, cwd } = this._launch;
    return new Promise((resolve, reject) => {
      let proc;
      try {
        proc = spawn(file, args, {
          cwd,
          env: { ...process.env, PYTHONUTF8: '1', ...env },
          stdio: ['pipe', 'pipe', 'pipe'],
          windowsHide: true,
        });
      } catch (error) {
        reject(new WorkerError(tr(`ワーカーを起動できませんでした（${file}）: ${error.message}`, `Could not start the worker (${file}): ${error.message}`), { cause: error }));
        return;
      }
      this._proc = proc;
      this._stderr = [];
      this.startCount += 1;
      let settled = false;
      let wasReady = false;
      const settle = (fn, value) => { if (!settled) { settled = true; clearTimeout(startTimer); fn(value); } };

      const startTimer = setTimeout(() => {
        this._discard(proc);
        settle(reject, new WorkerError(tr(`ワーカーが ${Math.round(this._startTimeoutMs / 1000)} 秒以内に準備できませんでした。`,
          `The worker was not ready within ${Math.round(this._startTimeoutMs / 1000)} seconds.`) + this._tail()));
      }, this._startTimeoutMs);

      proc.stdin.on('error', () => { /* 終了したワーカーへの書き込み。終了は、'exit'で扱う */ });
      proc.on('error', (error) => {
        settle(reject, new WorkerError(tr(`ワーカーを起動できませんでした（${file}）: ${error.message}`, `Could not start the worker (${file}): ${error.message}`), { cause: error }));
      });

      readline.createInterface({ input: proc.stdout }).on('line', (line) => {
        let message;
        try { message = JSON.parse(line); } catch { return; }   // JSONでない行は、通信の対象外
        if (message === null || typeof message !== 'object' || Array.isArray(message)) return;
        if (message.event === 'ready') {
          wasReady = true;
          settle(resolve);
          if (this._proc === proc) this._notifyReady();
          return;
        }
        if (typeof message.event === 'string' && typeof message.callback === 'number') { this._serve(proc, message); return; }
        if (typeof message.event === 'string') { this._emit(message); return; }
        if (typeof message.id === 'number') {
          const pending = this._pending.get(message.id);
          if (pending) { this._pending.delete(message.id); pending.resolve(message); }
        }
      });

      readline.createInterface({ input: proc.stderr }).on('line', (line) => {
        this._stderr.push(line);
        if (this._stderr.length > STDERR_TAIL_LINES) this._stderr.shift();
      });

      proc.on('exit', (code, signal) => {
        const detail = code !== null ? tr(`終了コード ${code}`, `exit code ${code}`) : tr(`シグナル ${signal}`, `signal ${signal}`);
        const error = new WorkerError(tr(`ワーカーが終了しました（${detail}）。`, `The worker exited (${detail}).`) + this._tail());
        settle(reject, error);
        // 別のワーカーへ起動し直した後に、古いワーカーの終了が届いた場合は、今のワーカーの依頼を巻き込まない
        if (this._proc === proc) {
          for (const pending of this._pending.values()) pending.reject(error);
          this._pending.clear();
          this._proc = null;
          // 準備できていたワーカーが、終了を頼まれていないのに終わった（クラッシュ・時間切れでの強制終了）。呼び出し元が、
          // 起動し直せるよう知らせる。次の依頼を待つと、その間は、変更の検知も止まるため（#284）
          if (wasReady && !this._disposed) this._onExit?.({ code, signal });
        }
      });
    });
  }

  /** ワーカーが準備できたことを、呼び出し元へ知らせる。起動し直した後（`restarted`）に、状態を送り直すために使う。 */
  _notifyReady() {
    if (!this._onReady) return;
    Promise.resolve()
      .then(() => this._onReady({ restarted: this.startCount > 1 }))
      .catch(() => { /* 送り直しの失敗は、次の依頼の失敗として現れる */ });
  }

  /**
   * ワーカーからの、処理の依頼（`{event, callback, ...}`）に応える（#207）。結果は、`{callback, ok, ...}`の1行で返す。
   * 処理を持たないイベント・処理の失敗は、`ok: false`で返す（ワーカーが、待ち続けないように）。
   */
  async _serve(proc, message) {
    const { event, callback, ...payload } = message;
    const service = this._services[event];
    let reply;
    try {
      if (!service) throw new Error(tr(`未対応の依頼です: ${event}`, `Unsupported request: ${event}`));
      const svg = await service(payload);
      reply = { callback, ok: true, svg };
    } catch (error) {
      reply = { callback, ok: false, error: String(error?.message ?? error) };
    }
    try {
      proc.stdin.write(`${JSON.stringify(reply)}\n`);
    } catch {
      /* ワーカーが終了している。終了は、'exit'で扱う */
    }
  }

  /**
   * ワーカーを終了させ、切り離す。終了は非同期のため、切り離さないと、次の依頼が、終了しかけのワーカーへ
   * 送られてしまう。切り離した後は、次の依頼が、新しいワーカーを起動する。
   */
  _discard(proc) {
    if (this._proc === proc) {
      this._proc = null;
      this._ready = null;
    }
    killTree(proc);
  }

  _tail() {
    const tail = this.stderrTail;
    return tail ? `\n--- ${tr('ワーカーの標準エラー（末尾）', 'worker stderr (tail)')} ---\n${tail}` : '';
  }
}

/** プロセスと、その子孫（Mermaid用のブラウザ等）を終了させる。 */
function killTree(proc) {
  if (!proc || proc.exitCode !== null) return;
  try {
    if (process.platform === 'win32') {
      spawn('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' });
    } else {
      proc.kill('SIGKILL');
    }
  } catch {
    /* すでに終了している等 */
  }
}

module.exports = { WorkerClient, WorkerError, WorkerProtocolError };
