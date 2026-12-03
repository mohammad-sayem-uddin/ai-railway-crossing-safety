/* Pure clock/geometry contracts shared by the browser and Node regression tests. */
(function (root) {
  'use strict';
  function cameraTime(eventTime, offset, duration, origin = 0) {
    const local = eventTime - offset;
    return {
      phase: local < -1e-9 ? 'WAITING' : local >= duration - 1e-9 ? 'ENDED' : 'ACTIVE',
      time: Math.max(0, Math.min(Math.max(0, duration - 0.001), local)),
      sourcePTS: origin + local,
    };
  }
  function correction(actual, expected, speed = 1, force = false) {
    const drift = expected - actual;
    if (force || Math.abs(drift) > 0.18) return { seek: expected, rate: speed, drift };
    const factor = Math.abs(drift) < 0.035 ? 1 : Math.max(0.96, Math.min(1.04, 1 + drift * 0.25));
    return { seek: null, rate: speed * factor, drift };
  }
  function latest(rows, time, key = 'timestamp_s', maxAge = Infinity) {
    let lo = 0, hi = rows.length - 1, found = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (Number(rows[mid][key]) <= time + 1e-7) { found = mid; lo = mid + 1; }
      else hi = mid - 1;
    }
    return found >= 0 && time - Number(rows[found][key]) <= maxAge ? rows[found] : null;
  }
  function contain(width, height, sourceWidth, sourceHeight) {
    const scale = Math.min(width / sourceWidth, height / sourceHeight);
    return { scale, x: (width - sourceWidth * scale) / 2, y: (height - sourceHeight * scale) / 2 };
  }
  class Clock {
    constructor(now = () => performance.now()) { this.now = now; this.time = 0; this.anchor = now(); this.playing = false; this.speed = 1; }
    read() { return this.time + (this.playing ? (this.now() - this.anchor) * this.speed / 1000 : 0); }
    seek(time) { this.time = Math.max(0, time); this.anchor = this.now(); }
    pause() { this.seek(this.read()); this.playing = false; }
    play() { this.anchor = this.now(); this.playing = true; }
    rate(speed) { this.seek(this.read()); this.speed = speed; }
  }
  const api = { cameraTime, correction, latest, contain, Clock };
  root.ReplaySync = api;
  if (typeof module !== 'undefined') module.exports = api;
})(typeof window === 'undefined' ? globalThis : window);