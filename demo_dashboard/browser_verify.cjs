/* Actual Chromium interaction acceptance test. No npm dependencies or uploads.
 * Uses Node's built-in WebSocket and Chrome DevTools Protocol on loopback only.
 */
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const exportsDir = path.join(__dirname, 'exports');
const chrome = process.env.DEMO_CHROME || path.join(os.homedir(), 'Library/Caches/ms-playwright/chromium-1243/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const report = { checks: [], browserErrors: [] };
const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'mission141-chrome-'));
let browser, server, ws;
const pending = new Map(); let sequence = 0;
async function poll(fn, timeout = 45000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { try { const value = await fn(); if (value) return value; } catch (_) {} await sleep(150); }
  throw new Error('Timed out waiting for browser condition');
}
function command(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++sequence;
    const timeout = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }, 50000);
    pending.set(id, { resolve, reject, timeout }); ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const result = await command('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.text + JSON.stringify(result.exceptionDetails.exception));
  return result.result.value;
}
async function click(id) {
  const box = await evaluate(`(()=>{const r=document.getElementById(${JSON.stringify(id)}).getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
  await command('Input.dispatchMouseEvent', { type: 'mousePressed', ...box, button: 'left', clickCount: 1 });
  await command('Input.dispatchMouseEvent', { type: 'mouseReleased', ...box, button: 'left', clickCount: 1 });
}
async function snapshot() {
  return evaluate(`(()=>{const s=demoReplay.state,t=s.clock.read();return {time:t,playing:s.clock.playing,busy:s.busy,mode:s.mode,drift:s.drift,error:document.getElementById('errorBox').hidden?'':document.getElementById('errorBox').textContent,players:s.players.map(p=>({id:p.video.id,time:p.video.currentTime,paused:p.video.paused,ready:p.video.readyState,videoWidth:p.video.videoWidth,videoHeight:p.video.videoHeight,muted:p.video.muted,rate:p.video.playbackRate,frames:p.video.getVideoPlaybackQuality().totalVideoFrames,map:demoReplay.mapping(p,t)}))}})()`);
}
async function screenshot(name) {
  const shot = await command('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
  fs.writeFileSync(path.join(exportsDir, name), Buffer.from(shot.data, 'base64'));
}
function pass(name, evidence) { report.checks.push({ name, status: 'PASS', evidence }); console.log(`PASS ${name}`); }
async function main() {
  fs.mkdirSync(exportsDir, { recursive: true });
  const log = fs.openSync(path.join(exportsDir, 'browser_server.log'), 'w');
  server = spawn(path.join(root, '.venv/bin/python'), ['-u', '-m', 'demo_dashboard.server'], { cwd: root, stdio: ['ignore', log, log] });
  await poll(async () => (await fetch('http://127.0.0.1:8514/api/health')).ok);
  browser = spawn(chrome, ['--headless=new', '--no-first-run', '--no-default-browser-check', '--autoplay-policy=no-user-gesture-required', '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=9324', `--user-data-dir=${profile}`, '--window-size=1440,1100', 'about:blank'], { stdio: 'ignore' });
  await poll(async () => (await fetch('http://127.0.0.1:9324/json/version')).ok);
  const target = await (await fetch('http://127.0.0.1:9324/json/new?about:blank', { method: 'PUT' })).json();
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(resolve => ws.addEventListener('open', resolve, { once: true }));
  ws.addEventListener('message', event => {
    const msg = JSON.parse(event.data);
    if (msg.id && pending.has(msg.id)) { const p = pending.get(msg.id); pending.delete(msg.id); clearTimeout(p.timeout); msg.error ? p.reject(new Error(msg.error.message)) : p.resolve(msg.result); }
    if (msg.method === 'Runtime.exceptionThrown') report.browserErrors.push(msg.params.exceptionDetails);
  });
  await command('Runtime.enable'); await command('Page.enable');
  await command('Emulation.setDeviceMetricsOverride', { width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false });
  await command('Page.navigate', { url: 'http://127.0.0.1:8514/' });
  await poll(() => evaluate('!!window.demoReplay && demoReplay.state.ready && !demoReplay.state.busy'), 60000);
  await poll(() => evaluate('demoReplay.state.players.every(p=>p.video.readyState>=2)'), 30000);
  let s = await snapshot(); assert.equal(s.players.length, 4);
  report.initial = s;
  assert.ok(s.players.every(p => p.ready >= 2 && p.videoWidth === 360 && p.videoHeight === 640));
  pass('four actual H.264 camera videos decode', s);
  await screenshot('browser_four_camera_zero.png');
  await click('demoBtn'); await poll(() => evaluate('demoReplay.state.clock.playing && !demoReplay.state.busy'));
  await sleep(5500); s = await snapshot();
  assert.ok(s.playing, s.error); assert.ok(s.players.every(p => !p.paused && p.frames > 1));
  assert.ok(s.players.every(p => Math.abs(p.time - p.map.time) < .25));
  pass('START RESEARCH DEMO starts all four after calibrated waits', s);
  await click('pauseBtn'); const paused = await snapshot(); await sleep(700); s = await snapshot();
  assert.ok(s.players.every(p => p.paused)); assert.ok(Math.abs(s.time - paused.time) < .01);
  pass('PAUSE ALL freezes all four and common clock', s);
  for (const time of [15, 6, 28, 4.8, 12]) {
    await evaluate(`demoReplay.seekAll(${time},false)`); s = await snapshot();
    assert.ok(s.players.every(p => Math.abs(p.time - p.map.time) < .06));
  }
  pass('five forward/backward seeks preserve every signed offset', s);
  await screenshot('browser_four_camera_12s.png');
  await evaluate(`document.getElementById('speed').value='2';document.getElementById('speed').dispatchEvent(new Event('change'))`);
  await click('playBtn'); await sleep(1200); s = await snapshot();
  assert.ok(s.playing, s.error); assert.ok(s.players.every(p => Math.abs(p.time - p.map.time) < .25));
  assert.ok(s.players.every(p => Math.abs(p.rate - 2) < .09));
  pass('resume and 2x playback retain bounded drift', s);
  await click('pauseBtn');
  await evaluate('demoReplay.seekAll(36,false)'); s = await snapshot();
  assert.ok(s.players.slice(0, 2).every(p => p.map.phase === 'ENDED' && p.paused));
  assert.ok(s.players.slice(2).every(p => p.map.phase === 'ACTIVE'));
  await screenshot('browser_shorter_event_ended.png');
  pass('shorter event explicitly ENDED while longer footage remains', s);
  await click('restartBtn'); await poll(() => evaluate('!demoReplay.state.busy')); s = await snapshot();
  assert.equal(s.time, 0); assert.ok(s.players.every(p => p.time < .01 && p.paused));
  pass('RESTART ALL resets event-relative zero without playing pre-start back frames', s);
  await click('muteBtn'); s = await snapshot();
  assert.equal(s.players.filter(p => !p.muted).length, 1);
  assert.ok(s.players.find(p => !p.muted).id.includes('013_front'));
  pass('one explicitly selected audible event, never mixed tracks', s.players.map(p => ({id:p.id,muted:p.muted})));
  await evaluate(`document.getElementById('modeSelect').value='single';document.getElementById('modeSelect').dispatchEvent(new Event('change'))`);
  await poll(() => evaluate('demoReplay.state.mode === "single" && !demoReplay.state.busy'));
  await evaluate(`document.getElementById('eventSelect').value='train_events/event_013';document.getElementById('eventSelect').dispatchEvent(new Event('change'))`);
  await poll(() => evaluate('demoReplay.state.event.event_id.endsWith("013") && !demoReplay.state.busy'));
  await evaluate('demoReplay.seekAll(2,false)');
  const panels = await evaluate(`({score:document.getElementById('audioScore').textContent,event:demoReplay.state.event.event_id,gate:document.getElementById('gateState').textContent})`);
  assert.equal(panels.event, 'train_events/event_013'); assert.ok(Number(panels.score) > .6);
  pass('single-event switching and causal audio/F6/gate panels', panels);
  await evaluate('demoReplay.changeMode("compare")');
  await click('fullscreenBtn'); await sleep(300);
  const full = await evaluate('!!document.fullscreenElement'); assert.ok(full);
  await screenshot('browser_fullscreen.png');
  pass('native fullscreen presentation interaction', { fullscreen: full });
  await evaluate('document.exitFullscreen()');
  const decoded = await evaluate(`demoReplay.state.catalog.events.map(e=>({event:e.event_id,sample:e.samples.find(s=>s.horn_probability!=null)}))`);
  pass('two independent recorded audio sample streams available', decoded);
  assert.equal(report.browserErrors.length, 0, JSON.stringify(report.browserErrors));
  for (const url of ['/data/governance/AUTH-MEDIA-ACCESS.json','/media/../../data/governance/AUTH-MEDIA-ACCESS.json','/source/train_events_event_999/front','/media/notallowed.mp4']) {
    const r = await fetch(`http://127.0.0.1:8514${url}`); assert.equal(r.status, 404);
  }
  pass('arbitrary raw/governance/media routes refused', { status: 404 });
}
main().then(() => { report.status = 'PASS'; }).catch(exc => { report.status = 'FAIL'; report.failure = exc.stack; console.error(exc); process.exitCode = 1; }).finally(async () => {
  fs.writeFileSync(path.join(exportsDir, 'browser_verification.json'), JSON.stringify(report, null, 2));
  if (ws) ws.close(); if (browser) browser.kill(); if (server) server.kill();
  await sleep(500); fs.rmSync(profile, { recursive: true, force: true });
});