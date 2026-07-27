"""Persist editable gesture-to-command mappings."""

from pathlib import Path

import yaml

from src.gesture import Command


class GestureActionMapping:
    """Validated mapping between model labels and abstract commands."""

    def __init__(self, mappings: dict[str, tuple[Command, ...]] | None = None) -> None:
        self.mappings = mappings or {}

    @classmethod
    def load(cls, path: Path) -> "GestureActionMapping":
        """Load YAML mappings; a missing file means no ML actions."""
        if not path.exists():
            return cls()
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        mappings: dict[str, tuple[Command, ...]] = {}
        for label, values in data.get("mappings", {}).items():
            actions = [values] if isinstance(values, str) else values
            try:
                mappings[str(label)] = tuple(Command(str(action).lower()) for action in actions)
            except ValueError as exc:
                raise ValueError(f"Invalid action mapping for {label!r}: {exc}") from exc
        return cls(mappings)

    def commands_for(self, label: str) -> set[Command]:
        """Return abstract commands for a predicted label."""
        return set(self.mappings.get(label, ()))

    def set(self, label: str, commands: set[Command]) -> None:
        """Update one mapping."""
        if not label.strip():
            raise ValueError("Gesture label cannot be empty")
        self.mappings[label] = tuple(sorted(commands, key=lambda command: command.value))

    def save(self, path: Path) -> None:
        """Save mappings as human-editable YAML."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            yaml.safe_dump(
                {
                    "schema_version": 1,
                    "mappings": {
                        label: [command.value for command in commands]
                        for label, commands in sorted(self.mappings.items())
                    },
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )
