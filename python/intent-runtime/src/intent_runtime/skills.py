from dataclasses import dataclass
from pathlib import Path

import yaml

from intent_runtime.config import settings
from intent_runtime.models import Question


@dataclass
class SkillManifest:
    name: str
    description: str
    version: str
    triggers: list[str]
    questions: list[str]
    constraints: list[str]
    handler: str
    path: Path

    def matches_prompt(self, prompt: str) -> bool:
        lower = prompt.lower()
        return any(trigger.lower() in lower for trigger in self.triggers)

    def to_questions(self) -> list[Question]:
        templates = QUESTION_TEMPLATES.get(self.name, {})
        result: list[Question] = []
        for topic in self.questions:
            text = templates.get(topic, f"Please clarify: {topic.replace('_', ' ')}?")
            result.append(
                Question(
                    id=f"{self.name}-{topic}",
                    text=text,
                    topic=topic,
                )
            )
        return result


QUESTION_TEMPLATES: dict[str, dict[str, str]] = {
    "clarify-auth": {
        "auth_strategy": "Which authentication strategy should be used (OAuth2, JWT, session cookies, SSO)?",
        "session_model": "How should sessions be managed (stateless JWT, server-side sessions, refresh tokens)?",
        "rbac_requirements": "What roles and permissions are required (e.g., admin/user, fine-grained RBAC)?",
        "scale_assumptions": "What scale do you expect (users, requests/sec, multi-region)?",
    }
}


class SkillLoader:
    def __init__(self, skills_dir: Path | None = None) -> None:
        self.skills_dir = skills_dir or settings.skills_path

    def list_skills(self) -> list[SkillManifest]:
        skills: list[SkillManifest] = []
        if not self.skills_dir.exists():
            return skills
        for skill_dir in sorted(self.skills_dir.iterdir()):
            manifest_path = skill_dir / "skill.yaml"
            if manifest_path.exists():
                skills.append(self._load_manifest(manifest_path))
        return skills

    def get_skill(self, name: str) -> SkillManifest | None:
        manifest_path = self.skills_dir / name / "skill.yaml"
        if not manifest_path.exists():
            return None
        return self._load_manifest(manifest_path)

    def match_skills(self, prompt: str, explicit_skill: str | None = None) -> list[SkillManifest]:
        if explicit_skill:
            skill = self.get_skill(explicit_skill)
            return [skill] if skill else []
        return [s for s in self.list_skills() if s.matches_prompt(prompt)]

    def _load_manifest(self, path: Path) -> SkillManifest:
        with path.open() as f:
            data = yaml.safe_load(f)
        return SkillManifest(
            name=data["name"],
            description=data.get("description", ""),
            version=data.get("version", "0.1.0"),
            triggers=data.get("triggers", []),
            questions=data.get("questions", []),
            constraints=data.get("constraints", []),
            handler=data.get("handler", "handler.py"),
            path=path.parent,
        )
