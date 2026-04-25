"""Agent Skills implementation following the official specification.

Reference: https://agentskills.io/specification
"""

import re
import yaml
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field


@dataclass
class SkillProperties:
    """Properties extracted from SKILL.md frontmatter."""

    name: str
    description: str
    location: str
    license: Optional[str] = None
    compatibility: Optional[str] = None
    metadata: Dict[str, str] = field(default_factory=dict)
    allowed_tools: Optional[List[str]] = None

    def to_xml(self) -> str:
        """Generate XML representation for agent prompts."""
        xml_parts = ["<skill>", f"<name>{self.name}</name>"]
        xml_parts.append(f"<description>{self.description}</description>")
        xml_parts.append(f"<location>{self.location}</location>")
        xml_parts.append("</skill>")
        return "\n".join(xml_parts)


@dataclass
class Skill:
    """A loaded skill with full content."""

    properties: SkillProperties
    content: str  # Full SKILL.md content including frontmatter and body
    body: str  # Markdown body (instructions)
    skill_dir: Path = None  # Skill directory path for resource loading

    @classmethod
    def from_file(cls, skill_path: Path) -> "Skill":
        """Load a skill from a directory containing SKILL.md."""
        skill_file = skill_path / "SKILL.md"

        if not skill_file.exists():
            raise ValueError(f"SKILL.md not found in {skill_path}")

        content = skill_file.read_text(encoding="utf-8")
        properties, body = parse_skill_md(content)

        dir_name = skill_path.name
        if properties.name != dir_name:
            raise ValueError(
                f"Skill name '{properties.name}' must match directory name '{dir_name}'"
            )

        properties.location = str(skill_file.absolute())

        return cls(properties=properties, content=content, body=body, skill_dir=skill_path)

    def list_resources(self) -> Dict[str, List[str]]:
        """List available resources in the skill directory.

        Returns:
            Dictionary with resource categories and their file paths
        """
        if not self.skill_dir:
            return {}

        resources = {
            "scripts": [],
            "references": [],
            "assets": [],
            "other": []
        }

        for item in self.skill_dir.rglob("*"):
            if item.is_file() and item.name != "SKILL.md":
                rel_path = str(item.relative_to(self.skill_dir))
                if item.suffix == ".py" or "script" in item.parent.name.lower():
                    resources["scripts"].append(rel_path)
                elif item.suffix in [".json", ".yaml", ".yml", ".csv", ".txt", ".md"] or "reference" in item.parent.name.lower():
                    resources["references"].append(rel_path)
                elif item.suffix in [".png", ".jpg", ".jpeg", ".svg", ".gif"]:
                    resources["assets"].append(rel_path)
                else:
                    resources["other"].append(rel_path)

        return {k: v for k, v in resources.items() if v}

    def load_resource(self, resource_path: str) -> Optional[str]:
        """Load a specific resource file content.

        Args:
            resource_path: Relative path to the resource from skill directory

        Returns:
            File content as string, or None if not found/not readable
        """
        if not self.skill_dir:
            return None

        full_path = self.skill_dir / resource_path
        if not full_path.exists() or not full_path.is_file():
            return None

        try:
            if full_path.suffix in [".png", ".jpg", ".jpeg", ".gif"]:
                return f"[Binary image file: {resource_path}]"
            return full_path.read_text(encoding="utf-8")
        except Exception as e:
            return f"[Error loading resource: {e}]"

    def load_references(self) -> Dict[str, str]:
        """Load all reference documents from the references directory.

        Returns:
            Dictionary mapping file names to their content
        """
        if not self.skill_dir:
            return {}

        references = {}
        ref_dir = self.skill_dir / "references"

        if ref_dir.exists() and ref_dir.is_dir():
            for item in ref_dir.iterdir():
                if item.is_file() and item.suffix in [".md", ".txt", ".json", ".yaml", ".yml", ".csv"]:
                    try:
                        references[item.name] = item.read_text(encoding="utf-8")
                    except Exception as e:
                        references[item.name] = f"[Error loading: {e}]"

        return references

    def get_references_content(self) -> str:
        """Get formatted content of all reference documents.

        Returns:
            Formatted string with all reference documents
        """
        references = self.load_references()
        if not references:
            return ""

        lines = ["## 参考文档\n"]
        for filename, content in references.items():
            lines.append(f"### {filename}\n")
            lines.append(content)
            lines.append("\n")

        return "\n".join(lines)

    def get_resource_summary(self) -> str:
        """Get a summary of available resources for inclusion in prompts."""
        resources = self.list_resources()
        if not resources:
            return ""

        lines = ["\n## 可用资源\n"]
        for category, files in resources.items():
            category_names = {
                "scripts": "脚本",
                "references": "参考文档",
                "assets": "资产文件",
                "other": "其他"
            }
            lines.append(f"- **{category_names.get(category, category)}**: {', '.join(files)}")
        lines.append("\n使用 `load_resource(resource_path)` 访问资源内容。")

        return "\n".join(lines)


