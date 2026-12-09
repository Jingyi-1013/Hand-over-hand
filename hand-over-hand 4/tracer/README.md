# Tracer: read the painting

Goal: turn a photo of *The Starry Night* into a list of marks. Each mark gets a centre line, width, length and colour. This is the movement of the hand, without its time.

Output: a JSON file of marks and a drawing of them.

## The tracer: `trace_painting.py`

The same tracer used on the *Hand Over Hand* website ("The body in the painting" and "One algorithm, thirteen paintings"). Written with Claude for the project; shared by Rui Ma.

1. **See the colour.** Convert the image to CIELAB (closer to how eyes judge colour differences) and blur it lightly.
2. **Find the direction of the paint.** At every point, a *structure tensor* gives the direction in which brightness changes least. That is taken as the direction the paint runs.
3. **Walk along the paint.** From seed points (the most clearly oriented first), walk along that direction both ways. Stop when the colour has moved too far from where the walk started (a colour jump), or when the walk runs into a mark already traced. One walk = one mark.
4. **Drop crumbs.** Marks shorter than about 3.5 mm are dropped.
5. **Keep what the sketch needs.** Each mark keeps its path in cm, its width and its median colour.

Two numbers change per painting: `colour_step` (how big a colour change ends a mark) and `mark_width` (the painting's typical mark width in mm). The values for all thirteen paintings on the website are listed at the top of the script.

```
pip install numpy scipy pillow
python3 trace_painting.py starry.jpg 13.9 11.9 3.0 starry
```

`example - Starry Night 16044 marks.png` is the tracer's own drawing of its result, from Rui's run.

`starry.jpg` is *The Starry Night* 1280 pixels wide (13.9 pixels per cm). On our copy of the public-domain scan this gives 16,881 marks in about 17 seconds. The website's run at 60 pixels per cm found 23,561; a finer image finds more of the small marks.

The tracer finds the **visible pieces** of marks. Where van Gogh laid paint over paint, one stroke of the hand can show as several pieces. So the marks are good material to redraw the painting, but their count is not a count of his strokes.

## `earlier/`: how we got here

Earlier code, kept to show the process. Written by Claude in an agentic workflow directed by the team; copied without being re-run (the input image and 1.7 GB of intermediate files are not included).

- `earlier/第二个身体/pipe.py`: the first method (1 December). It cut the painting into regions and treated each region as a mark.
- `earlier/校准/` (calibration): 15 synthetic canvases with known mark lengths (`cal.py`, `mkbench.py`), and the scores of each method against them (`score.py`). They showed the first method read about 2 cm whatever the true length, so we withdrew every number based on it. `tr.py` tests the walking idea that the tracer above also uses.
- `earlier/动作/motion.py`: marks to hand and arm movement, used for the robot-arm part of the website.
