use std::path::Path;

use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct SkillManifest {
    pub name: String,
    pub description: String,
    pub version: String,
    pub triggers: Vec<String>,
    pub questions: Vec<String>,
    pub constraints: Vec<String>,
    pub handler: String,
}

impl SkillManifest {
    pub fn from_file(path: impl AsRef<Path>) -> Result<Self> {
        let content = std::fs::read_to_string(path.as_ref())
            .with_context(|| format!("reading skill manifest at {}", path.as_ref().display()))?;
        let manifest: SkillManifest = serde_yaml::from_str(&content)
            .with_context(|| format!("parsing skill manifest at {}", path.as_ref().display()))?;
        Ok(manifest)
    }

    pub fn matches_prompt(&self, prompt: &str) -> bool {
        let lower = prompt.to_lowercase();
        self.triggers
            .iter()
            .any(|trigger| lower.contains(&trigger.to_lowercase()))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn matches_auth_triggers() {
        let manifest = SkillManifest {
            name: "clarify-auth".into(),
            description: "Auth clarification".into(),
            version: "0.1.0".into(),
            triggers: vec!["auth".into(), "login".into()],
            questions: vec![],
            constraints: vec![],
            handler: "handler.py".into(),
        };
        assert!(manifest.matches_prompt("Build me a scalable auth system"));
        assert!(!manifest.matches_prompt("Build a todo app"));
    }
}