def parse_skill_md(content: str) -> tuple[SkillProperties, str]:
    """Parse SKILL.md content into properties and body.

    Args:
        content: Full SKILL.md file content

    Returns:
        Tuple of (SkillProperties, markdown_body)
    """
    # Extract frontmatter
    if not content.startswith("---"):
        raise ValueError("SKILL.md must start with YAML frontmatter (---)")

    # Find the closing ---
    frontmatter_end = content.find("\n---", 3)
    if frontmatter_end == -1:
        raise ValueError("SKILL.md frontmatter must end with ---")

    frontmatter_str = content[4:frontmatter_end]
    body = content[frontmatter_end + 5 :].strip()

    # Parse YAML
    try:
        frontmatter = yaml.safe_load(frontmatter_str)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in frontmatter: {e}")

    # Validate required fields
    if "name" not in frontmatter:
        raise ValueError("SKILL.md must have 'name' field in frontmatter")
    if "description" not in frontmatter:
        raise ValueError("SKILL.md must have 'description' field in frontmatter")

    # Validate name format
    name = frontmatter["name"]
    if not validate_skill_name(name):
        raise ValueError(
            f"Invalid skill name '{name}'. Must be 1-64 chars, lowercase letters, "
            "numbers, hyphens only. Cannot start/end with hyphen."
        )

    # Parse allowed_tools if present
    allowed_tools = None
    if "allowed-tools" in frontmatter:
        allowed_tools = frontmatter["allowed-tools"].split()

    properties = SkillProperties(
        name=name,
        description=frontmatter["description"],
        location="",  # Will be set when loading
        license=frontmatter.get("license"),
        compatibility=frontmatter.get("compatibility"),
        metadata=frontmatter.get("metadata", {}),
        allowed_tools=allowed_tools,
    )

    return properties, body


def validate_skill_name(name: str) -> bool:
    """Validate skill name according to specification.

    Rules:
    - 1-64 characters
    - Lowercase letters (a-z), numbers, hyphens only
    - Cannot start or end with hyphen
    - Cannot contain consecutive hyphens
    """
    if not name or len(name) > 64:
        return False

    pattern = r"^[a-z0-9]+(-[a-z0-9]+)*$"
    return bool(re.match(pattern, name))


class SkillLoader:
    """Discovers and loads Agent Skills from directories."""

    def __init__(self, skills_dir: str = "skills"):
        """Initialize skill loader.

        Args:
            skills_dir: Directory containing skill subdirectories
        """
        self.skills_dir = Path(skills_dir)
        self._skills: Dict[str, Skill] = {}
        self._loaded = False

    def discover(self) -> List[SkillProperties]:
        """Discover all skills and return their properties (without loading full content).

        Returns:
            List of SkillProperties for discovered skills
        """
        if not self.skills_dir.exists():
            return []

        properties_list = []

        for skill_path in self.skills_dir.iterdir():
            if not skill_path.is_dir():
                continue

            skill_file = skill_path / "SKILL.md"
            if not skill_file.exists():
                continue

            try:
                # Only load properties, not full content
                content = skill_file.read_text(encoding="utf-8")
                properties, _ = parse_skill_md(content)
                properties.location = str(skill_file.absolute())
                properties_list.append(properties)
            except ValueError as e:
                print(f"Warning: Failed to load skill {skill_path}: {e}")

        return properties_list

    def load(self) -> Dict[str, Skill]:
        """Load all skills from the skills directory.

        Returns:
            Dictionary mapping skill names to Skill objects
        """
        if self._loaded:
            return self._skills

        if not self.skills_dir.exists():
            self._loaded = True
            return self._skills

        for skill_path in self.skills_dir.iterdir():
            if not skill_path.is_dir():
                continue

            try:
                skill = Skill.from_file(skill_path)
                self._skills[skill.properties.name] = skill
            except ValueError as e:
                print(f"Warning: Failed to load skill {skill_path}: {e}")

        self._loaded = True
        return self._skills

    def get_skill(self, name: str) -> Optional[Skill]:
        """Get a specific skill by name."""
        if not self._loaded:
            self.load()
        return self._skills.get(name)

    def to_prompt(self) -> str:
        """Generate the <available_skills> XML block for agent prompts.

        Returns:
            XML string for use in system prompts
        """
        properties_list = self.discover()

        if not properties_list:
            return ""

        lines = ["<available_skills>"]
        for props in properties_list:
            lines.append(props.to_xml())
        lines.append("</available_skills>")

        return "\n".join(lines)


def validate_skill(skill_path: Path) -> List[str]:
    """Validate a skill directory and return any problems.

    Args:
        skill_path: Path to skill directory

    Returns:
        List of validation error messages (empty if valid)
    """
    problems = []

    skill_file = skill_path / "SKILL.md"
    if not skill_file.exists():
        problems.append(f"SKILL.md not found in {skill_path}")
        return problems

    try:
        content = skill_file.read_text(encoding="utf-8")
        properties, _ = parse_skill_md(content)

        # Check name matches directory
        if properties.name != skill_path.name:
            problems.append(
                f"Skill name '{properties.name}' must match directory name '{skill_path.name}'"
            )

        # Check description length
        if len(properties.description) > 1024:
            problems.append(f"Description exceeds 1024 characters ({len(properties.description)})")

    except ValueError as e:
        problems.append(str(e))

    return problems


# Global loader instance
_skill_loader: Optional[SkillLoader] = None


def get_skill_loader(skills_dir: str = "skills", force_reload: bool = False) -> SkillLoader:
    """Get or create the global skill loader instance.

    Args:
        skills_dir: Directory containing skill subdirectories
        force_reload: If True, create a new instance even if one exists
    """
    global _skill_loader
    if _skill_loader is None or force_reload:
        _skill_loader = SkillLoader(skills_dir)
    return _skill_loader
