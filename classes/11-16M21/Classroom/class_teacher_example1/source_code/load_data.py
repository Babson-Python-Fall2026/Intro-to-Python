"""Load menus.json and replace action names with callable functions."""

import json
from pathlib import Path
from actions import actions


def load_data():
    path = Path(__file__).resolve().parent.parent / "data" / "menus.json"
    with open(path, "r", encoding="utf-8") as file:
        menus = json.load(file)

    for menu in menus.values():
        for option in menu["options"]:
            action_name = option.get("action")
            if action_name is not None:
                option["action"] = actions[action_name]

    return menus
