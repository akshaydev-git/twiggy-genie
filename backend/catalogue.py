"""Read only the official, pinned archive. Never extract arbitrary zip members."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip"
DIGEST = "c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f"


def load(path=Path("data/v1.zip")):
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response:
            raw = response.read(2_000_000)
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected dataset checksum")
    with ZipFile(BytesIO(raw)) as archive:
        restaurants, dishes, intents = [
            json.loads(archive.read(f"twiggy_genie_v1/{name}.json"))
            for name in ("restaurants", "dishes", "intents")
        ]
    ids = {row["id"] for row in restaurants}
    if not (
        len(ids) == len(restaurants) == 120
        and len({row["id"] for row in dishes}) == len(dishes) == 3000
        and Counter(d["restaurant_id"] for d in dishes) == dict.fromkeys(ids, 25)
        and len(intents) == 40
    ):
        raise ValueError("Unexpected dataset relationships")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return restaurants, dishes, intents


if __name__ == "__main__":
    print("Restaurants, dishes, intents:", *map(len, load()))
