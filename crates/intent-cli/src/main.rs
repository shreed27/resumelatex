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

#[derive(Debug, Deserialize)]
struct SkillsListResponse {
    skills: Vec<SkillInfo>,
}

#[derive(Debug, Deserialize)]
struct SkillInfo {
    name: String,
    description: String,
    version: String,
}

#[derive(Debug, Deserialize)]
struct SkillRunResponse {
    skill: String,
    questions: Vec<Question>,
    constraints: Vec<String>,
    matched: bool,
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        Commands::Analyze { prompt, skill } => analyze(&cli.runtime_url, &prompt, skill.as_deref()),
        Commands::Clarify { prompt, skill } => clarify(&cli.runtime_url, &prompt, skill.as_deref()),
        Commands::Contract {
            prompt,
            skill,
            format,
        } => contract(&cli.runtime_url, &prompt, skill.as_deref(), format),
        Commands::Skill { command } => match command {
            SkillCommands::List => list_skills(&cli.runtime_url),
            SkillCommands::Run { name, prompt } => run_skill(&cli.runtime_url, &name, &prompt),
        },
        Commands::Validate { file } => validate_file(&file),
    }
}

fn client() -> Result<reqwest::blocking::Client> {
    reqwest::blocking::Client::builder()
        .timeout(std::time::Duration::from_secs(120))
        .build()
        .context("building HTTP client")
}

fn analyze(runtime_url: &str, prompt: &str, skill: Option<&str>) -> Result<()> {
    let response = post_analyze(runtime_url, prompt, skill)?;
    println!("{}", "IntentOS Analysis".bold().cyan());
    println!();
    println!("Session: {}", response.session_id.dimmed());
    if !response.skills_matched.is_empty() {
        println!(
            "Skills matched: {}",
            response
                .skills_matched
                .iter()
                .map(|s| format!("/{s}"))
                .collect::<Vec<_>>()
                .join(", ")
                .green()
        );
    }
    println!();

    if !response.ambiguities.is_empty() {
        println!("{}", "Ambiguities detected:".yellow().bold());
        for a in &response.ambiguities {
            println!(
                "  [{}] {} — {}",
                a.severity.to_uppercase().red(),
                a.topic.bold(),
                a.description
            );
        }
        println!();
    }

    if !response.questions.is_empty() {
        println!("{}", "Clarifying questions:".green().bold());
        for (i, q) in response.questions.iter().enumerate() {
            println!("  {}. [{}] {}", i + 1, q.topic, q.text);
        }
    } else {
        println!("{}", "No ambiguities detected.".green());
    }

    Ok(())
}

fn clarify(runtime_url: &str, prompt: &str, skill: Option<&str>) -> Result<()> {
    let mut response = post_analyze(runtime_url, prompt, skill)?;
    let mut answers: Vec<Answer> = Vec::new();

    loop {
        if response.questions.is_empty() {
            break;
        }

        println!("{}", "IntentOS Clarification".bold().cyan());
        println!();
