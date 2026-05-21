use std::path::PathBuf;

use anyhow::{Context, Result};
use jsonschema::Validator;
use serde_json::Value;

static SCHEMA: &str = include_str!("../../../schemas/intent-contract.v1.json");

pub fn schema_validator() -> Result<Validator> {
    let schema: Value = serde_json::from_str(SCHEMA).context("parsing embedded intent contract schema")?;
    Validator::new(&schema).context("compiling intent contract schema validator")
}

pub fn validate_contract(value: &Value) -> Result<()> {
    let validator = schema_validator()?;
    let errors: Vec<String> = validator
        .iter_errors(value)
        .map(|e| e.to_string())
        .collect();
    if !errors.is_empty() {
        anyhow::bail!("intent contract validation failed:\n{}", errors.join("\n"));
    }
    Ok(())
}

pub fn validate_contract_json(json: &str) -> Result<()> {
    let value: Value = serde_json::from_str(json).context("parsing contract JSON")?;
    validate_contract(&value)
}

pub fn schema_path() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../schemas/intent-contract.v1.json")
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn valid_contract_passes() {
        let contract = json!({
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "original_prompt": "Build auth",
            "intent_summary": "OAuth2 auth",
            "assumptions_resolved": [{
                "topic": "auth_strategy",
                "value": "OAuth2",
                "confidence": "confirmed"
            }],
            "constraints": [{
                "type": "security",
                "rule": "No plaintext passwords",
                "enforce": true
            }],
            "open_questions": [],
            "skills_applied": ["clarify-auth"],
            "created_at": "2026-01-01T00:00:00Z"
        });
        validate_contract(&contract).expect("valid contract should pass");
    }

    #[test]
    fn invalid_contract_fails() {
        let contract = json!({
            "id": "bad",
            "original_prompt": "Build auth"
        });
        assert!(validate_contract(&contract).is_err());
    }
}
