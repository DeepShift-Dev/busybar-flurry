# Flurry

Six snow globes stand in a row on a table in a living room, by a fireplace hung with stockings, on the BUSY Bar. **Press Start to shake one, and again to shake it
harder**: gentle, hard, wild. The scene jolts, the snow lying on the roofs, the branches and the ground bursts up,
sloshes side to side and settles again, flake by flake, each at its own speed. It never settles the same way twice in
a row: it comes to rest evenly, drifted to the left or to the right, heaped in the middle or banked against the
walls. **Turn the wheel** and the view zooms out, slides along the table to the next globe and zooms in. **Press OK
for day or night**: the sky fades from one to the other in a second, even in the middle of a shake.

![A wild shake over the Pine Cabin at night](screenshots/front-2@8x.png)

![The Pine Cabin by day](screenshots/front-5@8x.png)

![The City Skyline at night](screenshots/front-4@8x.png)

![The move between scenes: the globes in a row on a table by the fireplace](screenshots/front-6@8x.png)

![The first-launch tip for OK](screenshots/front-1@8x.png)

## How to use

| Control | Does |
| --- | --- |
| Start/Pause | Shake. Again within 2.5 seconds: harder (gentle, hard, wild). |
| Turn the wheel | Next or previous scene: Pine Cabin, Snowman, Frozen Pond, Lantern Tree, Gingerbread House, City Skyline. The view zooms out until the globe stands in a row of globes on a table, slides along to the next one and zooms in (about 2.5 seconds; other presses and turns during it are ignored). |
| OK | Day or night: the sky fades from stars and the moon to a winter blue and a pale sun, or back. Kept for next time. |
| Back | Leave. The scene, day or night and the shake counts are kept, saved the moment they change. |

Left alone, a single flake drifts down now and then. A slow press counts as much as a quick one.

The first launch lays five short tips over the globe while its first snow settles, one control each, with a picture
of that button beside the words and the button's name in blue (the Start/Pause plate, the wheel with its ring lit for a turn or its centre lit for
OK, and Back). Each press
moves on one tip and does nothing else; Back puts them away and stays in the app. They come back next time if the
app was closed partway, and at every launch with Show tips set to Always.

The back display says whether it is night or day in the globe, and shows the scene, how long since the last shake, how many shakes today and in all, and the controls
in words (START: SHAKE, AGAIN: HARDER / OK: DAY OR NIGHT   TURN: NEW SCENE / BACK: LEAVE). While the globe shakes it names the strength and climbs a three-step bar with each press.

![The back display during a wild shake](screenshots/back-1@8x.png)

![The back display after a shake](screenshots/back-2@8x.png)

## Settings

| Setting | Values |
| --- | --- |
| Brightness | Bright, Dim, Night (both displays) |
| Between shakes | Flakes (a single flake now and then), Snowing (soft snow all the time), Still |
| Shake by itself | Never, 15 min, Hourly (gentle, silent, not counted) |
| Shake sound | On, Off |
| Shake lights | On, Off (one ice-blue blink, brighter for a harder shake) |
| Show tips | Once, Always (the tips at every launch) |

All are pick-lists or switches, so they can be changed on the bar itself. The app reads them again every
few seconds, so a change on the web page shows within five. Nothing leaves the bar: no network, no account.

## How it is built

All motion is played by the BUSY Bar's firmware from `.anim` files at 25 frames a second; a redraw from JavaScript
could not come close to that. The app only chooses which section of a file plays.

