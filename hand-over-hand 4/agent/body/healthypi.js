// Live body data from a HealthyPi sensor over USB (it shows up as a serial port).
// NOT TESTED WITH A SENSOR YET.
//
// The packet layout below follows ProtoCentral's published format for earlier
// HealthyPi boards (frames start with 0x0A 0xFA, then payload length, then
// ECG, respiration and PPG values). The HealthyPi Move may use a different layout:
// check it against the code the team used live on the website, and change LAYOUT.
//
// Usage: HEALTHYPI_PORT=/dev/tty.usbmodemXXXX npm start
//        (list ports with:  ls /dev/tty.usb*)
// Needs:  npm install serialport

export const LAYOUT = {
  sampleRate: 125,              // samples per second (check for your device)
  baudRate: 115200,
  header: [0x0a, 0xfa],
  footer: 0x0b,
  fields: {                     // byte offsets inside the payload
    ecg:   { offset: 1, type: 'int16' },
    resp:  { offset: 3, type: 'int16' },
    ppgIr: { offset: 5, type: 'int32' },
  },
  beatSignal: 'ppgIr',          // which signal to find heartbeats in
};

const KEEP_SECONDS = 300;       // how much history to keep

export class HealthyPi {
  constructor(path) {
    this.path = path;
    this.samples = [];          // { time, ecg, resp, ppgIr }
    this.beats = [];            // times of detected heartbeats (s)
    this.buffer = Buffer.alloc(0);
    this.start = Date.now();
  }

  async open() {
    const { SerialPort } = await import('serialport');
    this.port = new SerialPort({ path: this.path, baudRate: LAYOUT.baudRate });
    this.port.on('data', (chunk) => this.receive(chunk));
    console.log('HealthyPi: reading from', this.path);
  }

  // Collect bytes and cut them into frames
  receive(chunk) {
    this.buffer = Buffer.concat([this.buffer, chunk]);
    while (this.buffer.length >= 5) {
      const start = this.buffer.indexOf(Buffer.from(LAYOUT.header));
      if (start < 0) { this.buffer = Buffer.alloc(0); return; }
      const length = this.buffer.readUInt16LE(start + 2);
      const end = start + 4 + length;
      if (this.buffer.length < end + 1) { this.buffer = this.buffer.subarray(start); return; }
      this.readFrame(this.buffer.subarray(start + 4, end));
      this.buffer = this.buffer.subarray(end + 1);
    }
  }

  readFrame(payload) {
    const read = ({ offset, type }) =>
      type === 'int16' ? payload.readInt16LE(offset) : payload.readInt32LE(offset);
    const sample = { time: this.samples.length / LAYOUT.sampleRate };
    for (const [name, field] of Object.entries(LAYOUT.fields)) {
      if (payload.length >= field.offset + (field.type === 'int16' ? 2 : 4)) sample[name] = read(field);
    }
    this.samples.push(sample);
    this.findBeat();
    const max = KEEP_SECONDS * LAYOUT.sampleRate;
    if (this.samples.length > max * 1.2) this.samples.splice(0, this.samples.length - max);
  }

  // A heartbeat = the signal rises above a moving threshold, at least 0.3 s after the last beat
  findBeat() {
    const n = this.samples.length, win = 2 * LAYOUT.sampleRate;
    if (n < win) return;
    const recent = this.samples.slice(n - win).map((s) => s[LAYOUT.beatSignal]);
    const lo = Math.min(...recent), hi = Math.max(...recent);
    const threshold = lo + 0.6 * (hi - lo);
    const now = this.samples[n - 1].time;
    const prev = recent[recent.length - 2], cur = recent[recent.length - 1];
    const last = this.beats[this.beats.length - 1] ?? -1;
    if (prev < threshold && cur >= threshold && now - last > 0.3) this.beats.push(now);
  }

  // The last `seconds` of data, in the same shape as every other body source
  recent(seconds = 60) {
    const end = this.samples.at(-1)?.time ?? 0, from = end - seconds;
    const t = this.beats.filter((b) => b >= from);
    const rr = t.map((b, i) => (i === 0 ? b - (this.beats[this.beats.indexOf(b) - 1] ?? b) : b - t[i - 1]));
    const step = Math.round(0.25 * LAYOUT.sampleRate);
    const raw = this.samples.filter((s) => s.time >= from).filter((_, i) => i % step === 0).map((s) => s.resp ?? 0);
    const lo = Math.min(...raw), hi = Math.max(...raw), mid = (lo + hi) / 2, half = (hi - lo) / 2 || 1;
    const resp = raw.map((v) => (v - mid) / half);
    return {
      t: t.map((b) => +(b - from).toFixed(3)), rr: rr.slice(1), resp,
      mv: new Array(Math.ceil(seconds * 2)).fill(1),   // movement: not read yet (IMU), placeholder
      eda: new Array(Math.ceil(seconds * 2)).fill(0),  // skin conductance: not read yet, placeholder
      typical: { mv0: 1 },
    };
  }
}
