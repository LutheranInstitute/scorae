// TITANIUM ENGINE · code → music
// Part of scoræ · SPDX-License-Identifier: GPL-3.0-only · Yæl Méndez · #opensourceware · Lutheran Institute
// Standalone page: engine/index.html (p5.js vendored in engine/vendor/, no CDN).
// relative-key pivot + zero-sum loop + 0-2-1-2 voice-leading + kick-drop spring · 126 BPM · 2^n grid
// p5.js, no libraries. Press play, then tap the canvas.
const BPM = 126, STEP = 60 / BPM / 4;            // one 16th = 0.119 s
const mtof = m => 440 * Math.pow(2, (m - 69) / 12);

const SECTIONS = {
  verse:  { key: 'E♭ major', chords: [[58,63,67],[58,62,65],[60,63,67],[60,63,67]],
            bass: [39,38,36,36], roots: [3,10,0,0], names: ['E♭','B♭/D','Cm','Cm'] },
  chorus: { key: 'C minor',  chords: [[60,63,68],[58,62,65],[58,62,67],[60,63,67]],
            bass: [44,46,43,48], roots: [8,10,7,0], names: ['A♭','B♭','Gm','Cm'] }
};
SECTIONS.drop = { ...SECTIONS.chorus };
const FORM = ['verse', 'chorus', 'drop'];        // 8 bars each, loops forever
const NAMES = ['C','D♭','D','E♭','E','F','G♭','G','A♭','A','B♭','B'];
const SCALE = [0,2,3,5,7,8,10];                  // the 7 shared notes (3 flats)

let ctx, master, noiseBuf, step = 0, nextT = 0, started = false;
let ui = { t: 0, section: 'verse', chord: 0, energy: 0.2, kick: false }, queue = [];

function setup() { createCanvas(windowWidth, windowHeight); textFont('monospace'); }
function windowResized() { resizeCanvas(windowWidth, windowHeight); }
function touchStarted() { start(); return false; }
function mousePressed() { start(); }

function start() {
  if (started) return;
  ctx = new (window.AudioContext || window.webkitAudioContext)();
  master = ctx.createGain(); master.gain.value = 0.6;
  const comp = ctx.createDynamicsCompressor();
  master.connect(comp); comp.connect(ctx.destination);
  noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
  const d = noiseBuf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  nextT = ctx.currentTime + 0.1; started = true;
}

