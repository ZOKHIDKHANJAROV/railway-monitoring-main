"""Domain constants such as the YOLO class mapping."""
from __future__ import annotations

CLASS_NAMES: dict[int, str] = {
    0: "Barrier",
    1: "Bolt presence",
    2: "Cliff",
    3: "Drossel_Present",
    4: "Human",
    5: "Rubble",
    6: "Unusable_Sleeper",
    7: "Usable_Sleeper",
}
