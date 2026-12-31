# Champion Lab

A browser game with fan-made champions in the style of League of Legends. Double-click `Start Champion Lab.bat` to play.

- **Borea, The Colors of the Sky** (working name Kit, still used in files and code): an owl-moth bruiser with aurora wings. Finished.
- **Hadal**: a deep-sea warrior who moves like a jellyfish. Playable, in progress.

The work is done by Claude agents, with yolowen as client. **Agents start with `CLAUDE.md`** (it loads by itself), then `docs/NOW.md`.

## Where things live
| Need | Read | Size |
|---|---|---|
| Rules for every agent, read order | `CLAUDE.md` | 1 page |
| Where each champion stands, what waits for yolowen | `docs/NOW.md` | 1 page |
| What happened, newest first | `docs/LOG.md` (top two entries; the whole file is long) | 1 page |
| The standard a NEW champion must meet | `docs/CHAMPION_STANDARDS.md` (the Core, then your chapter) | 8 pages |
| The browser game: layout, commands, export and animation loop | `docs/WEB.md` | 1 page |
| Borea: vision and locked decisions | `docs/BRIEF.md` | 2 pages |
| Borea: abilities and numbers | `docs/KIT.md`, reasons in `docs/DESIGN_Q_E.md` | 1 page |
| Hadal: who he is and the kit as built | `docs/HADAL.md` | 2 pages |
| Hadal: model and rig, moves and timings | `docs/HADAL_MODEL.md`, `docs/HADAL_MOVES.md` | 5 + 4 pages |
| Your role | `roles/<role>.md`: pm, director, game-dev, sound, blender-agent, artist, animator | under 1 page each |
| Blender gotchas before scripting | `docs/TECH_RULES.md` | 4 pages |
| Object, vertex group and modifier names (Borea) | `docs/SCENE.md`, made by `scripts/kit_lib.py` | 1 page |
| Reference art | `refs/REFS.md` (descriptions; open an image only if the brief needs it) | |
| Reusable Blender helpers | `scripts/kit_lib.py`: `exec(open(r"C:\Champ Tester\scripts\kit_lib.py").read())` | |

## Folder map
- `web/`: the game. `docs/`, `roles/`, `.claude/skills/`: notes and instructions for the agents. `scripts/`: Blender, export, sound and filming scripts.
- `review/`: sheets and films shown to yolowen, one per pass. `review/code_before_*` are old code copies from before version history: do not search or edit them.
- `renders/current/`: the latest Blender pass. `renders/archive/<pass>/`: history, only for comparing.
- `refs/`: concept and inspiration pictures.
- `github/`: the public copy, built by `scripts/publish_github.mjs`. Never edit it by hand.
- `archive/`: the retired Unreal version, its notes, and the first browser prototype.
- `Claude outputs/`: files delivered through the chat; managed by the app, leave alone.
- `*.blend` in the project folder: Blender sources and their numbered snapshots. Not in version history.
