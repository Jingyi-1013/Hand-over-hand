# Agent: a body chooses how The Starry Night is redrawn

An MCP server with tools a local model (in LM Studio) can call. The model reads a body, compares, chooses rules and explains why.

## Tools

| Tool | What it does |
| --- | --- |
| `read_body` | Reads a body recording and returns heart rate, variation of the gap between beats, breaths per minute, movement and skin conductance, each with a word saying what it means |
| `list_rules` | Lists the 7 rules: which body signal changes which property of a mark |
| `choose_rules` | Saves the chosen rules and a reason; the test page follows it |
| `say_hello` | Kept from the course example |

## Where body data comes from (`body/`)

| Source | File | Status |
| --- | --- | --- |
| `simulated` | `simulate.js` | Works. Profiles: calm, active, slowBreathing. Not anyone's data |
| `file` | `fromFile.js` | Works with a recordings file in `private-data/wesad-13.json` (not included) |
| `sensor` | `healthypi.js` | Written, **not tested with a sensor yet**. Reads a HealthyPi over USB serial; the packet layout follows ProtoCentral's format for earlier boards and may need changing for the HealthyPi Move |

`summarize.js` turns any of them into the numbers the agent reads, so the agent does not change when the source does.

## Run

```bash
npm install
npm start            # MCP server on http://localhost:3000/mcp
```

In LM Studio, add to `mcp.json`:

```json
{ "mcpServers": { "hello-mcp": { "url": "http://localhost:3000/mcp" } } }
```

System prompt used:

```text
You choose rules for redrawing The Starry Night with a body.
1. First call read_body, then list_rules, then decide.
2. When comparing recordings, say which numbers are similar and which differ, and base each choice on a difference.
3. Explain every choice with a number from read_body. Movement 1.0 means typical for this person.
4. Never describe emotions or mental states (no "calm", "tense", "stressed"). Describe only the numbers.
5. You are an AI; say so if asked.
```

Prompts that worked with Gemma 4 E4B (two steps):

```text
Call read_body with source "file" for person S5, task "rest", and for person S5, task "stress". List which numbers are about the same and which really differ (use the words after each number). Do not choose rules yet.
```
```text
Now call list_rules. Choose rules based only on what really differs, then call choose_rules with your choice, a reason that cites the numbers, left = S5 rest and right = S5 stress.
```

With the private files in place, `http://localhost:3000/canvas` opens the team's test page with `follow-agent.js` added: it checks the agent's latest choice every 2 seconds, switches the page's settings and shows the reason.

HealthyPi (later): `npm install serialport`, then `HEALTHYPI_PORT=/dev/tty.usbmodemXXXX npm start`.

## Not included

`private-data/`: the WESAD recordings (non-commercial research use only) and the team's test page, which contains them. Both are listed in `.gitignore`.
