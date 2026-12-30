# Fungal Nightmare

A 2D action-adventure game made with Python and Pygame. A hunter crosses a forest taken over by a fungal plague, then falls into a dark dungeon and has to find the right door home.

This is a university group project. The artwork and sound are not included, because most of them are third-party work that may not be redistributed, so the game does not run from this repository alone. See [ASSETS.md](ASSETS.md).

## Screenshots

| | |
|---|---|
| ![Main menu with the title Fungal Nightmare and buttons for level 1, level 2 and quit](docs/screenshots/main-menu.png)<br>Main menu with animated spores | ![Hunter swinging a sword in a mountain forest, with health, light and mushroom counters](docs/screenshots/level-1.png)<br>Level 1, The Rotting Forest |
| ![Dark dungeon where only a circle around the hunter is visible, next to a chest](docs/screenshots/level-2-fog.png)<br>Level 2, The Dungeon, with limited vision | ![Chest window offering heal, rage, speed and vision mushrooms](docs/screenshots/chest-rewards.png)<br>Random reward from a chest |

## Features

- **Level 1, platformer:** collect three good mushrooms, jump between platforms and fight infected mushrooms with a sword or a magic projectile
- **Level 2, top-down dungeon:** limited vision with fog and darkness, traps, slimes, animated doors, and chests with one of four random power-ups
- **Story:** an opening cutscene, and another between the two levels
- **Effects:** spore particles, hit flashes, damage numbers, and animated health bars and menus

## Controls

| Action | Level 1 | Level 2 |
|---|---|---|
| Move | Left and right arrows | Arrows or WASD |
| Run | Shift | Shift |
| Jump | Space | |
| Sword attack | A | Space |
| Magic projectile | D | |
| Open doors and chests | | E |

## Structure

| Path | Content |
|---|---|
| `main.py` | Main menu, which starts each level |
| `wizzerd/wizzerd-game/game/` | Level 1 and the opening cutscene |
| `lvl2/` | Level 2, the second cutscene, and its player, enemies, chests and menus |
| `lvl2/map/` | Dungeon map, made with Tiled |

## Run it

Add the files listed in [ASSETS.md](ASSETS.md), then:

```
pip install -r requirements.txt
python main.py
```

For testing, set the environment variable `FUNGAL_DEBUG` to `1` before starting the game. In Level 1, F then skips to the Level 2 cutscene. In Level 2, F3 shows or hides the collision outlines. In PowerShell:

```
$env:FUNGAL_DEBUG = "1"
python main.py
```

## Team

| Member | Work |
|---|---|
| Chiang King Yan | Main menu, Level 2, combining the code |
| Mohammed Hasan Alammari | Level 1, audio effects, controls, documentation |
| Saeid Abdulbasit Saeid Jummah | Level 1, visual effects, map |
