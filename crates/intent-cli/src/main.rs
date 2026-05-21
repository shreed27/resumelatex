use std::io::{self, Write};

use anyhow::{Context, Result};
use clap::{Parser, Subcommand};
use colored::Colorize;
use intent_core::{validate_contract_json, IntentContract};
use serde::{Deserialize, Serialize};

const DEFAULT_RUNTIME_URL: &str = "http://127.0.0.1:8787";

#[derive(Parser)]
#[command(name = "intent", about = "IntentOS — alignment layer for AI agents", version)]
struct Cli {
    #[arg(long, default_value = DEFAULT_RUNTIME_URL, env = "INTENTOS_RUNTIME_URL")]
    runtime_url: String,

    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Detect ambiguities in a prompt
    Analyze {
        prompt: String,
        #[arg(long)]
        skill: Option<String>,
    },
    /// Interactive clarification loop
    Clarify {
        prompt: String,
        #[arg(long)]
        skill: Option<String>,
    },
    /// Full loop: analyze → clarify → contract
    Contract {
        prompt: String,
        #[arg(long)]
        skill: Option<String>,
        #[arg(long, default_value = "markdown")]
        format: OutputFormat,
    },
    /// Skill operations
    Skill {
        #[command(subcommand)]
        command: SkillCommands,
    },
    /// Validate a contract JSON file against schema
    Validate {
        file: String,
    },
}

#[derive(Subcommand)]
enum SkillCommands {
    /// List installed skills
    List,
    /// Run a skill against a prompt
    Run {
        name: String,
        #[arg(long)]
        prompt: String,
    },
}

#[derive(Clone, Copy, Default, clap::ValueEnum)]
enum OutputFormat {
    #[default]
    Markdown,
    Json,
}

#[derive(Debug, Deserialize)]
struct AnalyzeResponse {
    session_id: String,
    ambiguities: Vec<Ambiguity>,
    questions: Vec<Question>,
    skills_matched: Vec<String>,
}

#[derive(Debug, Deserialize)]
struct Ambiguity {
    topic: String,
    description: String,
    severity: String,
}

#[derive(Debug, Deserialize)]
struct Question {
    id: String,
    text: String,
    topic: String,
}

#[derive(Debug, Serialize)]
struct ClarifyRequest {
    session_id: String,
    answers: Vec<Answer>,
}

#[derive(Debug, Clone, Serialize)]
struct Answer {
    question_id: String,
    value: String,
}

#[derive(Debug, Deserialize)]
struct ClarifyResponse {
    session_id: String,
    follow_up_questions: Vec<Question>,
    draft_contract: Option<IntentContract>,
    ready_for_contract: bool,
}

#[derive(Debug, Deserialize)]
struct ContractResponse {
    contract: IntentContract,
    alignment_score: f64,
}

