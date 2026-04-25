"""Agent package for AI agent with Agent Skills support.

Reference: https://agentskills.io/specification
"""

from .core import AIAgent, get_agent
from .memory import MemoryManager, get_memory_manager
from .skill_loader import (
    SkillLoader,
    Skill,
    SkillProperties,
    get_skill_loader,
    validate_skill,
)

__all__ = [
    # Core agent
    "AIAgent",
    "get_agent",
    # Memory management
    "MemoryManager",
    "get_memory_manager",
    # Skill loading (Agent Skills specification)
    "SkillLoader",
    "Skill",
    "SkillProperties",
    "get_skill_loader",
    "validate_skill",
]
