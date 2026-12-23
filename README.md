# Champion Lab

A browser playground for designing fan-made League of Legends-style champions. The first one is **Kit**, an owl-moth bruiser with aurora wings.

![Minions and towers in the Sunken Garden](review/minions_towers.jpg)

Kit has a full set of abilities, animations and sounds, and plays on an original lane map with minion waves, towers and brush. The map, minions, effects and sounds are made by code. Kit is modelled and animated in Blender.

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
| `kit_champion.blend`, `kit_champion_lowpoly.blend` | Kit's detailed model, and the game model with its animations |
| `review/` | One picture sheet per step of the work |
| `roles/`, `skills/` | Instructions for the AI agents (Claude) that help build it |

The scripts expect the project at `C:\Champ Tester`; change `ROOT` at the top of a script if yours is somewhere else. Reference pictures by other artists, old test renders and earlier Blender versions are not included.

## Fan project
This is an unofficial fan project. It is not endorsed by or affiliated with Riot Games, and it contains no Riot Games assets. League of Legends is a trademark of Riot Games, Inc.
