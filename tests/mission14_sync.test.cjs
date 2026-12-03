const { test } = require('node:test');
const assert = require('node:assert/strict');
const { cameraTime, correction, latest, contain, Clock } = require('../demo_dashboard/web/sync.js');

test('calibrated positive offset direction, coverage, source PTS', () => {
  assert.equal(cameraTime(0, 4.1867, 30.202).phase, 'WAITING');
  assert.equal(cameraTime(10, 4.1867, 30.202).time, 5.8133);
  assert.ok(Math.abs(cameraTime(10, 3.278, 73.237).time - 6.722) < 1e-9);
  assert.equal(cameraTime(34.3887, 4.1867, 30.202).phase, 'ENDED');
  assert.equal(cameraTime(5, -1, 10, 2).sourcePTS, 8);
});
test('bounded rate correction, hard resync, speed changes', () => {
  assert.equal(correction(10, 10.02).rate, 1);
  assert.ok(correction(10, 10.1).rate <= 1.04);
  assert.equal(correction(10, 10.3).seek, 10.3);
  assert.equal(correction(10, 10.3, 2).rate, 2);
  assert.equal(correction(10, 10, 0.5, true).seek, 10);
});
test('pause/resume, repeated seek, restart and rate keep common elapsed timeline', () => {
  let now = 0; const c = new Clock(() => now);
  c.play(); now = 1000; assert.equal(c.read(), 1);
  c.pause(); now = 5000; assert.equal(c.read(), 1);
  c.play(); now = 6000; assert.equal(c.read(), 2);
  c.rate(2); now = 7000; assert.equal(c.read(), 4);
  for (const t of [15, 1, 60, 9, 0]) {
    c.seek(t); assert.equal(c.read(), t);
    assert.ok(Math.abs(cameraTime(t, 4.1867, 30.202).time - Math.max(0, Math.min(30.201, t - 4.1867))) < 1e-6);
  }
});
test('no future audio window, no stale boxes; absent detections clear', () => {
  const rows = [{timestamp_s: 0, detections: [1]}, {timestamp_s: .2, detections: []}];
  assert.equal(latest(rows, -.1), null);
  assert.deepEqual(latest(rows, .21).detections, []);
  assert.equal(latest(rows, 1, 'timestamp_s', .235), null);
  assert.equal(latest([{end_sec: 1}], .9, 'end_sec'), null);
});
test('upright portrait letterbox geometry is invariant under fullscreen scaling', () => {
  const a = contain(640, 360, 1080, 1920), b = contain(1280, 720, 1080, 1920);
  assert.equal(a.y, 0); assert.equal(a.x, 218.75);
  assert.equal(b.scale, a.scale * 2); assert.equal(b.x, a.x * 2);
});