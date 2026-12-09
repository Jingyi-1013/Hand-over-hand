// Simulated body recordings. Not anyone's data: generated from a few numbers.
// Output has the same shape as every other body source:
//   t    time of each heartbeat (s)
//   rr   gap before that beat (s)
//   resp chest breathing every 0.25 s, about -1 (out) .. +1 (in)
//   mv   body movement every 0.5 s
//   eda  skin conductance every 0.5 s (microsiemens)

export const PROFILES = {
  calm:          { heartRate: 63, breathsPerMin: 16, movement: 0.006, eda: 2.0 },
  active:        { heartRate: 90, breathsPerMin: 12, movement: 0.016, eda: 4.0 },
  slowBreathing: { heartRate: 64, breathsPerMin: 6,  movement: 0.005, eda: 2.0 },
};

// Small repeatable random numbers, so the same profile always gives the same recording
function randomGenerator(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

export function simulate(profileName, seconds = 300, seed = 1) {
  const p = PROFILES[profileName];
  if (!p) throw new Error('Unknown profile: ' + profileName);
  const rand = randomGenerator(seed);
  const breathHz = p.breathsPerMin / 60;

  // Breathing: a sine wave whose speed drifts a little
  const resp = [];
  let phase = 0;
  for (let i = 0; i < seconds * 4; i++) {
    phase += 2 * Math.PI * breathHz * 0.25 * (0.9 + 0.2 * rand());
    resp.push(Math.sin(phase));
  }

  // Heartbeats: the gap between beats is a little shorter breathing in and
  // longer breathing out (a well-known effect), plus some randomness
  const t = [], rr = [];
  let time = 0;
  const meanGap = 60 / p.heartRate;
  while (true) {
    const breath = resp[Math.min(resp.length - 1, Math.floor(time / 0.25))];
    const gap = meanGap - 0.04 * breath + 0.02 * (rand() - 0.5);
    time += gap;
    if (time > seconds) break;
    t.push(+time.toFixed(3));
    rr.push(+gap.toFixed(3));
  }

  // Movement and skin conductance
  const mv = [], eda = [];
  let level = p.eda;
  for (let i = 0; i < seconds * 2; i++) {
    mv.push(+(p.movement * (0.5 + rand())).toFixed(5));
    level += 0.01 * (rand() - 0.5);
    eda.push(+level.toFixed(3));
  }

  return { t, rr, resp, mv, eda, typical: { mv0: PROFILES.calm.movement } };
}
