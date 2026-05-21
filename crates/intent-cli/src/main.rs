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

        for q in &response.questions {
            print!("{} [{}]: ", q.text.bold(), q.topic.dimmed());
            io::stdout().flush()?;
            let mut input = String::new();
            io::stdin().read_line(&mut input)?;
            answers.push(Answer {
                question_id: q.id.clone(),
                value: input.trim().to_string(),
            });
        }

        let clarify = post_clarify(runtime_url, &response.session_id, &answers)?;
        response.session_id = clarify.session_id;
        response.questions = clarify.follow_up_questions;

        if clarify.ready_for_contract {
            if let Some(draft) = clarify.draft_contract {
                println!();
                println!("{}", draft.to_markdown());
            }
            break;
        }
    }

    Ok(())
}

fn print_contract_output(contract_resp: &ContractResponse, format: OutputFormat) -> Result<()> {
    match format {
        OutputFormat::Markdown => {
            println!("{}", contract_resp.contract.to_markdown());
            println!(
                "{}",
                format!(
                    "Alignment score: {:.0}%",
                    contract_resp.alignment_score * 100.0
                )
                .dimmed()
            );
        }
        OutputFormat::Json => {
            println!("{}", serde_json::to_string_pretty(&contract_resp.contract)?);
        }
    }
    Ok(())
}

fn contract(
    runtime_url: &str,
    prompt: &str,
    skill: Option<&str>,
    format: OutputFormat,
) -> Result<()> {
    let mut response = post_analyze(runtime_url, prompt, skill)?;
    let mut answers: Vec<Answer> = Vec::new();

    loop {
        for q in &response.questions {
            print!("{} [{}]: ", q.text.bold(), q.topic.dimmed());
            io::stdout().flush()?;
            let mut input = String::new();
            io::stdin().read_line(&mut input)?;
            answers.push(Answer {
                question_id: q.id.clone(),
                value: input.trim().to_string(),
            });
        }

        if response.questions.is_empty() || !answers.is_empty() {
            let clarify = post_clarify(runtime_url, &response.session_id, &answers)?;
            if clarify.ready_for_contract || clarify.follow_up_questions.is_empty() {
                let contract_resp = post_contract(runtime_url, &clarify.session_id)?;
                print_contract_output(&contract_resp, format)?;
                return Ok(());
            }
            response.session_id = clarify.session_id;
            response.questions = clarify.follow_up_questions;
            answers.clear();
        } else {
            break;
        }
    }

    let contract_resp = post_contract(runtime_url, &response.session_id)?;
    print_contract_output(&contract_resp, format)
}

fn list_skills(runtime_url: &str) -> Result<()> {
    let url = format!("{runtime_url}/v1/skills");
    let resp: SkillsListResponse = client()?
        .get(&url)
        .send()
        .context("listing skills")?
        .error_for_status()
        .context("skills request failed")?
        .json()?;

    println!("{}", "Installed Skills".bold().cyan());
    for skill in resp.skills {
        println!(
            "  /{} v{} — {}",
            skill.name.bold(),
            skill.version.dimmed(),
            skill.description
        );
    }
    Ok(())
}

fn run_skill(runtime_url: &str, name: &str, prompt: &str) -> Result<()> {
    let url = format!("{runtime_url}/v1/skills/{name}/run");
    let body = serde_json::json!({ "prompt": prompt });
    let resp: SkillRunResponse = client()?
        .post(&url)
        .json(&body)
        .send()
        .context("running skill")?
        .error_for_status()
        .context("skill run failed")?
        .json()?;

    println!("{}", format!("Skill: /{}", resp.skill).bold().cyan());
    println!("Matched: {}", if resp.matched { "yes".green() } else { "no".red() });
    if !resp.constraints.is_empty() {
        println!("\nConstraints:");
        for c in &resp.constraints {
            println!("  - {c}");
        }
    }
    if !resp.questions.is_empty() {
        println!("\nQuestions:");
        for q in &resp.questions {
            println!("  [{}] {}", q.topic, q.text);
        }
    }
    Ok(())
}

fn validate_file(file: &str) -> Result<()> {
    let content = std::fs::read_to_string(file).with_context(|| format!("reading {file}"))?;
    validate_contract_json(&content)?;
    println!("{}", format!("✓ {file} is valid").green());
    Ok(())
}

fn post_analyze(runtime_url: &str, prompt: &str, skill: Option<&str>) -> Result<AnalyzeResponse> {
    let url = format!("{runtime_url}/v1/analyze");
    let mut body = serde_json::json!({ "prompt": prompt });
    if let Some(s) = skill {
        body["skill"] = serde_json::Value::String(s.to_string());
    }
    client()?
        .post(&url)
        .json(&body)
        .send()
        .context("analyze request")?
        .error_for_status()
        .context("analyze failed")?
        .json()
        .context("parsing analyze response")
}

fn post_clarify(
    runtime_url: &str,
    session_id: &str,
    answers: &[Answer],
) -> Result<ClarifyResponse> {
    let url = format!("{runtime_url}/v1/clarify");
    let body = ClarifyRequest {
        session_id: session_id.to_string(),
        answers: answers.to_vec(),
    };
    client()?
        .post(&url)
        .json(&body)
        .send()
        .context("clarify request")?
        .error_for_status()
        .context("clarify failed")?
        .json()
        .context("parsing clarify response")
}

fn post_contract(runtime_url: &str, session_id: &str) -> Result<ContractResponse> {
    let url = format!("{runtime_url}/v1/contract");
    let body = serde_json::json!({ "session_id": session_id });
    client()?
        .post(&url)
        .json(&body)
        .send()
        .context("contract request")?
        .error_for_status()
        .context("contract failed")?
        .json()
        .context("parsing contract response")
}
