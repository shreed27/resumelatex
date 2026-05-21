use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum Confidence {
    Confirmed,
    Inferred,
    Default,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct AssumptionResolved {
    pub topic: String,
    pub value: String,
    pub confidence: Confidence,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ConstraintType {
    Security,
    Architecture,
    Performance,
    Compliance,
    Behavior,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct Constraint {
    #[serde(rename = "type")]
    pub constraint_type: ConstraintType,
    pub rule: String,
    pub enforce: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct IntentContract {
    pub id: String,
    pub original_prompt: String,
    pub intent_summary: String,
    pub assumptions_resolved: Vec<AssumptionResolved>,
    pub constraints: Vec<Constraint>,
    pub open_questions: Vec<String>,
    pub skills_applied: Vec<String>,
    pub created_at: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub alignment_score: Option<f64>,
}

impl IntentContract {
    pub fn to_markdown(&self) -> String {
        let mut md = String::new();
        md.push_str("# Intent Contract\n\n");
        md.push_str(&format!("**ID:** `{}`\n\n", self.id));
        md.push_str(&format!("**Created:** {}\n\n", self.created_at));
        md.push_str("## Original Prompt\n\n");
        md.push_str(&format!("> {}\n\n", self.original_prompt));
        md.push_str("## Intent Summary\n\n");
        md.push_str(&format!("{}\n\n", self.intent_summary));

        if let Some(score) = self.alignment_score {
            md.push_str(&format!("**Alignment Score:** {:.0}%\n\n", score * 100.0));
        }

        if !self.assumptions_resolved.is_empty() {
            md.push_str("## Resolved Assumptions\n\n");
            md.push_str("| Topic | Value | Confidence |\n");
            md.push_str("|-------|-------|------------|\n");
            for a in &self.assumptions_resolved {
                md.push_str(&format!(
                    "| {} | {} | {:?} |\n",
                    a.topic, a.value, a.confidence
                ));
            }
            md.push('\n');
        }

        if !self.constraints.is_empty() {
            md.push_str("## Constraints\n\n");
            for c in &self.constraints {
                let enforce = if c.enforce { "enforce" } else { "advisory" };
                md.push_str(&format!(
                    "- **[{:?}]** {} _({})_\n",
                    c.constraint_type, c.rule, enforce
                ));
            }
            md.push('\n');
        }

        if !self.skills_applied.is_empty() {
            md.push_str("## Skills Applied\n\n");
            for skill in &self.skills_applied {
                md.push_str(&format!("- `/{skill}`\n"));
            }
            md.push('\n');
        }

        if !self.open_questions.is_empty() {
            md.push_str("## Open Questions\n\n");
            for q in &self.open_questions {
                md.push_str(&format!("- {q}\n"));
            }
        }

        md
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn markdown_includes_summary() {
        let contract = IntentContract {
            id: "test-id".into(),
            original_prompt: "Build auth".into(),
            intent_summary: "OAuth2 auth system".into(),
            assumptions_resolved: vec![],
            constraints: vec![],
            open_questions: vec![],
            skills_applied: vec!["clarify-auth".into()],
            created_at: "2026-01-01T00:00:00Z".into(),
            alignment_score: Some(0.92),
        };
        let md = contract.to_markdown();
        assert!(md.contains("OAuth2 auth system"));
        assert!(md.contains("clarify-auth"));
    }
}
