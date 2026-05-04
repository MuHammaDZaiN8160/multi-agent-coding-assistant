import os

from core.logger import logger


def save_files(files: dict, folder: str = "output") -> list[str]:
    """Write generated files to disk, supporting nested paths. Returns created paths."""
    os.makedirs(folder, exist_ok=True)
    created: list[str] = []

    for filename, content in files.items():
        full_path = os.path.join(folder, filename.replace("/", os.sep))
        parent = os.path.dirname(full_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)

        created.append(full_path)
        logger.debug(f"Wrote: {full_path} ({len(content)} bytes)")

    logger.info(f"💾 Saved {len(created)} files to ./{folder}/")
    return created
