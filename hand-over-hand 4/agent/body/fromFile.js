// Read body recordings from a JSON file of this shape:
//   { "people": { "<id>": { "<task>": { t, rr, resp, mv, eda }, "_": { mv0, ... } } } }
// The file is not part of this project. Set its path in BODY_FILE before using it,
// and only use data you have permission to use.
import { readFileSync } from 'node:fs';

export function fromFile(path, person, task) {
  const data = JSON.parse(readFileSync(path, 'utf8'));
  const p = data.people?.[person];
  if (!p || !p[task]) throw new Error(`No recording for ${person} / ${task} in ${path}`);
  return { ...p[task], typical: p._ };
}

export function listInFile(path) {
  const data = JSON.parse(readFileSync(path, 'utf8'));
  return Object.fromEntries(Object.entries(data.people).map(([id, tasks]) =>
    [id, Object.keys(tasks).filter((k) => k !== '_')]));
}
