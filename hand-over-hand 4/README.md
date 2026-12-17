# Hand Over Hand: a body redraws The Starry Night

Hand Over Hand is an interactive installation by Rui Ma and Jingyi Mao, made for the MoMA × Anthropic Creative Sprint. A visitor rests their hand on a 3D-printed, sensor-equipped hand, and their live pulse and hand motion are turned into brushstrokes that drive a simulated robot arm repainting Van Gogh's *The Starry Night*.

The painting still holds the movement of each brushstroke, but it has lost the time each mark took to make. We trace Van Gogh's strokes from the image and turn them into robot-arm paths, then let the visitor's heartbeat decide how long each mark takes, so the painting is made again at the pace of a living body.

Final project for *Computational Text from A to Z* (ITP, Fall 2026), by Jingyi Mao. It builds on *Hand Over Hand*, a team project by Rui Ma and Jingyi Mao for the MoMA × Anthropic Creative Sprint: https://handoverhand.awisehorse.com/

## What is here

| Folder | What it does | Language |
| --- | --- | --- |
| `tracer/` | Reads a photo of a painting and finds its brush marks: the same tracer as on the website | Python |
| `agent/` | An agent that reads a body recording, finds what really changed, chooses rules for redrawing the painting, and explains why | JavaScript (Node.js), MCP, LM Studio |

The website is the full team project. This repository holds the tracer behind it and the agent I built on top of it for this class.

## How the pieces fit

```
painting photo ──> tracer ──> marks (where the hand went)
                                    │
body recording ──> agent: read_body ─┤
                          list_rules │
                          choose_rules ──> the test page redraws the marks with those rules
```

1. **The tracer** finds the direction the paint runs and walks along it until the colour jumps. Each walk is one mark.
2. **The agent** reads a body (heartbeat, breathing, movement, skin conductance), lists what really differs between two recordings, chooses which body signal should change which property of the marks, and saves its choice with a reason that cites the numbers.
3. **The test page** (the team's, not included here) redraws *The Starry Night* mark by mark with those rules: every heartbeat lays marks.

## What I learned building the agent

The small local model (Gemma 4 E4B) misread numbers at first: it called a normal movement level "high" and described emotions. Four changes fixed it:

1. A system prompt: use only numbers, never describe emotions or mental states.
2. Tool outputs that explain each number ("movement 0.99: about usual").
3. Two steps instead of one: first compare, then choose.
4. A word for heart rate compared with the person's own usual rate. Without it, the model judged 63 and 91 beats per minute "similar", because the tool described both the same way.

## Data

- **The Starry Night:** public-domain scan (Google Arts & Culture via Wikimedia Commons).
- **Body recordings:** WESAD, Schmidt, P., Reiss, A., Duerichen, R., Marberger, C., & Van Laerhoven, K. (2018), "Introducing WESAD, a Multimodal Dataset for Wearable Stress and Affect Detection," ICMI 2018. Non-commercial research use only, so it is **not included** in this repository. Without it, the agent uses simulated bodies.

## Use of AI
Claude wrote most of the code; our job was to direct it and check it. For this class, I built an agent on top of it: a local model in LM Studio, connected to tools through an MCP server. The agent reads a body, finds what really changed, and chooses how the painting should show it. It explains why, using only the numbers, never emotions.

## Credits

- A2Z MCP Server Example: https://github.com/Programming-from-A-to-Z/MCP-Server-Example
- *Hand Over Hand* website, test page and rules: Rui Ma and Jingyi Mao