// ---------- voices ----------
function tone(m, t, dur, type, vol, cutoff = 4000) {
  const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  o.type = type; o.frequency.value = mtof(m);
  f.type = 'lowpass'; f.frequency.value = cutoff;
  g.gain.setValueAtTime(0.0001, t);
  g.gain.exponentialRampToValueAtTime(vol, t + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(f); f.connect(g); g.connect(master);
  o.start(t); o.stop(t + dur + 0.05);
}
function kick(t) {
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.frequency.setValueAtTime(150, t); o.frequency.exponentialRampToValueAtTime(45, t + 0.12);
  g.gain.setValueAtTime(1, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.35);
  o.connect(g); g.connect(master); o.start(t); o.stop(t + 0.4);
}
function noise(t, dur, vol, hp) {
  const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noiseBuf; f.type = 'highpass'; f.frequency.value = hp;
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  s.connect(f); f.connect(g); g.connect(master); s.start(t); s.stop(t + dur + 0.02);
}

// ---------- the score as a function of step ----------
function schedule(s, t) {
  const bar = Math.floor(s / 16), pos = s % 16;
  const secName = FORM[Math.floor(bar / 8) % 3], sec = SECTIONS[secName];
  const barInSec = bar % 8, c = barInSec % 4, chord = sec.chords[c], barLen = STEP * 16;

  // energy spring: verse → kick enters halfway; chorus → kick OUT (stored); drop → release
  const energy = secName === 'verse' ? (barInSec < 4 ? 0.2 : 0.5) : secName === 'chorus' ? 0.35 : 1;
  const kickOn = (secName === 'verse' && barInSec >= 4) || secName === 'drop';

  if (pos === 0) {
    queue.push({ t, section: secName, chord: c, energy, kick: kickOn });
    if (secName !== 'drop') chord.forEach(m => tone(m, t, barLen * 0.95, 'triangle', 0.07, 1800));
    tone(sec.bass[c], t, barLen * 0.9, 'sine', secName === 'chorus' ? 0.12 : 0.25);
  }
  if (pos % 2 === 0) tone(chord[(pos / 2) % 3] + 12, t, 0.12, 'square', 0.035, 1200); // muted pluck
  if (kickOn && pos % 4 === 0) kick(t);
  if (kickOn && pos % 4 === 2) noise(t, 0.05, 0.15, 7000);                           // offbeat hat
  if (secName === 'drop' && pos % 4 === 2) {                                        // pumping stabs
    chord.forEach(m => tone(m + 12, t, STEP * 1.6, 'sawtooth', 0.05, 3000));
    tone(sec.bass[c], t, STEP * 1.5, 'sawtooth', 0.12, 600);
  }
  if (secName === 'chorus' && barInSec === 7) noise(t, 0.08, 0.03 + pos * 0.01, 2000 + pos * 500); // riser
}

// ---------- draw: pitch-class clock + closed path ----------
function draw() {
  background(10);
  if (!started) {
    fill(230, 190, 90); noStroke(); textAlign(CENTER, CENTER); textSize(20);
    text('tap · TITANIUM ENGINE\n126 BPM', width / 2, height / 2); return;
  }
  while (nextT < ctx.currentTime + 0.12) { schedule(step, nextT); nextT += STEP; step++; }
  while (queue.length && queue[0].t <= ctx.currentTime) ui = queue.shift();

  const sec = SECTIONS[ui.section], R = min(width, height) * 0.33, cx = width / 2, cy = height / 2;
  const P = pc => createVector(cx + R * sin(pc / 12 * TWO_PI), cy - R * cos(pc / 12 * TWO_PI));

  // beat pulse (only when the kick is on)
  const beat = 60 / BPM, phase = (ctx.currentTime % beat) / beat;
  noFill(); stroke(230, 190, 90, 80); strokeWeight(1 + ui.energy * 6);
  circle(cx, cy, R * (0.9 + (ui.kick ? (1 - phase) * 0.25 : 0)));

  // 12 pitch classes, scale notes in gold
  textAlign(CENTER, CENTER); textSize(14);
  for (let pc = 0; pc < 12; pc++) {
    const p = P(pc); noStroke();
    fill(SCALE.includes(pc) ? color(230, 190, 90) : 70); circle(p.x, p.y, 10);
    text(NAMES[pc], cx + (p.x - cx) * 1.18, cy + (p.y - cy) * 1.18);
  }

  // closed root path
  stroke(230, 190, 90, 160); strokeWeight(2); noFill(); beginShape();
  sec.roots.forEach(r => { const p = P(r); vertex(p.x, p.y); }); endShape(CLOSE);
  const cur = P(sec.roots[ui.chord]); noStroke(); fill(255);
  circle(cur.x, cur.y, 18 + ui.energy * 14);

  // interval math: minimal signed steps around the loop, always sums to 0
  const r = sec.roots, iv = r.map((a, i) => ((r[(i + 1) % 4] - a + 18) % 12) - 6);
  const sum = iv.reduce((a, b) => a + b, 0);
  fill(230, 190, 90); textSize(16);
  text(`${ui.section.toUpperCase()} · ${sec.key}`, cx, 40);
  textSize(28); fill(255); text(sec.names[ui.chord], cx, cy);
  textSize(14); fill(230, 190, 90);
  text(iv.map(v => (v >= 0 ? '+' : '−') + Math.abs(v)).join(' ') + ` = ${sum}`, cx, height - 60);
  text(`energy ${ui.energy.toFixed(2)} · kick ${ui.kick ? 'ON' : 'OUT'}`, cx, height - 35);
}
