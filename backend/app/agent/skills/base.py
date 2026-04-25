"""Base class for Skills."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BaseSkill(ABC):
    """Abstract base class for all skills."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the skill name."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Return the skill description."""
        pass

    @property
    def enabled(self) -> bool:
        """Return whether the skill is enabled."""
        return True

    @abstractmethod
    def can_handle(self, query: str) -> bool:
        """Determine if this skill can handle the given query."""
        pass

    @abstractmethod
    async def execute(self, query: str) -> str:
        """Execute the skill and return the result."""
        pass

    def to_dict(self) -> Dict[str, Any]:
        """Convert skill info to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "enabled": self.enabled,
        }
