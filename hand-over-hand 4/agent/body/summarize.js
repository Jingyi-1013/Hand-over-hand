// Turn a body recording into a few numbers a person (or an agent) can read.
// Works for any source: simulated, a file, or the HealthyPi sensor.

function mean(a) { return a.reduce((s, v) => s + v, 0) / a.length; }
function percentile(a, p) {
  const s = [...a].sort((x, y) => x - y);
  return s[Math.min(s.length - 1, Math.round((p / 100) * (s.length - 1)))];
}

export function summarize(rec) {
  const minutes = (rec.resp.length * 0.25) / 60;
  let breaths = 0, wasOut = rec.resp[0] < -0.1;
  for (const v of rec.resp) {
    if (v < -0.1) wasOut = true;
    if (v > 0.1 && wasOut) { breaths++; wasOut = false; }
  }
  const typicalMove = rec.typical?.mv0 ?? percentile(rec.mv, 50);
  const usualHeartRate = rec.typical?.rr0 ? +(60 / rec.typical.rr0).toFixed(1) : null;
  return {
    usualHeartRate,                                                                // this person's usual resting rate, if known
    heartRate: +(60 / mean(rec.rr)).toFixed(1),                                   // beats per minute
    beatGapSpread: +(percentile(rec.rr, 90) - percentile(rec.rr, 10)).toFixed(3), // seconds, 10th to 90th percentile
    breathsPerMinute: +(breaths / minutes).toFixed(1),
    movement: +(percentile(rec.mv, 50) / typicalMove).toFixed(2),                 // 1.0 = typical
    skinConductanceRange: +(Math.max(...rec.eda) - Math.min(...rec.eda)).toFixed(2),
    seconds: +(rec.resp.length * 0.25).toFixed(0),
  };
}

// The same numbers in words, with what each one means, so a reader (or an agent)
// does not have to guess whether a value is high or low.
export function describe(n) {
  const move =
    n.movement < 0.7 ? 'less than usual' :
    n.movement <= 1.5 ? 'about usual' :
    n.movement <= 2.5 ? 'more than usual' : 'much more than usual';
  const breath =
    n.breathsPerMinute < 10 ? 'slow' :
    n.breathsPerMinute <= 20 ? 'ordinary at rest (about 10-20)' : 'fast';
  const spread =
    n.beatGapSpread < 0.1 ? 'steady' :
    n.beatGapSpread <= 0.2 ? 'somewhat variable' : 'very variable';
  const eda = n.skinConductanceRange < 0.5 ? 'almost unchanged' : 'changes noticeably';
  let heart;
  if (n.usualHeartRate) {
    const d = n.heartRate - n.usualHeartRate;
    const word = Math.abs(d) < 5 ? 'about usual' : Math.abs(d) < 15 ? (d > 0 ? 'higher than usual' : 'lower than usual')
                                                                    : (d > 0 ? 'much higher than usual' : 'much lower than usual');
    heart = `heart rate ${n.heartRate} beats per minute: ${word} (this person's usual resting rate is ${n.usualHeartRate}, a difference of ${d > 0 ? '+' : ''}${d.toFixed(1)})`;
  } else {
    const word = n.heartRate < 60 ? 'slow' : n.heartRate <= 75 ? 'ordinary at rest' : n.heartRate <= 90 ? 'raised' : 'high';
    heart = `heart rate ${n.heartRate} beats per minute: ${word} (a resting adult is usually about 60-100)`;
  }
  return [
    heart,
    `gap between beats varies by ${n.beatGapSpread} s: ${spread}`,
    `breathing ${n.breathsPerMinute} per minute: ${breath}`,
    `movement ${n.movement}: ${move} (1.0 = this person's usual level)`,
    `skin conductance range ${n.skinConductanceRange} microsiemens: ${eda}`,
    `recording length ${n.seconds} s`,
  ].join('\n');
}
