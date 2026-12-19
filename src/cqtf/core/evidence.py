"""Evidence files for one test, stored under reports/evidence/."""

import re
from pathlib import Path

from cqtf.targets.base import Target


class Evidence:
    def __init__(self, root: Path, test_id: str) -> None:
        self.directory = root / re.sub(r"[^\w.-]+", "_", test_id)

    def attach(self, name: str, content: str | bytes) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / name
        path.write_bytes(content.encode() if isinstance(content, str) else content)
        return path

    def capture_target(self, target: Target) -> list[str]:
        """Save target logs and a screenshot; return the problems instead of raising.

        Collecting evidence must never replace the original test failure.
        """
        problems = []
        try:
            self.attach("target.log", target.logs())
        except Exception as error:
            problems.append(f"target.log: {error}")
        try:
            self.attach("screenshot.png", target.screenshot())
        except Exception as error:
            problems.append(f"screenshot.png: {error}")
        return problems
