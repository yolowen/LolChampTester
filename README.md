# Champion Lab

A browser playground for designing fan-made League of Legends-style champions. The first one is **Borea, The Colors of the Sky**, an owl-moth bruiser with aurora wings: a legendary figure that seeds the colors in the night sky. Without it, the sky would be gray and colorless. (Files and code use the working name, Kit.) The second, still in progress, is **Hadal, the Abyssal Guardian**, a deep-sea warrior who swims through the air and fights together with his heart-jelly.

![Minions and towers in the Sunken Garden](review/minions_towers.jpg)

Both have a full set of abilities and animations, and sounds made by code (Hadal's defeat is still silent). They play on an original lane map with minion waves, towers and brush, in free practice or in a 1v1 match against the computer. The map, minions, effects and sounds are made by code. The champions are modelled and animated in Blender.

## Play it
You need [Node.js](https://nodejs.org) 22 or newer.

```
cd web
npm install
npm run dev
```

Then open http://localhost:5173. On Windows you can double-click `Start Champion Lab.bat` instead. Right-click to move and attack, Q W E R for abilities; the panel in the game lists the rest.

`npm test` checks the rules, `npm run build` makes a folder that any web host can serve.

## What is where
| Folder | What |
|---|---|
| `web/` | The game (three.js). Guide: `docs/WEB.md` |
| `docs/` | Design decisions, abilities and numbers, work log. Start with `docs/PROJECT.md` |
| `scripts/` | Blender, export and sound scripts |
| `kit_champion.blend`, `kit_champion_lowpoly.blend` | Borea's detailed model, and the game model with its animations |
| `hadal.blend` | Hadal's first model, without animations. The game's model with all of them is `web/public/champions/hadal/hadal.glb`; the animated Blender file is too big for GitHub |
| `review/` | One picture sheet per step of the work |
| `CLAUDE.md`, `roles/`, `.claude/skills/` | Instructions for the AI agents (Claude) that help build it |

The scripts expect the project at `C:\Champ Tester`; change `ROOT` at the top of a script if yours is somewhere else. Reference pictures by other artists, old test renders and earlier Blender versions are not included.

## Fan project
This is an unofficial fan project. It is not endorsed by or affiliated with Riot Games, and it contains no Riot Games assets. League of Legends is a trademark of Riot Games, Inc.
