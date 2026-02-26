"""Loads and serves versioned prompt templates from files. Implements PromptRegistryProtocol."""
from pathlib import Path
from string import Template

import yaml


class PromptRegistry:
    """Loads versioned prompt templates from prompts_dir/registry.yaml. Caches prompts in memory."""

    def __init__(self, prompts_dir: str, version: str = "") -> None:
        self._prompts_dir = Path(prompts_dir)
        self._prompts: dict[str, str] = {}
        self._version = version
        self._load_registry()

    def _load_registry(self) -> None:
        registry_path = self._prompts_dir / "registry.yaml"
        with open(registry_path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        self._version = data.get("version") or self._version
        prompts_map = data.get("prompts") or {}
        for name, rel_path in prompts_map.items():
            path = self._prompts_dir / rel_path
            try:
                self._prompts[name] = path.read_text(encoding="utf-8")
            except OSError:
                pass  # skip missing files; test_all_registry_entries_have_files will catch

    def get(self, name: str) -> str:
        """Get raw template text by name. Raises KeyError if not found."""
        if name not in self._prompts:
            raise KeyError(name)
        return self._prompts[name]

    def render(self, name: str, **variables: str) -> str:
        """Get template and substitute $variable placeholders via string.Template (not .format())."""
        template = self.get(name)
        return Template(template).substitute(**variables)

    @property
    def version(self) -> str:
        """Current active prompt version from registry (e.g. 'v1')."""
        return self._version
