// The rules the agent can choose from: which body signal changes which property
// of a brush mark when The Starry Night is redrawn.
// From the team's test page (1 December), "试验台".
export const RULES = [
  {
    key: 'pace',
    title: 'When a mark is laid',
    options: {
      heart: 'On each heartbeat: a faster heart paints faster',
      clock: 'On a clock: the same speed for everyone, the body is ignored',
    },
  },
  {
    key: 'perBeat',
    title: 'Marks per heartbeat',
    options: {
      '1': 'One mark per beat: very sparse',
      '2': 'Two marks per beat',
      '4': 'Few marks: each one is easy to see',
      '8': 'More marks',
      '14': 'Many marks: five minutes fills most of the painting',
    },
  },
  {
    key: 'width',
    title: 'Mark width',
    options: {
      real: 'As painted',
      breath: 'Follows breathing: wider breathing in, thinner breathing out',
    },
  },
  {
    key: 'length',
    title: 'Mark length',
    options: {
      real: 'Whole mark, as painted',
      heart: 'Follows the gap between beats: a long gap draws the whole mark, a short gap only its start',
    },
  },
  {
    key: 'wobble',
    title: 'Steadiness',
    options: {
      none: 'As painted',
      move: 'Shakes when the body moves',
    },
  },
  {
    key: 'tone',
    title: 'Colour',
    options: {
      real: 'As painted',
      eda: 'Paler as skin conductance rises',
    },
  },
  {
    key: 'order',
    title: 'Drawing order',
    options: {
      nn: 'Nearest next mark, like a hand moving across the canvas',
      band: 'Row by row, top to bottom',
      spiral: 'Out from the big swirl',
    },
  },
];

// The rules as plain text, one rule per paragraph, for the model to read
export function rulesAsText() {
  return RULES.map((r) =>
    `${r.key} (${r.title}):\n` +
    Object.entries(r.options).map(([value, meaning]) => `  - ${value}: ${meaning}`).join('\n')
  ).join('\n\n');
}
