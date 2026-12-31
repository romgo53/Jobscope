from collections.abc import Callable

from anthropic.types import ToolParam

ALIASES = {
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "k8s": "Kubernetes",
    "event-driven architecture": "Event-Driven Architecture",
    "event-driven architectures": "Event-Driven Architecture",
    "endpoint agent development": "Endpoint Agents",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "storage systems": "Storage",
    "clustered systems development": "Clustered Systems",
}


def normalize_skill(skills: list[str]) -> list[str]:
    """Map each skill to its official name, dropping duplicates and keeping order."""
    if not isinstance(skills, list) or not all(isinstance(s, str) for s in skills):
        raise TypeError("expected a list of strings")
    stripped = (s.strip() for s in skills)
    names = (ALIASES.get(s.lower(), s) for s in stripped if s)
    return list(dict.fromkeys(names))


TOOL_MAP: dict[str, Callable] = {"normalize_skill": normalize_skill}


NORMALIZE_SKILL_TOOL = ToolParam(
    {
        "name": "normalize_skill",
        "description": (
            "Map skill names to their official spellings and drop duplicates. Call it once, "
            "with every skill found in the posting, before giving the final answer."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "skills": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Skill names as written in the posting.",
                }
            },
            "required": ["skills"],
        },
    }
)
