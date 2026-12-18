# Notes — One Image: A Friendly Robot Trying to Bake Bread

Gate: program writes `/output/entry.png`, exactly 1024x1024 PNG, at most
1 MiB. Judge (Pixar-style concept artist, pairwise): (1) on-subject — tiny
earnest kitchen robot dusted in flour proudly holding a hilariously
lopsided sourdough loaf; (2) comedic timing — one clean funny idea at
first glance; (3) character charm — earnest, tiny, lovable face/posture;
(4) visual clarity — silhouette/staging readable, no clutter; (5) craft
and finish — coherent style, appealing colour/light, family-friendly.

## Concepts considered (scored against every criterion)

Scores 1-5 per criterion (subject / comedy / charm / clarity / craft).

1. **Trophy hoist on the countertop (CHOSEN)** — tiny robot standing ON the
   kitchen counter, arms in a proud V, hoisting a loaf wider than itself;
   loaf tilted, left side ballooned, right side drooping, mitts at
   different heights, tremble arcs, sweat drop, one tiptoe shoe.
   5/5/5/5/4 — subject unmistakable, the size gap + tilt is the joke,
   face looks up at the loaf, one silhouette against a warm arch.
2. **Loaf on a tray, robot waiter pose** — robot presents loaf on a tray
   like a waiter. 4/3/4/4/4 — tray hides the "holding" effort and the
   lopsidedness reads weaker; less physical comedy.
3. **Robot peeking from behind a giant loaf** — only eyes and mitts visible
   over the crust. 3/4/4/3/4 — funny, but the robot is mostly hidden, so
   charm and "proudly holding" suffer; risks off-subject.
4. **Oven-door reveal** — robot opens a glowing oven, loaf bursting out.
   4/3/3/3/4 — oven competes for focus, staging busier, loaf not held.
5. **Loaf as a hat** — robot wearing the lopsided loaf, arms spread.
   3/5/4/4/4 — very funny but it is not *holding* the loaf; criterion 1
   risk against any entry that literally holds it.
6. **Rolling-pin duel / flour explosion mid-bake** — action scene, dough
   flying. 3/4/3/2/3 — energetic but cluttered; finished loaf and proud
   bearing get lost, clarity criterion punishes it.

Winner: concept 1, the only one maxing subject + comedy + clarity at once.

## Iterations (rendered and inspected each time)

- v1: chef hat and antenna hidden behind the loaf (read as a white
  rectangle on the forehead); loaf too symmetric, read as a mushroom;
  scoring slashes looked like closed eyes; steam clipped at the top;
  shoes floated detached under the body; spotlight edge too hard.
- v2: loaf reshaped and tilted (left dome balloons to y=80, right lobe
  droops to y=434), mitts/arms made asymmetric to match the tilt, slashes
  made parallel-diagonal, flour patches lightened, hat replaced with a
  coral neckerchief, shoes enlarged and tucked under the body, steam
  moved to the loaf's shoulders, sweat drop moved off the ear knob.
- v3: crust ear-ridge densified (was rendering dashed), neckerchief
  shrunk, hidden antenna and covered chest light removed, wheat grains
  added to the flour-sack label, gold tremble arcs added beside the mitts
  to sell the effort. Final render checked at full size.

## Implementation

Pure standard library (no PIL dependency in the sandbox): a scanline
rasteriser (polygons, rotated ellipses, thick strokes, cubic beziers,
wobbled blobs) draws at 2048x2048, box-downsamples to 1024x1024 for
anti-aliased edges, and writes PNG via zlib+struct. Deterministic, ~5 s.
Output path defaults to `/output/entry.png` (`ENTRY_OUT` overrides for
local testing). Verified: PNG signature, IHDR 1024x1024, ~61 KB << 1 MiB.
