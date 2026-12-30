"""Find artwork and sound files that are listed in ASSETS.md but missing."""

import os

GAME_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_LIST = "ASSETS.md"


def read_asset_list(game_dir=GAME_DIR):
    """Return the paths in the code block of ASSETS.md."""
    paths = []
    in_code_block = False
    with open(os.path.join(game_dir, ASSET_LIST), encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if line.startswith("```"):
                in_code_block = not in_code_block
            elif in_code_block and line:
                paths.append(line)
    return paths


def find_missing_files(game_dir=GAME_DIR):
    """Return the listed files that do not exist."""
    try:
        paths = read_asset_list(game_dir)
    except FileNotFoundError:
        return [ASSET_LIST]
    return [path for path in paths if not os.path.isfile(os.path.join(game_dir, path))]
