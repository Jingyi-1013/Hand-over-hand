// Starting point: the A2Z MCP Server Example
// https://github.com/Programming-from-A-to-Z/MCP-Server-Example
import { z } from 'zod';
import { McpServer, createMcpHandler } from '@modelcontextprotocol/server';
import { createMcpExpressApp } from '@modelcontextprotocol/express';
import { toNodeHandler } from '@modelcontextprotocol/node';
import { RULES, rulesAsText } from './rules.js';
import { PROFILES, simulate } from './body/simulate.js';
import { summarize, describe } from './body/summarize.js';
import { fromFile, listInFile } from './body/fromFile.js';
import { HealthyPi } from './body/healthypi.js';

// Where body data can come from. BODY_FILE and HEALTHYPI_PORT are optional.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
const LOCAL_FILE = './private-data/wesad-13.json';   // WESAD (Schmidt et al., ICMI 2018), non-commercial use, not published
const BODY_FILE = process.env.BODY_FILE ?? (existsSync(LOCAL_FILE) ? LOCAL_FILE : undefined);
const CHOICE_FILE = './private-data/choice.json';
let choice = existsSync(CHOICE_FILE) ? JSON.parse(readFileSync(CHOICE_FILE, 'utf8')) : null;
const saveChoice = (c) => { if (existsSync('./private-data')) writeFileSync(CHOICE_FILE, JSON.stringify(c, null, 1)); };
let sensor = null;
if (process.env.HEALTHYPI_PORT) {
  sensor = new HealthyPi(process.env.HEALTHYPI_PORT);
  sensor.open().catch((e) => { console.log('HealthyPi not available:', e.message); sensor = null; });
}

// Create the server and register tools
function createServer() {
  const server = new McpServer({
    name: 'hello-mcp',
    version: '1.0.0',
  });

  server.registerTool(
    // Name of the tool and input / output specification
    'say_hello',
    {
      title: 'Say Hello',
      description: 'Return a friendly greeting',
      inputSchema: z.object({ name: z.string() }),
      outputSchema: z.object({ greeting: z.string() }),
    },
    // Code for when the tool executes
    async ({ name }) => {
      console.log('say_hello called with name:', name);
      const greeting = `Hello, ${name}!`;

      return {
        content: [{ type: 'text', text: greeting }],
        structuredContent: { greeting },
      };
    },
  );

  server.registerTool(
    'list_rules',
    {
      title: 'List rules',
      description:
        'List the rules for redrawing The Starry Night with a body. Each rule says which body signal ' +
        '(heartbeat, breathing, movement, skin conductance) changes which property of a brush mark, ' +
        'and which options can be chosen. Call this before choosing rules.',
      inputSchema: z.object({}),
    },
    async () => {
      console.log('list_rules called');
      return {
        content: [{ type: 'text', text: rulesAsText() }],
      };
    },
  );

  server.registerTool(
    'read_body',
    {
      title: 'Read body',
      description:
        'Read a body recording and return a few numbers: heart rate (beats per minute), ' +
        'how much the gap between beats varies (seconds), breaths per minute, movement ' +
        '(1.0 = typical for this person) and the range of skin conductance. ' +
        'source "simulated" uses a profile (' + Object.keys(PROFILES).join(', ') + '). ' +
        'source "file" uses person and task from a recordings file, if one is set up. ' +
        'source "sensor" reads the last 60 seconds from a connected HealthyPi.',
      inputSchema: z.object({
        source: z.enum(['simulated', 'file', 'sensor']),
        profile: z.string().optional(),
        person: z.string().optional(),
        task: z.string().optional(),
      }),
    },
    async ({ source, profile, person, task }) => {
      console.log('read_body called:', source, profile ?? '', person ?? '', task ?? '');
      let rec, label;
      try {
        if (source === 'simulated') {
          rec = simulate(profile ?? 'calm'); label = 'simulated profile ' + (profile ?? 'calm');
        } else if (source === 'file') {
          if (!BODY_FILE) throw new Error('No recordings file is set up (BODY_FILE).');
          if (!person || !task) throw new Error('Give person and task. Available: ' + JSON.stringify(listInFile(BODY_FILE)));
          rec = fromFile(BODY_FILE, person, task); label = `${person} / ${task}`;
        } else {
          if (!sensor) throw new Error('No HealthyPi sensor is connected (HEALTHYPI_PORT).');
          rec = sensor.recent(60); label = 'HealthyPi, last 60 s';
        }
      } catch (e) {
        return { content: [{ type: 'text', text: 'Could not read body: ' + e.message }], isError: true };
      }
      const numbers = summarize(rec);
      return { content: [{ type: 'text', text: label + '\n' + describe(numbers) }] };
    },
  );

  const pick = (key) => z.enum(Object.keys(RULES.find((r) => r.key === key).options)).optional();
  const side = z.object({ person: z.string(), task: z.string() }).optional();
  server.registerTool(
    'choose_rules',
    {
      title: 'Choose rules',
      description:
        'Save your choice of rules so the painting is redrawn with them. Give only the rules you ' +
        'want to change; the others stay as painted. Optionally set which recordings (person and task, ' +
        'from the recordings file) to draw on the left and right. Always give a reason that cites the numbers.',
      inputSchema: z.object({
        pace: pick('pace'), perBeat: pick('perBeat'), width: pick('width'), length: pick('length'),
        wobble: pick('wobble'), tone: pick('tone'), order: pick('order'),
        left: side, right: side,
        reason: z.string(),
      }),
    },
    async (args) => {
      console.log('choose_rules called:', JSON.stringify(args));
      const { reason, left, right, ...settings } = args;
      choice = { settings, left, right, reason, at: new Date().toISOString() };
      saveChoice(choice);
      return { content: [{ type: 'text', text:
        'Saved. Open http://localhost:' + port + '/canvas to see the painting redrawn with these rules.' }] };
    },
  );

  return server;
}

// This makes the server compatible with express
const handler = toNodeHandler(createMcpHandler(createServer));

// Special MCP Express app
const app = createMcpExpressApp();
// The route for requests
app.all('/mcp', (req, res) => handler(req, res, req.body));

// The test page ("试验台"), served with a small addition that follows the agent's choice
app.get('/choice', (req, res) => res.json(choice ?? {}));
app.get('/canvas', (req, res) => {
  if (!existsSync('./private-data/canvas.html')) {
    return res.type('text').send('The test page is not included in this repository (it contains non-public data). See README.');
  }
  const page = readFileSync('./private-data/canvas.html', 'utf8');
  res.type('html').send(page.replace('</body>', '<script src="/follow-agent.js"></script></body>'));
});
app.get('/follow-agent.js', (req, res) => res.sendFile(new URL('./follow-agent.js', import.meta.url).pathname));

const port = Number(process.env.PORT || 3000);
app.listen(port, () => {
  console.log(`MCP Hello server running on http://localhost:${port}/mcp`);
});