| Module | Job |
| --- | --- |
| `src/main.ts` | Wires the parts together: what each control does, what is saved, what a frame holds. |
| `src/playback.ts` | The globe: which scene shows, which section of its file plays, and the move between scenes. |
| `src/chance.ts` | Chance seeded from the clock (the bar's own starts the same at every launch). |
| `src/globe.ts` | The rules, as pure functions: how hard a press shakes, which section follows, the back display's words. |
| `src/input.ts` | What a control means: turn, shake, night or day, or leave. |
| `src/sky.ts` | Night and day: the fade between them, and a press during a fade kept for when it ends. |
| `src/front.ts`, `src/back.ts` | The elements for the two displays. |
| `src/hints.ts` | The first-launch tips, laid over the globe while its first snow settles: one press, one tip. |
| `src/buttons.ts` | Pictures of the bar's own buttons for the tips, one small pixel picture each. |
| `src/drift.ts` | The quiet between shakes: when the next flake drifts down. |
| `src/screen.ts` | One draw request at a time; only elements that changed are sent. One request swaps the screen: elements going away are moved off the display in the same request, so old and new never show together. While a BUSY timer holds the displays the bar refuses draws, and the newest frame is sent again, whole, until it takes it. |
| `src/config.ts`, `src/store.ts`, `src/throttle.ts` | Settings (read again every 4 s), and what is remembered (the scene, the counts: the first change written at once, then at most every 2 s, never on every press). |
| `src/sound.ts`, `src/lengths.ts`, `src/timer.ts` | The shake sounds and their lengths (written by the sound tool); the one timer every part uses, which never clears a timer that has fired. |
| `src/art.ts` | The table of scenes and section lengths, written by the art tool. |

The snow can rest in five patterns: even; drifted left (deep on the left, the far roofs and branches half bare);
drifted right; heaped in the middle (a thick cap on the roofs there, thin towards the glass); and banked against the
walls (piled against everything standing, the high roofs swept half bare). Each scene's file holds a rest loop for each pattern and every shake and arrival. Every section
starts from a pattern (or from any, when it lifts all the snow at once) and ends on a frame exactly like the first
frame of another pattern's loop; `src/art.ts` lists them, and `chooseSection` in `src/globe.ts` picks one that fits
the snow showing and settles somewhere new. When it has played, the app starts that pattern's loop as a new element
and the picture goes on without a step. A press while snow is still in the air plays a section that starts from the air,
so a second and a third press keep the storm going instead of starting over.

Between scenes plays the move, one file by night and one by day: the view zooms out from the globe until it stands on
a long table in a row of globes, in a living room with a fire burning and stockings on the mantel, slides to the next and zooms in, in about 2.5 seconds. Each move ends on a frame
exactly like the next scene's arrival over its sky, so the app swaps to those in one request and the snow goes on
settling without a step.

The scene's file leaves its sky see-through. The sky is a file of its own played under it: a night loop (the stars
twinkle), a day picture, and a one-second dusk and dawn. So OK changes the sky at any moment without touching the
snow, and costs about 10 KiB a scene.

## The art and the sounds

Everything is made by scripts in `tools/`, drawn pixel by pixel; nothing is traced or imported.

- `tools/scenes.py`: the glass, the wooden base and the six scenes, written as small pictures of letters. The snow
  lying on each scene at rest is found from the picture itself: the top pixel of every roof, branch and hat.
- `tools/snow.py`: the snow. A shake lifts some or all of that snow as flakes; each bursts upward, sloshes with
  the water and falls to a spot on the scene, where the snow builds up again. Every flake is given its landing
  frame first and its speed follows, so the snow is whole again a moment before the section ends. Faint flakes
  fall behind the scene for depth. To keep the package small, a picture is held for two or three frames once the
  snow only drifts (the jolt and the burst keep every frame), and flakes move in thirds of a pixel: about 1.6 MB
  per scene with all five patterns, and the sky files are stored without an alpha channel.
- `tools/scenes.py` also holds each scene's moon; by day `tools/snow.py` paints a winter-blue sky and puts a pale
  sun where the moon stands.
- `tools/make_art.py`: writes every `.anim` with the firmware's own encoder (`scripts/seq2anim.py` of the
  BUSY Bar firmware) and `src/art.ts`. Deterministic: the same files every run.
- `tools/make_sounds.py`: the shake sounds, computed as soft noise swishes with a faint glassy tinkle.
- `tools/make_icon.py`: the two menu icons, written straight into `src/appmeta`: a snow globe on its base in glass,
  snow, pine and wood, three tones each, lit from the top right; and the same globe in one grey for the back.

```bash
python3 -m pip install Pillow   # once
BUSY_FIRMWARE_SCRIPTS=<busybar-firmware>/scripts python3 tools/make_art.py
python3 tools/make_sounds.py
python3 tools/make_icon.py
```

## Tests

The rules (`src/globe.ts`), the controls (`src/input.ts`), night and day (`src/sky.ts`), the tips (`src/hints.ts`), saving (`src/throttle.ts`),
the back display's widths (`src/back.ts`, measured with the bar's small font) and the screen helper (`src/screen.ts`,
against a stand-in bar that refuses draws as one does during a BUSY session) have tests in `tests/`, run on Node 24 with no installs
(Node runs the TypeScript as it is):

```bash
npm test
```

## Building

Emulator-tested on BUSY Bar firmware 1.5.1 and 1.4.1.

```bash
npm ci
npm run typecheck
npm test
npm run build
```

## Support

Questions, bugs and ideas are welcome: open an issue in this repository on GitHub.

## Licence

MIT.
