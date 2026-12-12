//! OpenKrillion's server-authoritative game service.
//!
//! The browser client remains a static JavaScript app so its existing canvas,
//! animation, audio, and accessibility behavior is unchanged. All server
//! routes, answer matching, timing, ownership, scoring, and persistence live here.
//! This should fix API issues

use chrono::{DateTime, Days, NaiveDate, TimeZone, Utc};
use chrono_tz::America::New_York;
use http_body_util::BodyExt;
use libsql::{Builder, Connection, Database, Row};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{collections::HashMap, env, fs, sync::{Arc, OnceLock as StdOnceLock}, time::{SystemTime, UNIX_EPOCH}};
use tokio::sync::OnceCell;
use unicode_normalization::{char::is_combining_mark, UnicodeNormalization};
use url::form_urlencoded;
use uuid::Uuid;
use vercel_runtime::{Error, Request, Response, ResponseBody};

const ROUND_MS: i64 = 25_000;
const PREVIEW_MS: i64 = 3_000;
const ROUND_COUNT: usize = 7;
const MAX_BODY: usize = 8_000;
const TIERS: [(&str, i64); 6] = [
    ("plankton", 10), ("tooclever", 15), ("schooler", 30),
    ("rare", 60), ("deepcut", 85), ("krillion", 100),
];
const SCHEMA: &str = r#"
CREATE TABLE IF NOT EXISTS puzzles (
  date TEXT PRIMARY KEY,
  day_number INTEGER NOT NULL,
  source TEXT NOT NULL,
  content TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY,
  player TEXT NOT NULL,
  date TEXT NOT NULL,
  mode TEXT NOT NULL CHECK(mode IN ('daily','practice')),
  next_round INTEGER NOT NULL DEFAULT 0,
  round_start INTEGER,
  paused_at INTEGER,
  completed INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS one_daily_per_player ON runs(player,date) WHERE mode='daily';
CREATE INDEX IF NOT EXISTS daily_results ON runs(date,mode,completed);
CREATE TABLE IF NOT EXISTS answers (
  run_id TEXT NOT NULL REFERENCES runs(id),
  round INTEGER NOT NULL,
  raw_answer TEXT,
  answer TEXT,
  tier TEXT,
  score INTEGER NOT NULL CHECK(score IN (0,10,15,30,60,85,100)),
  created_at INTEGER NOT NULL,
  PRIMARY KEY(run_id,round)
);
CREATE TABLE IF NOT EXISTS rate_limits (
  key TEXT NOT NULL,
  window INTEGER NOT NULL,
  count INTEGER NOT NULL DEFAULT 1,
  PRIMARY KEY(key,window)
);
CREATE TABLE IF NOT EXISTS feedback (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  player TEXT NOT NULL,
  date TEXT NOT NULL,
  kind TEXT NOT NULL,
  text TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
"#;

static DATABASE: OnceCell<Arc<Database>> = OnceCell::const_new();
static QUESTION_BANK: StdOnceLock<Result<Vec<Prompt>, String>> = StdOnceLock::new();

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Answer {
    pub answer: String,
    pub tier: String,
    #[serde(default)]
    pub aliases: Vec<String>,
    #[serde(default)]
    pub quip: Option<String>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Prompt {
    pub id: String,
    pub text: String,
    #[serde(default)]
    pub answers: Vec<Answer>,
}

#[derive(Deserialize)]
struct QuestionBank {
    prompts: Vec<Prompt>,
}

#[derive(Clone, Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Puzzle {
    pub date: String,
    pub day_number: i64,
    pub source: String,
    pub prompts: Vec<Prompt>,
    #[serde(default)]
    pub sample: bool,
}

#[derive(Clone, Debug)]
struct Run {
    id: String,
    player: String,
    date: String,
    mode: String,
    next_round: i64,
    round_start: Option<i64>,
    paused_at: Option<i64>,
    completed: bool,
    created_at: i64,
}

#[derive(Clone)]
struct ApiResponse {
    status: u16,
    body: Value,
    headers: Vec<(String, String)>,
}

impl ApiResponse {
    fn json(body: Value) -> Self { Self { status: 200, body, headers: vec![] } }
    fn fail(message: &str, status: u16) -> Self { Self { status, body: json!({"error":message}), headers: vec![] } }
    fn with_header(mut self, name: &str, value: String) -> Self {
        self.headers.push((name.to_owned(), value)); self
    }
}

fn now_ms() -> i64 {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_millis() as i64
}

pub fn et_date_at(now: i64) -> String {
    let utc = DateTime::<Utc>::from_timestamp_millis(now).unwrap_or_else(Utc::now);
    utc.with_timezone(&New_York).format("%Y-%m-%d").to_string()
}

pub fn et_date() -> String { et_date_at(now_ms()) }

pub fn reset_at(date: &str) -> i64 {
    let day = NaiveDate::parse_from_str(date, "%Y-%m-%d").unwrap_or_else(|_| Utc::now().date_naive());
    let next = day.checked_add_days(Days::new(1)).unwrap_or(day);
    let local_midnight = New_York.from_local_datetime(&next.and_hms_opt(0, 0, 0).unwrap()).single()
        .unwrap_or_else(|| New_York.from_utc_datetime(&next.and_hms_opt(5, 0, 0).unwrap()));
    local_midnight.with_timezone(&Utc).timestamp_millis()
}

fn day_number(date: &str) -> i64 {
    let today = NaiveDate::parse_from_str(date, "%Y-%m-%d").unwrap_or_else(|_| Utc::now().date_naive());
    let origin = NaiveDate::from_ymd_opt(2026, 7, 16).unwrap();
    today.signed_duration_since(origin).num_days() + 1
}

fn normalize(value: &str) -> String {
    let mut out = String::new();
    for c in value.nfkd() {
        if is_combining_mark(c) { continue; }
        if c == '&' { out.push_str("and"); }
        else if c.is_ascii_alphanumeric() { out.push(c.to_ascii_lowercase()); }
    }
    out
}

fn edit_distance(a: &str, b: &str, limit: usize) -> usize {
    let aa: Vec<char> = a.chars().collect();
    let bb: Vec<char> = b.chars().collect();
    if aa.len().abs_diff(bb.len()) > limit { return limit + 1; }
    let mut row: Vec<usize> = (0..=bb.len()).collect();
    for i in 1..=aa.len() {
        let mut next = vec![i; bb.len() + 1];
        for j in 1..=bb.len() {
            next[j] = (next[j - 1] + 1).min(row[j] + 1).min(row[j - 1] + usize::from(aa[i - 1] != bb[j - 1]));
        }
        if *next.iter().min().unwrap_or(&usize::MAX) > limit { return limit + 1; }
        row = next;
    }
    row[bb.len()]
}

#[derive(Clone, Debug)]
struct MatchedAnswer { answer: Answer, correction: bool }

fn match_answer(input: &str, answers: &[Answer]) -> Option<MatchedAnswer> {
    let key = normalize(input);
    if key.is_empty() || key.len() > 256 { return None; }
    let common_aliases: HashMap<&str, Vec<&str>> = HashMap::from([
        ("mashedpotatoes", vec!["mashed", "mash"]),
        ("frenchfries", vec!["fries"]),
        ("bakedpotato", vec!["baked potato", "jacket potato"]),
    ]);
    let mut entries: Vec<(String, usize)> = Vec::new();
    for (index, item) in answers.iter().enumerate() {
        entries.push((normalize(&item.answer), index));
        for alias in &item.aliases { entries.push((normalize(alias), index)); }
        if let Some(aliases) = common_aliases.get(normalize(&item.answer).as_str()) {
            for alias in aliases { entries.push((normalize(alias), index)); }
        }
    }
    if let Some((_, index)) = entries.iter().find(|(candidate, _)| candidate == &key) {
        let answer = answers[*index].clone();
        return Some(MatchedAnswer { correction: key != normalize(&answer.answer), answer });
    }
    let allowance = if key.len() < 4 { 0 } else if key.len() < 8 { 1 } else { 2 };
    let mut candidates: Vec<(usize, usize)> = entries.iter()
        .map(|(candidate, index)| (edit_distance(&key, candidate, allowance), *index))
        .filter(|(distance, _)| *distance <= allowance)
        .collect();
    candidates.sort_by_key(|(distance, _)| *distance);
    if candidates.is_empty() { return None; }
    let first = candidates[0];
    let ambiguous = candidates.get(1).map(|second| {
        first.0 == second.0 && answers[first.1].answer != answers[second.1].answer
    }).unwrap_or(false);
    if ambiguous { return None; }
    Some(MatchedAnswer { answer: answers[first.1].clone(), correction: true })
}

fn question_bank() -> Result<&'static [Prompt], String> {
    let parsed = QUESTION_BANK.get_or_init(|| {
        let bank: QuestionBank = serde_json::from_str(include_str!("../data/question_bank.json"))
            .map_err(|e| e.to_string())?;
        Ok(bank.prompts)
    });
    match parsed {
        Ok(prompts) => Ok(prompts.as_slice()),
        Err(error) => Err(error.clone()),
    }
}

// `seed` is the date for the shared daily puzzle and the unique run ID for
// practice.  Ranking by SHA-256 keeps selection reproducible within a run,
// without introducing a platform-specific random-number dependency.
fn sample_puzzle(date: &str, seed: &str, practice: bool) -> Result<Puzzle, String> {
    let all = question_bank()?;
    let category_count = all.len();
    let mut ranked: Vec<([u8; 32], &Prompt)> = all.iter()
        .map(|prompt| (Sha256::digest(format!("{seed}:{}", prompt.id).as_bytes()).into(), prompt))
        .collect();
    ranked.sort_by_key(|(rank, _)| *rank);
    let prompts = ranked.into_iter().take(ROUND_COUNT).map(|(_, prompt)| (*prompt).clone()).collect();
    let source_kind = if practice { "randomized practice" } else { "daily sample" };
    Ok(Puzzle {
        date: date.to_owned(), day_number: day_number(date),
        source: format!("OpenKrillion {source_kind} bank · {category_count} categories"),
        prompts, sample: true,
    })
}

async fn database() -> Result<Arc<Database>, String> {
    DATABASE.get_or_try_init(|| async {
        let built = match (env::var("TURSO_DATABASE_URL"), env::var("TURSO_AUTH_TOKEN")) {
            (Ok(url), Ok(token)) if !url.is_empty() && !token.is_empty() => {
                Builder::new_remote(url, token).build().await.map_err(|e| e.to_string())?
            }
            _ if env::var("VERCEL").unwrap_or_default() == "1"
                && env::var("VERCEL_ENV").unwrap_or_default() != "development" => {
                return Err("Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN in Vercel to enable persistent storage.".to_owned());
            }
            _ => {
                let path = env::var("LOCAL_DATABASE_PATH").unwrap_or_else(|_| "data/openkrillion.db".to_owned());
                if let Some(parent) = std::path::Path::new(&path).parent() {
                    fs::create_dir_all(parent).map_err(|e| e.to_string())?;
                }
                Builder::new_local(path).build().await.map_err(|e| e.to_string())?
            }
        };
        let conn = built.connect().map_err(|e| e.to_string())?;
        conn.execute_batch(SCHEMA).await.map_err(|e| e.to_string())?;
        // Existing deployments may have the original initial migration without pause support.
        let _ = conn.execute("ALTER TABLE runs ADD COLUMN paused_at INTEGER", ()).await;
        Ok(Arc::new(built))
    }).await.map(Arc::clone)
}

async fn connection() -> Result<Connection, String> {
    database().await?.connect().map_err(|e| e.to_string())
}

fn row_string(row: &Row, index: i32) -> Result<String, String> {
    row.get::<String>(index).map_err(|e| e.to_string())
}

async fn get_run(conn: &Connection, id: &str, player: &str) -> Result<Option<Run>, String> {
    if Uuid::parse_str(id).is_err() { return Ok(None); }
    let mut rows = conn.query(
        "SELECT id,player,date,mode,next_round,round_start,paused_at,completed,created_at FROM runs WHERE id=?1 AND player=?2",
        libsql::params![id, player],
    ).await.map_err(|e| e.to_string())?;
    let Some(row) = rows.next().await.map_err(|e| e.to_string())? else { return Ok(None); };
    Ok(Some(Run {
        id: row_string(&row, 0)?, player: row_string(&row, 1)?, date: row_string(&row, 2)?, mode: row_string(&row, 3)?,
        next_round: row.get::<i64>(4).map_err(|e| e.to_string())?,
        round_start: row.get::<Option<i64>>(5).map_err(|e| e.to_string())?,
        paused_at: row.get::<Option<i64>>(6).map_err(|e| e.to_string())?,
        completed: row.get::<i64>(7).map_err(|e| e.to_string())? != 0,
        created_at: row.get::<i64>(8).map_err(|e| e.to_string())?,
    }))
}

fn prompt_dto(puzzle: &Puzzle) -> Value {
    json!({
        "date":puzzle.date,"dayNumber":puzzle.day_number,"sample":puzzle.sample,"source":puzzle.source,
        "resetsAt":reset_at(&puzzle.date),
        "prompts":puzzle.prompts.iter().map(|p| json!({"id":p.id,"text":p.text})).collect::<Vec<_>>(),
    })
}

async fn puzzle_for(conn: &Connection, date: &str) -> Result<Puzzle, String> {
    let mut rows = conn.query("SELECT content FROM puzzles WHERE date=?1", [date]).await.map_err(|e| e.to_string())?;
    if let Some(row) = rows.next().await.map_err(|e| e.to_string())? {
        let content = row.get::<String>(0).map_err(|e| e.to_string())?;
        let stored: Puzzle = serde_json::from_str(&content).map_err(|e| e.to_string())?;
        // Upgrade an old local sample snapshot only when no daily run exists for
        // that date.  This preserves any in-progress or completed daily dive.
        if stored.sample {
            let expected_source = format!("OpenKrillion daily sample bank · {} categories", question_bank()?.len());
            if stored.source != expected_source {
                let mut runs = conn.query("SELECT COUNT(*) FROM runs WHERE date=?1 AND mode='daily'", [date]).await.map_err(|e| e.to_string())?;
                let has_runs = if let Some(row) = runs.next().await.map_err(|e| e.to_string())? {
                    row.get::<i64>(0).map_err(|e| e.to_string())? > 0
                } else { false };
                if !has_runs {
                    let refreshed = sample_puzzle(date, date, false)?;
                    let refreshed_content = serde_json::to_string(&refreshed).map_err(|e| e.to_string())?;
                    conn.execute(
                        "UPDATE puzzles SET day_number=?1,source=?2,content=?3,updated_at=CURRENT_TIMESTAMP WHERE date=?4",
                        libsql::params![refreshed.day_number, refreshed.source.as_str(), refreshed_content.as_str(), date],
                    ).await.map_err(|e| e.to_string())?;
                    return Ok(refreshed);
                }
            }
        }
        return Ok(stored);
    }
    if env::var("REFERENCE_SYNC").unwrap_or_default() == "true" && date == et_date() {
        if let Ok(puzzle) = sync_puzzle(conn, date).await { return Ok(puzzle); }
    }
    sample_puzzle(date, date, false)
}

async fn puzzle_for_run(conn: &Connection, run: &Run) -> Result<Puzzle, String> {
    if run.mode == "practice" {
        sample_puzzle(&run.date, &format!("practice:{}", run.id), true)
    } else {
        puzzle_for(conn, &run.date).await
    }
}

async fn save_sample(conn: &Connection, puzzle: &Puzzle) -> Result<(), String> {
    if puzzle.sample {
        let content = serde_json::to_string(puzzle).map_err(|e| e.to_string())?;
        conn.execute(
            "INSERT OR IGNORE INTO puzzles(date,day_number,source,content) VALUES(?1,?2,?3,?4)",
            libsql::params![puzzle.date.as_str(), puzzle.day_number, puzzle.source.as_str(), content],
        ).await.map_err(|e| e.to_string())?;
    }
    Ok(())
}

async fn validate_reference(date: &str, today: &Value, reveal: &Value) -> Result<Puzzle, String> {
    if today.get("date").and_then(Value::as_str) != Some(date)
        || reveal.get("date").and_then(Value::as_str) != Some(date) {
        return Err("Reference puzzle date mismatch".to_owned());
    }
    let today_prompts = today.get("prompts").and_then(Value::as_array).ok_or("Missing daily prompts")?;
    let reveal_prompts = reveal.get("prompts").and_then(Value::as_array).ok_or("Missing reveal prompts")?;
    if today_prompts.len() != ROUND_COUNT || reveal_prompts.len() != ROUND_COUNT {
        return Err("Reference puzzle must contain seven prompts".to_owned());
    }
    let mut prompts = Vec::new();
    for prompt in today_prompts {
        let id = prompt.get("id").and_then(Value::as_str).ok_or("Missing prompt ID")?;
        let text = prompt.get("text").and_then(Value::as_str).ok_or("Missing prompt text")?;
        let reveal_prompt = reveal_prompts.iter().find(|item| {
            item.get("id").and_then(Value::as_str) == Some(id)
                && item.get("text").and_then(Value::as_str) == Some(text)
        }).ok_or("Daily and reveal prompts do not match")?;
        let raw_answers = reveal_prompt.get("answers").and_then(Value::as_array).ok_or("Missing reference answer set")?;
        let mut answers = Vec::new();
        for raw in raw_answers {
            let Some(answer) = raw.get("answer").and_then(Value::as_str) else { continue; };
            let Some(tier) = raw.get("tier").and_then(Value::as_str) else { continue; };
            if !TIERS.iter().any(|(known, _)| *known == tier) { continue; }
            let aliases = raw.get("aliases").and_then(Value::as_array).map(|a| a.iter().filter_map(Value::as_str).map(str::to_owned).collect()).unwrap_or_default();
            answers.push(Answer { answer: answer.to_owned(), tier: tier.to_owned(), aliases, quip: raw.get("quip").and_then(Value::as_str).map(str::to_owned) });
        }
        if answers.is_empty() { return Err("Reference answer set is empty".to_owned()); }
        prompts.push(Prompt { id:id.to_owned(), text:text.to_owned(), answers });
    }
    Ok(Puzzle {
        date: date.to_owned(), day_number: today.get("dayNumber").and_then(Value::as_i64).unwrap_or_else(|| day_number(date)),
        source: "Reference snapshot from krillion.io".to_owned(), prompts, sample: false,
    })
}

async fn sync_puzzle(conn: &Connection, date: &str) -> Result<Puzzle, String> {
    let client = reqwest::Client::builder().timeout(std::time::Duration::from_secs(12)).user_agent("OpenKrillion/2.0 (+https://openkrillion.com/about)").build().map_err(|e| e.to_string())?;
    let today_url = "https://krillion.io/api/today";
    let reveal_url = format!("https://krillion.io/api/reveal?date={date}");
    let (today_response, reveal_response) = tokio::try_join!(client.get(today_url).send(), client.get(reveal_url).send()).map_err(|_| "Reference service unavailable".to_owned())?;
    if !today_response.status().is_success() || !reveal_response.status().is_success() { return Err("Reference service unavailable".to_owned()); }
    let (today, reveal): (Value, Value) = tokio::try_join!(today_response.json(), reveal_response.json()).map_err(|e| e.to_string())?;
    let puzzle = validate_reference(date, &today, &reveal).await?;
    let content = serde_json::to_string(&puzzle).map_err(|e| e.to_string())?;
    conn.execute(
        "INSERT INTO puzzles(date,day_number,source,content) VALUES(?1,?2,?3,?4) ON CONFLICT(date) DO UPDATE SET day_number=excluded.day_number, source=excluded.source, content=excluded.content, updated_at=CURRENT_TIMESTAMP",
        libsql::params![puzzle.date.as_str(), puzzle.day_number, puzzle.source.as_str(), content],
    ).await.map_err(|e| e.to_string())?;
    Ok(puzzle)
}

async fn state(conn: &Connection, run: &Run) -> Result<Value, String> {
    let puzzle = puzzle_for_run(conn, run).await?;
    let mut rows = conn.query(
        "SELECT round,raw_answer,answer,tier,score FROM answers WHERE run_id=?1 ORDER BY round", [run.id.as_str()]
    ).await.map_err(|e| e.to_string())?;
    let mut results = Vec::new();
    let mut score = 0i64;
    while let Some(row) = rows.next().await.map_err(|e| e.to_string())? {
        let raw_answer = row.get::<Option<String>>(1).map_err(|e| e.to_string())?;
        let answer = row.get::<Option<String>>(2).map_err(|e| e.to_string())?;
        let tier = row.get::<Option<String>>(3).map_err(|e| e.to_string())?;
        let result_score = row.get::<i64>(4).map_err(|e| e.to_string())?;
        score += result_score;
        results.push(json!({
            "round":row.get::<i64>(0).map_err(|e|e.to_string())?,
            "rawAnswer":raw_answer,"answer":answer,"tier":tier,"score":result_score,
        }));
    }
    let mut body = prompt_dto(&puzzle);
    body["runId"] = json!(run.id);
    body["mode"] = json!(run.mode);
    body["round"] = json!(run.next_round);
    body["roundStart"] = run.round_start.map(Value::from).unwrap_or(Value::Null);
    body["pausedAt"] = run.paused_at.map(Value::from).unwrap_or(Value::Null);
    body["serverNow"] = json!(now_ms());
    body["completed"] = json!(run.completed);
    body["results"] = json!(results);
    body["score"] = json!(score);
    Ok(body)
}

async fn rate_limit(conn: &Connection, req_headers: &http::HeaderMap, player: &str) -> Result<bool, String> {
    let window = now_ms() / 60_000;
    let ip = req_headers.get("x-forwarded-for").or_else(|| req_headers.get("x-real-ip"))
        .and_then(|v|v.to_str().ok()).unwrap_or("local").split(',').next().unwrap_or("local").trim();
    let raw = format!("{player}|{ip}|{window}");
    let key = format!("{:x}", Sha256::digest(raw.as_bytes()));
    let mut rows = conn.query(
        "INSERT INTO rate_limits(key,window,count) VALUES(?1,?2,1) ON CONFLICT(key,window) DO UPDATE SET count=count+1 RETURNING count",
        libsql::params![key.as_str(), window],
    ).await.map_err(|e| e.to_string())?;
    let count = match rows.next().await.map_err(|e| e.to_string())? {
        Some(row) => row.get::<i64>(0).map_err(|e|e.to_string())?,
        None => 101,
    };
    while rows.next().await.map_err(|e| e.to_string())?.is_some() {}
    drop(rows);
    if count == 1 { conn.execute("DELETE FROM rate_limits WHERE window<?1", [window - 5]).await.map_err(|e|e.to_string())?; }
    Ok(count <= 100)
}

fn query_param(query: Option<&str>, name: &str) -> Option<String> {
    form_urlencoded::parse(query.unwrap_or("").as_bytes())
        .find(|(key, _)| key == name).map(|(_, value)| value.into_owned())
}

fn player_from_cookie(headers: &http::HeaderMap) -> Option<String> {
    let cookie = headers.get("cookie")?.to_str().ok()?;
    cookie.split(';').find_map(|part| {
        let (key, value) = part.trim().split_once('=')?;
        if key == "ok_player" && Uuid::parse_str(value).is_ok() { Some(value.to_owned()) } else { None }
    })
}

fn origin_for(headers: &http::HeaderMap) -> String {
    let host = headers.get("host").and_then(|v|v.to_str().ok()).unwrap_or("localhost");
    let scheme = headers.get("x-forwarded-proto").and_then(|v|v.to_str().ok())
        .unwrap_or_else(|| if host.starts_with("localhost") || host.starts_with("127.0.0.1") { "http" } else { "https" });
    format!("{scheme}://{host}")
}

fn is_secure(headers: &http::HeaderMap) -> bool {
    headers.get("x-forwarded-proto").and_then(|v|v.to_str().ok()).map(|v|v.eq_ignore_ascii_case("https"))
        .unwrap_or_else(|| !headers.get("host").and_then(|v|v.to_str().ok()).unwrap_or_default().starts_with("localhost"))
}

async fn handle_api(
    route: &str, method: &str, query: Option<&str>, headers: &http::HeaderMap, raw_body: &[u8],
) -> Result<ApiResponse, String> {
    let date = et_date();
    let player = player_from_cookie(headers).unwrap_or_default();

    if method == "GET" && route == "/api/today" {
        let conn = connection().await?;
        return Ok(ApiResponse::json(prompt_dto(&puzzle_for(&conn, &date).await?)));
    }
    if method == "GET" && route == "/api/health" {
        let conn = connection().await?;
        conn.query("SELECT 1", ()).await.map_err(|e|e.to_string())?;
        return Ok(ApiResponse::json(json!({"ok":true,"name":"OpenKrillion","database":true,"storage":true})));
    }
    if method == "GET" && route == "/api/state" {
        let conn = connection().await?;
        let Some(run) = get_run(&conn, &query_param(query,"run").unwrap_or_default(), &player).await? else {
            return Ok(ApiResponse::fail("Dive not found on this browser.",404));
        };
        return Ok(ApiResponse::json(state(&conn,&run).await?));
    }
    if method == "GET" && route == "/api/review" {
        let conn = connection().await?;
        let Some(run) = get_run(&conn, &query_param(query,"run").unwrap_or_default(), &player).await? else {
            return Ok(ApiResponse::fail("Dive not found on this browser.",404));
        };
        if !run.completed { return Ok(ApiResponse::fail("Finish your dive before opening the answer sheet.",403)); }
        let puzzle = puzzle_for_run(&conn, &run).await?;
        let mut population_rows = conn.query(
            "SELECT r.id,COALESCE(SUM(a.score),0) AS score FROM runs r JOIN answers a ON a.run_id=r.id WHERE r.date=?1 AND r.mode='daily' AND r.completed=1 GROUP BY r.id",
            [run.date.as_str()],
        ).await.map_err(|e|e.to_string())?;
        let own_state = state(&conn,&run).await?;
        let own_score = own_state.get("score").and_then(Value::as_i64).unwrap_or(0);
        let mut population = 0usize;
        let mut better = 0usize;
        let mut dist = vec![0usize;71];
        while let Some(row) = population_rows.next().await.map_err(|e|e.to_string())? {
            let id = row_string(&row,0)?;
            if id == run.id { continue; }
            let score = row.get::<i64>(1).map_err(|e|e.to_string())?;
            population += 1;
            if score < own_score { better += 1; }
            let index = (score / 10).clamp(0,70) as usize;
            dist[index] += 1;
        }
        let mut prompts: Vec<Value> = Vec::new();
        for prompt in puzzle.prompts {
            let mut answers: Vec<Value> = prompt.answers.into_iter().map(|a| {
                let score = tier_score(&a.tier).unwrap_or(0);
                let mut value = serde_json::to_value(a).unwrap_or(Value::Null);
                value["score"] = json!(score); value
            }).collect();
            answers.sort_by(|a,b| {
                let sa = a.get("score").and_then(Value::as_i64).unwrap_or(0);
                let sb = b.get("score").and_then(Value::as_i64).unwrap_or(0);
                sb.cmp(&sa).then_with(|| a.get("answer").and_then(Value::as_str).unwrap_or("").cmp(b.get("answer").and_then(Value::as_str).unwrap_or("")))
            });
            prompts.push(json!({"id":prompt.id,"text":prompt.text,"answers":answers}));
        }
        return Ok(ApiResponse::json(json!({
            "prompts":prompts,"population":population,
            "betterThan":if population>=5 { json!((better as f64/population as f64*100.0).round() as i64) } else { Value::Null },
            "dist":dist,
        })));
    }

    if route == "/api/cron/sync" && method == "GET" {
        let token=env::var("CRON_SECRET").unwrap_or_default();
        let auth=headers.get("authorization").and_then(|v|v.to_str().ok()).unwrap_or("");
        if token.is_empty() || auth != format!("Bearer {token}") { return Ok(ApiResponse::fail("Not found.",404)); }
        let conn=connection().await?;
        let puzzle=sync_puzzle(&conn,&date).await?;
        return Ok(ApiResponse::json(json!({"date":puzzle.date,"rounds":puzzle.prompts.len()})));
    }

    if method != "POST" { return Ok(ApiResponse::fail("Unknown endpoint.",404)); }
    if let Some(origin) = headers.get("origin").and_then(|v|v.to_str().ok()) {
        if origin != origin_for(headers) { return Ok(ApiResponse::fail("Cross-origin requests are not accepted.",403)); }
    }
    if headers.get("content-length").and_then(|v|v.to_str().ok()).and_then(|v|v.parse::<usize>().ok()).unwrap_or(0) > MAX_BODY || raw_body.len() > MAX_BODY {
        return Ok(ApiResponse::fail("Request is too large.",413));
    }
    let conn = connection().await?;
    if !rate_limit(&conn,headers,&player).await? { return Ok(ApiResponse::fail("Too many requests. Take a breath and try again.",429)); }
    let data: Value = match serde_json::from_slice(raw_body) {
        Ok(Value::Object(_)) => serde_json::from_slice(raw_body).map_err(|e|e.to_string())?,
        _ => return Ok(ApiResponse::fail("Invalid request.",400)),
    };

    if route == "/api/start" {
        let new_player = if player.is_empty() { Uuid::new_v4().to_string() } else { player.clone() };
        let mode = if data.get("practice").and_then(Value::as_bool) == Some(true) { "practice" } else { "daily" };
        if mode == "daily" {
            let puzzle = puzzle_for(&conn, &date).await?;
            save_sample(&conn, &puzzle).await?;
        }
        let existing = if mode == "daily" {
            let mut rows = conn.query("SELECT id,player,date,mode,next_round,round_start,paused_at,completed,created_at FROM runs WHERE player=?1 AND date=?2 AND mode='daily'", libsql::params![new_player.as_str(),date.as_str()]).await.map_err(|e|e.to_string())?;
            if let Some(row)=rows.next().await.map_err(|e|e.to_string())? { Some(run_from_row(&row)?) } else { None }
        } else { None };
        let run = if let Some(existing) = existing { existing } else {
            let id = Uuid::new_v4().to_string();
            conn.execute(
                "INSERT OR IGNORE INTO runs(id,player,date,mode,round_start,created_at) VALUES(?1,?2,?3,?4,?5,?6)",
                libsql::params![id.as_str(),new_player.as_str(),date.as_str(),mode,now_ms()+PREVIEW_MS,now_ms()],
            ).await.map_err(|e|e.to_string())?;
            if mode == "daily" {
                let mut rows=conn.query("SELECT id,player,date,mode,next_round,round_start,paused_at,completed,created_at FROM runs WHERE player=?1 AND date=?2 AND mode='daily'",libsql::params![new_player.as_str(),date.as_str()]).await.map_err(|e|e.to_string())?;
                if let Some(row)=rows.next().await.map_err(|e|e.to_string())? { run_from_row(&row)? }
                else { return Err("Could not create dive".to_owned()); }
            } else {
                get_run(&conn,&id,&new_player).await?.ok_or_else(||"Could not create dive".to_owned())?
            }
        };
        let cookie = format!("ok_player={}; Path=/; HttpOnly; SameSite=Lax; Max-Age=31536000{}", new_player, if is_secure(headers) { "; Secure" } else { "" });
        return Ok(ApiResponse::json(state(&conn,&run).await?).with_header("Set-Cookie",cookie));
    }
    if route == "/api/pause" {
        let Some(run) = get_run(&conn,data.get("runId").and_then(Value::as_str).unwrap_or_default(),&player).await? else { return Ok(ApiResponse::fail("Dive not found.",404)); };
        if data.get("paused").and_then(Value::as_bool)==Some(true) && !run.completed && run.round_start.is_some() && run.paused_at.is_none() && now_ms() <= run.round_start.unwrap()+ROUND_MS {
            conn.execute("UPDATE runs SET paused_at=?1 WHERE id=?2 AND paused_at IS NULL",libsql::params![now_ms(),run.id.as_str()]).await.map_err(|e|e.to_string())?;
        } else if data.get("paused").and_then(Value::as_bool)==Some(false) && run.paused_at.is_some() {
            conn.execute("UPDATE runs SET round_start=round_start+?1-paused_at,paused_at=NULL WHERE id=?2 AND paused_at IS NOT NULL",libsql::params![now_ms(),run.id.as_str()]).await.map_err(|e|e.to_string())?;
        }
        let fresh=get_run(&conn,&run.id,&player).await?.ok_or("Dive not found")?;
        return Ok(ApiResponse::json(state(&conn,&fresh).await?));
    }
    if route == "/api/next" {
        let Some(run) = get_run(&conn,data.get("runId").and_then(Value::as_str).unwrap_or_default(),&player).await? else { return Ok(ApiResponse::fail("Dive not found.",404)); };
        if run.paused_at.is_some() { return Ok(ApiResponse::fail("Close the menu to resume your dive.",409)); }
        if !run.completed && run.round_start.is_none() {
            conn.execute("UPDATE runs SET round_start=?1 WHERE id=?2 AND round_start IS NULL AND completed=0",libsql::params![now_ms()+PREVIEW_MS,run.id.as_str()]).await.map_err(|e|e.to_string())?;
        }
        let fresh=get_run(&conn,&run.id,&player).await?.ok_or("Dive not found")?;
        return Ok(ApiResponse::json(state(&conn,&fresh).await?));
    }
    if route == "/api/answer" {
        let Some(run) = get_run(&conn,data.get("runId").and_then(Value::as_str).unwrap_or_default(),&player).await? else { return Ok(ApiResponse::fail("Dive not found.",404)); };
        if run.paused_at.is_some() { return Ok(ApiResponse::fail("Close the menu to resume your dive.",409)); }
        let round = data.get("round").and_then(Value::as_i64).unwrap_or(-1);
        if run.completed || run.round_start.is_none() || round != run.next_round {
            return Ok(ApiResponse::json(json!({"state":state(&conn,&run).await?,"alreadyScored":true})));
        }
        if now_ms() < run.round_start.unwrap() && env::var("LOCAL_DEVELOPMENT").unwrap_or_default() != "true" {
            return Ok(ApiResponse::fail("The answer window has not opened yet.",409));
        }
        let puzzle=puzzle_for_run(&conn,&run).await?;
        let prompt=puzzle.prompts.get(run.next_round as usize).ok_or("Round prompt not found")?;
        let raw=data.get("answer").and_then(Value::as_str).unwrap_or("").trim().chars().take(256).collect::<String>();
        let now=now_ms();
        let late=now>run.round_start.unwrap()+ROUND_MS;
        let timely=!late || (data.get("timeout").and_then(Value::as_bool)==Some(true) && now<=run.round_start.unwrap()+ROUND_MS+1500);
        let matched=if !raw.is_empty() && timely { match_answer(&raw,&prompt.answers) } else { None };
        if matched.is_none() && !raw.is_empty() && !late && data.get("timeout").and_then(Value::as_bool)!=Some(true) {
            return Ok(ApiResponse::json(json!({"rejected":true,"message":format!("“{raw}”: no echo. try again")})));
        }
        if let Some(matched)=&matched {
            if matched.correction && data.get("confirm").and_then(Value::as_bool)!=Some(true) && !late && data.get("timeout").and_then(Value::as_bool)!=Some(true) && data.get("previewCorrection").and_then(Value::as_bool)!=Some(false) {
                return Ok(ApiResponse::json(json!({"correction":matched.answer.answer,"original":raw})));
            }
        }
        let answer=matched.as_ref().map(|m|m.answer.answer.clone());
        let tier=matched.as_ref().map(|m|m.answer.tier.clone());
        let score=tier.as_deref().and_then(tier_score).unwrap_or(0);
        let quip=matched.as_ref().and_then(|m|m.answer.quip.clone());
        let result=json!({
            "round":run.next_round,"rawAnswer":if raw.is_empty(){Value::Null}else{json!(raw.clone())},
            "answer":answer.clone(),"tier":tier.clone(),"score":score,"quip":quip.clone(),"promptText":prompt.text.clone(),
        });
        let raw_value=if raw.is_empty(){None}else{Some(raw.as_str())};
        let answer_value=answer.as_deref(); let tier_value=tier.as_deref();
        let tx=conn.transaction().await.map_err(|e|e.to_string())?;
        tx.execute(
            "INSERT OR IGNORE INTO answers(run_id,round,raw_answer,answer,tier,score,created_at) SELECT id,?1,?2,?3,?4,?5,?6 FROM runs WHERE id=?7 AND next_round=?8 AND round_start IS NOT NULL AND completed=0",
            libsql::params![run.next_round,raw_value,answer_value,tier_value,score,now,run.id.as_str(),run.next_round],
        ).await.map_err(|e|e.to_string())?;
        tx.execute(
            "UPDATE runs SET next_round=?1,round_start=NULL,completed=?2 WHERE id=?3 AND next_round=?4 AND EXISTS(SELECT 1 FROM answers WHERE run_id=?5 AND round=?6)",
            libsql::params![run.next_round+1,if run.next_round==6 {1i64}else{0i64},run.id.as_str(),run.next_round,run.id.as_str(),run.next_round],
        ).await.map_err(|e|e.to_string())?;
        tx.commit().await.map_err(|e|e.to_string())?;
        let fresh=get_run(&conn,&run.id,&player).await?.ok_or("Dive not found")?;
        let new_state=state(&conn,&fresh).await?;
        let accepted=new_state.get("results").and_then(Value::as_array).and_then(|a|a.iter().find(|item|item.get("round").and_then(Value::as_i64)==Some(run.next_round)));
        let final_result=accepted.map(|a| {
            let mut r=result.clone();
            r["rawAnswer"]=a.get("rawAnswer").cloned().unwrap_or(Value::Null);
            r["answer"]=a.get("answer").cloned().unwrap_or(Value::Null);
            r["tier"]=a.get("tier").cloned().unwrap_or(Value::Null);
            r["score"]=a.get("score").cloned().unwrap_or(json!(0)); r
        }).unwrap_or(result);
        return Ok(ApiResponse::json(json!({"result":final_result,"state":new_state})));
    }
    if route == "/api/feedback" {
        if player.is_empty() { return Ok(ApiResponse::fail("Play a dive first.",403)); }
        let text=data.get("text").and_then(Value::as_str).unwrap_or("").trim().chars().take(1000).collect::<String>();
        let kind=if data.get("kind").and_then(Value::as_str)==Some("suggestion") {"suggestion"} else {"rating"};
        if text.is_empty() { return Ok(ApiResponse::fail("Please enter a message.",400)); }
        let mut rows=conn.query("SELECT COUNT(*) FROM feedback WHERE player=?1 AND date=?2",libsql::params![player.as_str(),date.as_str()]).await.map_err(|e|e.to_string())?;
        let count=if let Some(row)=rows.next().await.map_err(|e|e.to_string())? {row.get::<i64>(0).map_err(|e|e.to_string())?} else {0};
        if count>=3 { return Ok(ApiResponse::fail("Thanks — enough feedback for today.",429)); }
        conn.execute("INSERT INTO feedback(player,date,kind,text,created_at) VALUES(?1,?2,?3,?4,?5)",libsql::params![player.as_str(),date.as_str(),kind,text.as_str(),now_ms()]).await.map_err(|e|e.to_string())?;
        return Ok(ApiResponse::json(json!({"ok":true})));
    }
    if route == "/api/admin/sync" {
        let token=env::var("ADMIN_TOKEN").unwrap_or_default();
        let auth=headers.get("authorization").and_then(|v|v.to_str().ok()).unwrap_or("");
        if token.is_empty() || auth != format!("Bearer {token}") { return Ok(ApiResponse::fail("Not found.",404)); }
        let puzzle=sync_puzzle(&conn,&date).await?;
        return Ok(ApiResponse::json(json!({"date":puzzle.date,"rounds":puzzle.prompts.len()})));
    }
    Ok(ApiResponse::fail("Unknown endpoint.",404))
}

fn run_from_row(row: &Row) -> Result<Run,String> {
    Ok(Run {
        id: row_string(row,0)?, player:row_string(row,1)?, date:row_string(row,2)?, mode:row_string(row,3)?,
        next_round:row.get::<i64>(4).map_err(|e|e.to_string())?,
        round_start:row.get::<Option<i64>>(5).map_err(|e|e.to_string())?,
        paused_at:row.get::<Option<i64>>(6).map_err(|e|e.to_string())?,
        completed:row.get::<i64>(7).map_err(|e|e.to_string())?!=0,
        created_at:row.get::<i64>(8).map_err(|e|e.to_string())?,
    })
}

fn tier_score(tier: &str) -> Option<i64> { TIERS.iter().find(|(name,_)|*name==tier).map(|(_,score)|*score) }

// Hrana streams live on the Turso side and are addressed by a baton.  When the
// server no longer knows the baton it answers 404 "stream not found".  Nothing
// had run on that stream, and every handler opens its own Connection (and so its
// own stream), so one re-run of the handler on a fresh stream is safe.
fn is_stale_stream(error: &str) -> bool {
    error.to_ascii_lowercase().contains("stream not found")
}

pub async fn serve(req: Request, route: &'static str) -> Result<Response<ResponseBody>, Error> {
    let (parts, body) = req.into_parts();
    let method=parts.method.as_str().to_owned();
    let query=parts.uri.query().map(str::to_owned);
    let raw_body=match body.collect().await { Ok(collected)=>collected.to_bytes().to_vec(), Err(_)=>Vec::new() };
    let mut outcome=handle_api(route,&method,query.as_deref(),&parts.headers,&raw_body).await;
    let stale=matches!(&outcome, Err(error) if is_stale_stream(error));
    if stale {
        eprintln!("OpenKrillion retrying once on a fresh libSQL stream");
        outcome=handle_api(route,&method,query.as_deref(),&parts.headers,&raw_body).await;
    }
    let api_response=match outcome {
        Ok(response)=>response,
        Err(error)=>{ eprintln!("OpenKrillion API failure: {error}"); ApiResponse::fail("The signal is temporarily lost. Please retry.",503) },
    };
    let body=serde_json::to_vec(&api_response.body).unwrap_or_else(|_|b"{}".to_vec());
    let mut builder=Response::builder().status(api_response.status)
        .header("Content-Type","application/json; charset=utf-8")
        .header("Cache-Control","no-store")
        .header("X-Content-Type-Options","nosniff")
        .header("Referrer-Policy","strict-origin-when-cross-origin")
        .header("Permissions-Policy","camera=(), microphone=(), geolocation=()")
        .header("X-Frame-Options","SAMEORIGIN");
    for (name,value) in api_response.headers { builder=builder.header(name,value); }
    Ok(builder.body(ResponseBody::from(body)).unwrap())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn new_york_midnight_observes_dst() {
        assert_eq!(et_date_at(chrono::DateTime::parse_from_rfc3339("2026-10-17T03:59:59Z").unwrap().timestamp_millis()),"2026-10-16");
        assert_eq!(et_date_at(chrono::DateTime::parse_from_rfc3339("2026-10-17T04:00:00Z").unwrap().timestamp_millis()),"2026-10-17");
        assert_eq!(DateTime::<Utc>::from_timestamp_millis(reset_at("2026-10-17")).unwrap().to_rfc3339(),"2026-10-18T04:00:00+00:00");
        assert_eq!(DateTime::<Utc>::from_timestamp_millis(reset_at("2026-12-17")).unwrap().to_rfc3339(),"2026-12-18T05:00:00+00:00");
    }
    #[test]
    fn normalization_aliases_and_typo_matching() {
        assert_eq!(normalize("São Tomé & Príncipe"),"saotomeandprincipe");
        let ps=question_bank().unwrap();
        let p=sample_puzzle("2026-12-11", "2026-12-11", false).unwrap();
        assert_eq!(p.prompts.len(),7);
        assert!(p.source.contains(&format!("{} categories", ps.len())));
        let potatoes=&ps.iter().find(|p|p.id=="p1").unwrap().answers;
        assert_eq!(match_answer("mashed",potatoes).unwrap().answer.answer,"Mashed potatoes");
        assert!(match_answer("xyz",potatoes).is_none());

        // The requested close misspelling must resolve to the canonical answer.
        let scientists=&ps.iter().find(|p|p.id=="n35").unwrap().answers;
        let corrected=match_answer("albrrt Einstein",scientists).unwrap();
        assert_eq!(corrected.answer.answer,"Albert Einstein");
        assert!(corrected.correction);
    }
    #[test]
    fn practice_selection_is_stable_per_run_and_changes_between_runs() {
        let first = sample_puzzle("2026-12-11", "practice-run-one", true).unwrap();
        let repeated = sample_puzzle("2026-12-11", "practice-run-one", true).unwrap();
        let second = sample_puzzle("2026-12-11", "practice-run-two", true).unwrap();
        let ids = |puzzle: &Puzzle| puzzle.prompts.iter().map(|p| p.id.as_str()).collect::<Vec<_>>();
        assert_eq!(ids(&first), ids(&repeated));
        assert_ne!(ids(&first), ids(&second));
    }

    #[test]
    fn every_new_prompt_has_twenty_to_thirty_five_answers() {
        let prompts=question_bank().unwrap();
        let mut new_count=0;
        for prompt in prompts {
            if prompt.id.starts_with('p') { continue; }
            new_count+=1;
            let count=prompt.answers.len();
            assert!((20..=35).contains(&count),"{} has {count} answers",prompt.id);
        }
        assert!(prompts.len() >= 15887);
        assert_eq!(new_count, prompts.len() - 7);
    }
}
