/* 임장 음성 만들기(브라우저 안에서, 서버 없음). 모델: Supertone Supertonic 2 (OpenRAIL-M), 실행 코드는 supertonic 예제(MIT, © 2025 Supertone Inc.)를 줄여 씀.
   받는 말: {t:'init',base,od,vd,ort,all} · {t:'say',id,text,voice,speed,steps} · {t:'clear'} / 보내는 말: {t:'prog',got,all} · {t:'ready'} · {t:'wav',id,buf,sr,ms} · {t:'err',m} */
let M = null, cfg, idx, q = [], run = 0; const ST = {}; let BASE = '', VD = '';
const CN = 'krmap-voice-1';
async function get(u, on) {
  let c = null; try { c = await caches.open(CN); const h = await c.match(u); if (h) { const b = await h.arrayBuffer(); on && on(b.byteLength); return b } } catch (e) {}
  const r = await fetch(u); if (!r.ok) throw new Error('받기 실패 ' + r.status + ' ' + u.split('/').pop());
  const rd = r.body.getReader(), P = []; let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; P.push(value); n += value.length; on && on(value.length) }
  const a = new Uint8Array(n); let o = 0; for (const p of P) { a.set(p, o); o += p.length }
  try { c && await c.put(u, new Response(a)) } catch (e) {} return a.buffer }
const js = async u => JSON.parse(new TextDecoder().decode(await get(u)));
async function init(m) {
  importScripts(m.ort + 'ort.wasm.min.js'); ort.env.wasm.wasmPaths = m.ort; ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.min(4, navigator.hardwareConcurrency || 1) : 1; BASE = m.base; VD = m.vd;
  let got = 0; const on = n => { got += n; postMessage({ t: 'prog', got, all: m.all }) };
  [cfg, idx] = await Promise.all([js(BASE + (m.od||'') + 'tts.json'), js(BASE + (m.od||'') + 'unicode_indexer.json')]);
  const S = {}; for (const [k, f] of [['dp', 'duration_predictor'], ['te', 'text_encoder'], ['ve', 'vector_estimator'], ['vo', 'vocoder']]) { const b = await get(BASE + (m.od||'') + f + '.onnx', on); S[k] = await ort.InferenceSession.create(new Uint8Array(b), { executionProviders: ['wasm'], graphOptimizationLevel: 'all' }) }
  M = S; postMessage({ t: 'ready' }); next() }
const style = async v => ST[v] || (ST[v] = js(BASE + VD + v + '.json').then(j => { const f = x => new ort.Tensor('float32', new Float32Array(x.data.flat(Infinity)), x.dims); return { ttl: f(j.style_ttl), dp: f(j.style_dp) } }));
const prep = t => { t = t.normalize('NFKD').replace(/[–‑—]/g, '-').replace(/[_\[\]|\/#→←]/g, ' ').replace(/ ([,.!?;:'])/g, '$1').replace(/\s+/g, ' ').trim(); if (!/[.!?;:,'")\]}…]$/.test(t)) t += '.'; return '<ko>' + t + '</ko>' };
const cut = t => { const o = []; let c = ''; for (const s of t.split(/(?<=[.!?])\s+/)) { if (c && c.length + s.length > 90) { o.push(c); c = '' } c += (c ? ' ' : '') + s } if (c) o.push(c); return o };
async function say(m) {
  const t0 = performance.now(), P = []; for (const x of cut(m.text)) P.push(await one({ ...m, text: x })); const sr = cfg.ae.sample_rate, gap = Math.round(sr * .18), a = new Float32Array(P.reduce((n, p) => n + p.length + gap, 0)); let o = 0; for (const p of P) { a.set(p, o); o += p.length + gap }
  postMessage({ t: 'wav', id: m.id, buf: a.buffer, sr, ms: Math.round(performance.now() - t0) }, [a.buffer]) }
async function one(m) {
  const s = await style(m.voice), T = ort.Tensor, tx = prep(m.text), n = tx.length, ids = new BigInt64Array(n), F = Float32Array;
  for (let i = 0; i < n; i++) { const c = tx.charCodeAt(i); ids[i] = BigInt(c < idx.length ? idx[c] : -1) }
  const ti = new T('int64', ids, [1, n]), tm = new T('float32', new F(n).fill(1), [1, 1, n]);
  const du = (await M.dp.run({ text_ids: ti, style_dp: s.dp, text_mask: tm })).duration.data[0] / m.speed, sr = cfg.ae.sample_rate, wl = Math.floor(du * sr), ch = cfg.ae.base_chunk_size * cfg.ttl.chunk_compress_factor, L = Math.ceil(wl / ch), D = cfg.ttl.latent_dim * cfg.ttl.chunk_compress_factor;
  const te = (await M.te.run({ text_ids: ti, style_ttl: s.ttl, text_mask: tm })).text_emb, lm = new T('float32', new F(L).fill(1), [1, 1, L]);
  let x = new F(D * L); for (let i = 0; i < x.length; i++) x[i] = Math.sqrt(-2 * Math.log(Math.max(1e-4, Math.random()))) * Math.cos(2 * Math.PI * Math.random());
  for (let k = 0; k < m.steps; k++) x = (await M.ve.run({ noisy_latent: new T('float32', x, [1, D, L]), text_emb: te, style_ttl: s.ttl, latent_mask: lm, text_mask: tm, current_step: new T('float32', new F([k]), [1]), total_step: new T('float32', new F([m.steps]), [1]) })).denoised_latent.data;
  const w = (await M.vo.run({ latent: new T('float32', x, [1, D, L]) })).wav_tts.data, a = new F(w.subarray(0, wl)); return a }
async function next() { if (run || !M) return; run = 1; while (q.length) { const m = q.shift(); try { await say(m) } catch (e) { postMessage({ t: 'fail', id: m.id, m: String(e && e.message || e) }) } } run = 0 }
onmessage = e => { const m = e.data; if (m.t === 'init') init(m).catch(x => postMessage({ t: 'err', m: String(x && x.message || x) })); else if (m.t === 'say') { q.push(m); next() } else if (m.t === 'clear') q = [] };
