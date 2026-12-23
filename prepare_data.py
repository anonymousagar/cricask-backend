"""Download the public Cricsheet archives and build the deployment snapshot."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import urlretrieve

from build_entries import TARGET, build


def main():
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        paths = []
        for name in ("tests", "odis", "t20s", "ipl"):
            path = Path(directory) / f"{name}_json.zip"
            for attempt in range(3):
                try:
                    urlretrieve(f"https://cricsheet.org/downloads/{name}_json.zip", path)
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    sleep(2 ** attempt)
            paths.append(path)
        build(paths)


if __name__ == "__main__":
    main()
