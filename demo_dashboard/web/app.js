'use strict';
const $ = id => document.getElementById(id);
const S = window.ReplaySync;
const state = { catalog: null, event: null, players: [], mode: 'compare', muted: true,
  clock: new S.Clock(), ready: false, busy: false, lastSync: 0, drift: 0, corrections: 0 };
function fmt(t) { return `${String(Math.floor(t / 60)).padStart(2, '0')}:${(t % 60).toFixed(1).padStart(4, '0')}`; }
function error(message) { $('errorBox').hidden = !message; $('errorBox').textContent = message; }
function activePlayers() { return state.players.filter(p => state.mode === 'compare' || p.event === state.event); }
function duration() { return Math.max(...activePlayers().map(p => p.event.duration_s)); }
function mapping(player, time) {
  const camera = player.event.cameras[player.camera];
  return S.cameraTime(time, camera.offset_s, camera.duration_s, camera.pts_origin_s || 0);
}
function waitEvent(video, name, timeout = 20000) {
  return new Promise((resolve, reject) => {
    const done = () => { clearTimeout(timer); video.removeEventListener(name, done); resolve(); };
    const timer = setTimeout(() => { video.removeEventListener(name, done); reject(new Error(`Timed out waiting for video ${name}`)); }, timeout);
    video.addEventListener(name, done, { once: true });
  });
}
async function position(player, time) {
  const map = mapping(player, time), video = player.video;
  video.pause();
  if (Math.abs(video.currentTime - map.time) > 0.005) {
    const completed = waitEvent(video, 'seeked');
    video.currentTime = map.time;
    await completed;
  }
  player.presentedTime = video.currentTime;
}
function audioSelection() {
  for (const player of state.players) {
    player.video.muted = state.muted || player.camera !== 'front' || player.event.event_id !== $('audioSource').value;
  }
  $('muteBtn').textContent = state.muted ? 'Unmute' : 'Mute';
}
function pauseAll() {
  state.clock.pause();
  state.players.forEach(p => p.video.pause());
  update();
}
async function resumePlayers() {
  const time = state.clock.read();
  const eligible = activePlayers().filter(p => mapping(p, time).phase === 'ACTIVE');
  await Promise.all(eligible.map(p => { p.video.playbackRate = state.clock.speed; return p.video.play(); }));
}
async function playAll() {
  if (!state.ready || state.busy) return;
  state.busy = true; error('');
  try {
    const t = state.clock.read() >= duration() ? 0 : state.clock.read();
    state.clock.pause(); state.clock.seek(t);
    await Promise.all(activePlayers().map(p => position(p, t)));
    await resumePlayers(); state.clock.play();
  } catch (exc) { pauseAll(); error(`Playback could not start: ${exc.message}`); }
  finally { state.busy = false; update(); }
}
async function seekAll(time, resume = state.clock.playing) {
  if (!state.ready || state.busy) return;
  state.busy = true; pauseAll();
  state.clock.seek(Math.max(0, Math.min(duration(), time)));
  try {
    await Promise.all(activePlayers().map(p => position(p, state.clock.read())));
    if (resume) { await resumePlayers(); state.clock.play(); }
    error('');
  } catch (exc) { error(`Seek could not complete: ${exc.message}`); }
  finally { state.busy = false; update(); }
}
function sample(event, time) { return S.latest(event.samples, Math.min(time, event.duration_s)) || {}; }
function visionRow(event, camera, localTime) {
  const origin = event.cameras[camera].pts_origin_s || 0;
  return S.latest(event.predictions[camera], localTime + origin, 'timestamp_s', 0.235);
}
function drawOverlay(player) {
  const { video, canvas, event, camera } = player;
  const rect = video.getBoundingClientRect(), ratio = window.devicePixelRatio || 1;
  const width = Math.max(1, Math.round(rect.width * ratio)), height = Math.max(1, Math.round(rect.height * ratio));
  if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
  const ctx = canvas.getContext('2d'); ctx.clearRect(0, 0, width, height);
  const map = mapping(player, state.clock.read());
  player.slate.hidden = map.phase === 'ACTIVE';
  player.slate.textContent = map.phase === 'WAITING' ? `WAITING · camera starts at +${event.cameras[camera].offset_s.toFixed(4)}s` : 'ENDED · END OF RECORDING';
  if (map.phase !== 'ACTIVE') { player.stamp.textContent = `${map.phase} · no active source frame or prediction`; return; }
  if (video.seeking) { player.stamp.textContent = 'SEEKING · aligning decoded source frame'; return; }
  const local = player.presentedTime ?? video.currentTime;
  const row = visionRow(event, camera, local);
  player.stamp.textContent = `source ${local.toFixed(3)}s · prediction ${row ? Number(row.timestamp_s).toFixed(3) + 's' : 'none'}`;
  if (!row) return;
  // Mission 11 coordinates already refer to the upright image; never swap again.
  const [sw, sh] = row.metadata.input_image_size;
  const fit = S.contain(width, height, sw, sh);
  for (const detection of row.detections) {
    const [x1, y1, x2, y2] = detection.bbox_xyxy;
    const x = fit.x + x1 * fit.scale, y = fit.y + y1 * fit.scale;
    const label = `TRAIN ${detection.label.toUpperCase()} ${Number(detection.confidence).toFixed(3)}`;
    ctx.strokeStyle = { front: '#ffad54', side: '#58a6ff', rear: '#d28cff' }[detection.label] || '#fff';
    ctx.lineWidth = 2 * ratio; ctx.strokeRect(x, y, (x2 - x1) * fit.scale, (y2 - y1) * fit.scale);
    ctx.font = `bold ${12 * ratio}px ui-monospace, monospace`;
    const tw = ctx.measureText(label).width + 10 * ratio, top = Math.max(0, y - 20 * ratio);
    ctx.fillStyle = ctx.strokeStyle; ctx.fillRect(x, top, tw, 20 * ratio);
    ctx.fillStyle = '#07111d'; ctx.fillText(label, x + 4 * ratio, top + 14 * ratio);
  }
}
function badge(label, value, on) {
  const node = document.createElement('span'); node.className = `event-badge ${on ? 'detected' : ''}`;
  node.textContent = `${label}: ${value}`; return node;
}
function updateRow(event, time) {
  const row = $(event.event_key), data = sample(event, time), ended = time >= event.duration_s;
  row.querySelector('.event-time').textContent = ended ? `ENDED · ${fmt(event.duration_s)}` : `Event elapsed ${fmt(time)} / ${fmt(event.duration_s)}`;
  row.classList.toggle('train-detected', !ended && !!data.fusion_decision);
  const horn = data.horn_probability == null ? 'no completed window' : `${Number(data.horn_probability).toFixed(3)} @ ${Number(data.horn_window_end).toFixed(2)}s`;
  const status = row.querySelector('.event-status'); status.replaceChildren(
    badge('Front vision', ended ? 'ENDED' : data.front_detected ? 'DETECTED' : 'no detection', !ended && data.front_detected),
    badge('Back side/rear', ended ? 'ENDED' : data.back_detected ? 'DETECTED' : 'no detection', !ended && data.back_detected),
    badge('Horn probability', ended ? 'ENDED' : horn, !ended && data.audio_f6_confirmed),
    badge('F6', ended ? 'ENDED' : data.fusion_decision ? 'TRAIN DETECTED' : 'not confirmed', !ended && data.fusion_decision),
    badge('Gate FSM', `${data.crossing_state || 'IDLE'} / ${data.gate_state || 'OPEN'}${data.replay_state_held ? ' (held replay tick)' : ''}`, false),
    badge('Clearance', 'NOT VERIFIED · NO AUTOMATIC REOPENING', false));
}
function renderDetails(time) {
  if (!state.event || state.mode !== 'single') return;
  const e = state.event, data = sample(e, time), score = data.horn_probability;
  $('audioScore').textContent = score == null ? '—' : Number(score).toFixed(3);
  $('audioState').textContent = score == null ? 'No completed audio window' : `Window ${data.horn_window_start.toFixed(2)}–${data.horn_window_end.toFixed(2)}s`;
  $('audioMeter').style.width = `${100 * (score || 0)}%`;
  $('fusionRows').replaceChildren(...[
    ['Front L1', data.front_confirmed], ['Back SR L1', data.back_confirmed],
    ['Audio 0.75, k=2', data.audio_f6_confirmed], ['Vision-only', data.vision_decision],
    ['F6 combined', data.fusion_decision],
  ].map(([label, on]) => badge(label, on ? 'YES' : 'NO', on)));
  $('gateState').textContent = `${data.crossing_state || 'IDLE'} / ${data.gate_state || 'OPEN'}`;
  $('gateRows').textContent = `Rule ${data.rule_id || 'NONE'} · angle ${Number(data.gate_angle_deg ?? 90).toFixed(1)}° · CLEARANCE NOT VERIFIED`;
}
function update() {
  if (!state.ready) return;
  const time = Math.min(state.clock.read(), duration());
  $('timeline').value = time; $('timeReadout').textContent = fmt(time);
  $('syncReadout').textContent = `${state.busy ? 'Aligning…' : state.clock.playing ? 'PLAYING' : 'PAUSED'} · active drift ${Math.round(state.drift * 1000)} ms · corrections ${state.corrections}`;
  for (const event of state.catalog.events) updateRow(event, Math.min(time, event.duration_s));
  activePlayers().forEach(drawOverlay); renderDetails(time);
}
function monitor(now) {
  if (state.ready && state.clock.playing && !state.busy) {
    const t = state.clock.read();
    if (t >= duration()) { state.clock.seek(duration()); pauseAll(); }
    else if (now - state.lastSync > 100) {
      state.lastSync = now; state.drift = 0;
      for (const player of activePlayers()) {
        const map = mapping(player, t), v = player.video;
        if (map.phase !== 'ACTIVE') { v.pause(); continue; }
        const fix = S.correction(v.currentTime, map.time, state.clock.speed);
        state.drift = Math.max(state.drift, Math.abs(fix.drift));
        if (!v.seeking && fix.seek !== null) { v.currentTime = fix.seek; state.corrections++; }
        v.playbackRate = fix.rate;
        if (v.paused && !v.seeking) v.play().catch(exc => { pauseAll(); error(exc.message); });
      }
    }
  }
  update(); requestAnimationFrame(monitor);
}
function buildRows() {
  for (const event of state.catalog.events) {
    const row = document.createElement('section'); row.id = event.event_key; row.className = 'event-row card';
    const heading = document.createElement('div'); heading.className = 'event-heading';
    const title = document.createElement('h2'); title.textContent = event.event_id.replace('train_events/', '').toUpperCase();
    const time = document.createElement('strong'); time.className = 'event-time'; heading.append(title, time);
    const calibration = document.createElement('p'); calibration.className = 'calibration';
    calibration.textContent = `${event.recording_session} · ${event.conditions.lighting}/${event.conditions.weather} · t_back = t_event − ${event.sync.back_offset_s.toFixed(4)}s · ±${event.sync.uncertainty_s}s geometry bound (not total clock accuracy)`;
    const grid = document.createElement('div'); grid.className = 'video-grid'; row.append(heading, calibration, grid);
    for (const camera of ['front', 'back']) {
      const pane = document.createElement('article'); pane.className = 'camera-pane';
      const heading = document.createElement('h3'); heading.textContent = `${camera.toUpperCase()} CAMERA`;
      const wrap = document.createElement('div'); wrap.className = 'video-wrap';
      const video = document.createElement('video'); video.playsInline = true; video.preload = 'auto'; video.muted = true;
      video.id = `${event.event_key}_${camera}`; video.src = event.videos[camera];
      const canvas = document.createElement('canvas'), slate = document.createElement('div'); slate.className = 'slate';
      const stamp = document.createElement('small'); stamp.className = 'source-stamp';
      wrap.append(video, canvas, slate); pane.append(heading, wrap, stamp); grid.append(pane);
      const player = { event, camera, video, canvas, slate, stamp, presentedTime: 0 };
      if (video.requestVideoFrameCallback) {
        const frame = (_, metadata) => { player.presentedTime = metadata.mediaTime; drawOverlay(player); video.requestVideoFrameCallback(frame); };
        video.requestVideoFrameCallback(frame);
      } else video.addEventListener('timeupdate', () => { player.presentedTime = video.currentTime; });
      video.addEventListener('error', () => error(`Could not decode ${event.event_id} ${camera}. Run the launcher to prepare private H.264 assets.`));
      video.addEventListener('waiting', () => {
        if (state.clock.playing && !state.busy && mapping(player, state.clock.read()).phase === 'ACTIVE') {
          pauseAll(); error('Playback paused because one camera is buffering. Press PLAY ALL once ready; no clock continues silently.');
        }
      });
      state.players.push(player);
    }
    const info = document.createElement('div'); info.className = 'event-status'; row.append(info); $('playerRows').append(row);
  }
}
function details() {
  const e = state.event;
  $('eventMeta').replaceChildren(...[['Event', e.event_id], ['Session', e.recording_session], ['Conditions', `${e.conditions.lighting}/${e.conditions.weather}`], ['Cameras', 'Front + back only'], ['Aligned union', `${e.duration_s.toFixed(4)}s`], ['Calibration', e.sync.verdict]].map(([label, text]) => badge(label, text, false)));
  $('fusionRule').textContent = `${e.fusion.configuration}. ${e.fusion.rule}`;
  $('timelineNote').textContent = 'Reference annotations are researcher-adopted AI-assisted, not independent human GT.';
  $('markerLabels').replaceChildren(...e.timeline.filter(x => x.time != null).map(x => {
    const b = document.createElement('button'); b.textContent = `${x.label} · ${fmt(x.time)} · ${x.kind}`;
    b.onclick = () => seekAll(Number(x.time)); return b;
  }));
  $('markers').replaceChildren();
  $('audioChart').replaceChildren(...e.predictions.audio.map(x => {
    const b = document.createElement('i'); b.className = 'bar'; b.style.height = `${Math.max(3, x.horn_confidence * 100)}%`; b.title = `${x.start_sec}–${x.end_sec}s: ${x.horn_confidence}`; return b;
  }));
  $('provenance').replaceChildren(...Object.entries({
    'Replay': e.provenance.label, 'Manifest': e.provenance.manifest,
    'Front source': e.source_provenance.front, 'Back source': e.source_provenance.back,
    'Fusion rule scope': e.fusion.configuration, 'Reference qualification': e.provenance.qualification,
  }).flatMap(([label, text]) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = label; dd.textContent = text; return [dt, dd]; }));
}
async function changeMode(mode) {
  pauseAll(); state.mode = mode; $('modeSelect').value = mode;
  document.body.classList.toggle('compare-mode', mode === 'compare');
  for (const e of state.catalog.events) $(e.event_key).hidden = mode === 'single' && e !== state.event;
  $('eventSelect').disabled = mode === 'compare';
  $('timeline').max = duration(); details(); await seekAll(0, false);
}
async function fullscreen() {
  document.body.classList.toggle('theater');
  try { if (!document.fullscreenElement) await $('presentation').requestFullscreen(); else await document.exitFullscreen(); }
  catch (_) { error('Native fullscreen unavailable; theater layout remains active.'); }
}
async function init() {
  const response = await fetch('/api/events');
  if (!response.ok) throw new Error(await response.text());
  state.catalog = await response.json(); state.event = state.catalog.events[0];
  for (const e of state.catalog.events) { const option = document.createElement('option'); option.value = e.event_id; option.textContent = e.event_id; $('eventSelect').append(option); }
  buildRows();
  await Promise.all(state.players.map(p => p.video.readyState >= 1 ? Promise.resolve() : waitEvent(p.video, 'loadedmetadata', 45000)));
  state.ready = true; audioSelection(); await changeMode('compare');
  $('playBtn').onclick = playAll; $('pauseBtn').onclick = pauseAll;
  $('restartBtn').onclick = () => seekAll(0, false);
  $('timeline').oninput = () => seekAll(Number($('timeline').value));
  $('speed').onchange = () => { state.clock.rate(Number($('speed').value)); activePlayers().forEach(p => { p.video.playbackRate = state.clock.speed; }); update(); };
  $('modeSelect').onchange = () => changeMode($('modeSelect').value);
  $('eventSelect').onchange = () => { state.event = state.catalog.events.find(e => e.event_id === $('eventSelect').value); changeMode('single'); };
  $('muteBtn').onclick = () => { state.muted = !state.muted; audioSelection(); };
  $('audioSource').onchange = audioSelection; $('fullscreenBtn').onclick = fullscreen;
  $('demoBtn').onclick = async () => { await changeMode('compare'); document.body.classList.add('theater'); await playAll(); };
  window.demoReplay = { state, seekAll, playAll, pauseAll, changeMode, mapping };
  requestAnimationFrame(monitor);
}
init().catch(exc => { error(`Dashboard initialization failed: ${exc.message}`); $('syncReadout').textContent = 'LOAD FAILED'; });