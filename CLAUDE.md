# Champion Lab

A browser game (three.js, in `web/`) with fan-made champions in the style of League of Legends. Models and animation are made in Blender and exported to the game. yolowen is the client and has the last word on taste. Unreal was used until 2026-12-21 and is retired.

## Names
- **Borea, The Colors of the Sky**: the first champion, an owl-moth. Finished and approved. Files, folders and code still say `kit`, the working name. Everything a player sees says Borea.
- **Hadal**: the second champion, a deep-sea warrior who moves like a jellyfish swimming through the air. In progress.
- **Stone Guardian**: the computer's champion in a match.

## Read in this order
1. This file (loads by itself).
2. `docs/NOW.md`: where each champion stands, what is next, what waits for yolowen.
3. The top two entries of `docs/LOG.md`.
4. Then only what the task needs:

| Task | Read |
|---|---|
| Anything for a new champion | `docs/CHAMPION_STANDARDS.md`: the Core, then your chapter |
| Game code, effects, tests | `roles/game-dev.md`, `docs/WEB.md` |
| Sounds | `roles/sound.md` |
| Borea: look and locked decisions | `docs/BRIEF.md` |
| Borea: abilities and numbers | `docs/KIT.md` |
| Hadal | `docs/HADAL.md`, then `HADAL_MODEL.md` or `HADAL_MOVES.md` |
| Blender work | your file in `roles/`, `docs/TECH_RULES.md`, `docs/SCENE.md` |
| Running a session as PM | `roles/pm.md` and the `kit-champion-pm` skill |

## Working with yolowen
- yolowen designs and directs; yolowen does not program. Write plainly, lead with the result, and show a picture or film from the game camera instead of describing it.
- yolowen decides taste. A clear bug you fix; taste and design you ask about, one question at a time, with your recommendation.
- Write yolowen's exact words into the notes, with the date. When yolowen approves something, record only what yolowen actually tried. "Feels right" after one match does not approve five features.
- A design that exists only in a chat is lost. Anything yolowen decides goes into the folder the same day.
- You cannot watch a video or hear a sound. If yolowen sends a video link, say so in your first line and ask for two or three screenshots and what to notice.
- Before a job that takes more than a few minutes, say that it is starting and how long it should take. Run it in the background.

## Rules that always hold
- **Judge from the game camera**: 56 degrees down, 2,250 units away. Close-ups are for finding faults.
- **Dramatic by default** for attacks, spells, recall and defeat. **Movement is serious and narrow**: hardly any squash and stretch when walking or turning.
- **Dramatic but not busy**: one focus per moment, few colours, few particles.
- **Never shake the screen.**
- **No darkness laid over the map.** Darkness belongs to the fog of war. Show a state with coloured light at the screen edges.
- **Sounds are made with code** (`scripts/sfx_*.mjs`), offered as takes on a listening page, and wired in only after yolowen picks. Ask before spending ElevenLabs credits.
- **yolowen may be playing in the front browser tab.** Test in your own background tab and never leave `lab.manual` on: it freezes the game.
- **One writer per Blender file.** Background Blender jobs need Blender closed on yolowen's PC.
- **Nothing goes to GitHub until yolowen says so.** The public copy is built by `scripts/publish_github.mjs` into `github/`, which is its own Git folder. Never search or edit in `github/`, `review/code_before_*` or `archive/`: they hold old copies of the code.
- Decisions marked LOCKED in the notes stand until yolowen changes them.

## Version history (Git, since 2026-12-25)
The project folder is a Git folder. It covers code, notes, scripts and the game's own assets. Blender files, renders and `review/` are left out (`.gitignore`).
- Before a risky change and after each finished pass: `git add <the files you changed>` and `git commit`. Do not make `review/code_before_*` copies any more.
- Another chat may be working in this folder at the same time. Never run `git reset --hard`, `git checkout .`, `git stash` or `git clean`. To undo, restore single files: `git restore --source=<commit> -- <path>`.
- Blender files are not covered: copy the `.blend` to a numbered snapshot before a job saves it.

## Commands
`cd web`, then `npm test` (rules tests, about 15 s) or `npm run dev` (the game at http://localhost:5173; in the app: preview `champion-lab`).

## Closing a pass
Add a 3 to 5 line entry at the top of `docs/LOG.md`. Update `docs/NOW.md`. Put a new gotcha where the next agent will look (`docs/WEB.md`, `docs/TECH_RULES.md` or the champion's own notes) and a new locked decision in `docs/BRIEF.md` or the champion's notes. Correct a note where it is wrong; do not stack a correction on top of it. Commit.
