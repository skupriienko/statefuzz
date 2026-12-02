#![forbid(unsafe_code)]

use std::collections::{HashMap, VecDeque};

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

/// SplitMix64 deterministic PRNG.
pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next_u64(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    pub fn gen_range(&mut self, bound: usize) -> usize {
        if bound <= 1 {
            return 0;
        }
        (self.next_u64() as usize) % bound
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FsmCheckResult {
    pub valid: bool,
    pub errors: Vec<String>,
    pub reachable_mask: u32,
    pub coreachable_mask: u32,
}

/// u32-bitmask 7-invariant checker with forward BFS (reachability) and backward BFS (co-reachability).
pub fn check_invariants_bitmask(
    states: &[String],
    start: Option<&str>,
    terminals: &[String],
    transitions: &[(String, String)],
) -> FsmCheckResult {
    let mut errors = Vec::new();

    // Dedup preserving order
    let mut unique_states: Vec<String> = Vec::new();
    let mut state_to_id: HashMap<String, usize> = HashMap::new();
    for s in states {
        if !state_to_id.contains_key(s) {
            let id = unique_states.len();
            state_to_id.insert(s.clone(), id);
            unique_states.push(s.clone());
        }
    }

    let n = unique_states.len();
    if !(2..=32).contains(&n) {
        errors.push(format!("Invariant 1 violated: state count {} not in [2..32]", n));
    }

    let start_id = match start {
        None | Some("") => {
            errors.push("Invariant 2 violated: start state is missing".to_string());
            None
        }
        Some(st) => match state_to_id.get(st) {
            Some(&id) => Some(id),
            None => {
                errors.push(format!(
                    "Invariant 2 violated: start state '{}' not in declared states",
                    st
                ));
                None
            }
        },
    };

    let mut term_mask: u32 = 0;
    let mut unique_terms: Vec<String> = Vec::new();
    for t in terminals {
        if !unique_terms.contains(t) {
            unique_terms.push(t.clone());
        }
    }
    if unique_terms.is_empty() {
        errors.push("Invariant 3 violated: terminals list is empty".to_string());
    }
    for t in &unique_terms {
        if let Some(&id) = state_to_id.get(t) {
            if id < 32 {
                term_mask |= 1u32 << id;
            }
        } else {
            errors.push(format!(
                "Invariant 3 violated: terminal state '{}' not in declared states",
                t
            ));
        }
    }

    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); n];
    let mut rev_adj: Vec<Vec<usize>> = vec![Vec::new(); n];
    for (frm, to) in transitions {
        let f_id = state_to_id.get(frm).copied();
        let t_id = state_to_id.get(to).copied();
        if f_id.is_none() {
            errors.push(format!("Invariant 4 violated: transition from unknown state '{}'", frm));
        }
        if t_id.is_none() {
            errors.push(format!("Invariant 4 violated: transition to unknown state '{}'", to));
        }
        if let (Some(u), Some(v)) = (f_id, t_id) {
            adj[u].push(v);
            rev_adj[v].push(u);
        }
    }

    if n <= 32 {
        for (id, s) in unique_states.iter().enumerate() {
            let is_term = (term_mask & (1u32 << id)) != 0;
            if !is_term && adj[id].is_empty() {
                errors.push(format!(
                    "Invariant 5 violated: non-terminal state '{}' has no outgoing transitions (deadlock)",
                    s
                ));
            }
            if is_term && !adj[id].is_empty() {
                errors.push(format!(
                    "Invariant 6 violated: terminal state '{}' has outgoing transitions (not terminal)",
                    s
                ));
            }
        }
    }

    // Forward BFS
    let mut reachable_mask: u32 = 0;
    if let Some(sid) = start_id {
        if sid < 32 {
            let mut q = VecDeque::new();
            reachable_mask |= 1u32 << sid;
            q.push_back(sid);
            while let Some(u) = q.pop_front() {
                for &v in &adj[u] {
                    if v < 32 && (reachable_mask & (1u32 << v)) == 0 {
                        reachable_mask |= 1u32 << v;
                        q.push_back(v);
                    }
                }
            }
        }
    }
    if n <= 32 {
        for (id, s) in unique_states.iter().enumerate() {
            if (reachable_mask & (1u32 << id)) == 0 {
                errors.push(format!(
                    "Invariant 7 violated: state '{}' is unreachable from start",
                    s
                ));
            }
        }
    }

    // Backward BFS (co-reachability)
    let mut coreachable_mask: u32 = term_mask;
    let mut bq = VecDeque::new();
    for id in 0..n.min(32) {
        if (coreachable_mask & (1u32 << id)) != 0 {
            bq.push_back(id);
        }
    }
    while let Some(u) = bq.pop_front() {
        for &prev in &rev_adj[u] {
            if prev < 32 && (coreachable_mask & (1u32 << prev)) == 0 {
                coreachable_mask |= 1u32 << prev;
                bq.push_back(prev);
            }
        }
    }
    if n <= 32 {
        for (id, s) in unique_states.iter().enumerate() {
            let bit = 1u32 << id;
            if (reachable_mask & bit) != 0 && (coreachable_mask & bit) == 0 {
                errors.push(format!(
                    "Invariant 7 violated: state '{}' cannot reach any terminal (cycle trap)",
                    s
                ));
            }
        }
    }

    FsmCheckResult {
        valid: errors.is_empty(),
        errors,
        reachable_mask,
        coreachable_mask,
    }
}

/// SplitMix64 random-walk fuzzer supporting 100k+ walks in milliseconds.
pub fn fuzz_walks_splitmix(
    states: &[String],
    start: &str,
    terminals: &[String],
    transitions: &[(String, String)],
    trials: usize,
    seed: u64,
) -> (bool, usize, String) {
    let mut state_to_id: HashMap<&str, usize> = HashMap::new();
    for (i, s) in states.iter().enumerate() {
        state_to_id.entry(s.as_str()).or_insert(i);
    }
    let Some(&start_id) = state_to_id.get(start) else {
        return (false, 0, "Start state is missing".to_string());
    };
    let mut term_mask: u32 = 0;
    for t in terminals {
        if let Some(&id) = state_to_id.get(t.as_str()) {
            if id < 32 {
                term_mask |= 1u32 << id;
            }
        }
    }
    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); states.len()];
    for (frm, to) in transitions {
        if let (Some(&u), Some(&v)) = (state_to_id.get(frm.as_str()), state_to_id.get(to.as_str()))
        {
            adj[u].push(v);
        }
    }

    let max_steps = (states.len() * 10).max(100);
    let mut rng = SplitMix64::new(seed);
    let mut completed = 0usize;

    for _ in 0..trials {
        let mut curr = start_id;
        let mut steps = 0usize;
        while (curr < 32 && (term_mask & (1u32 << curr)) == 0) && steps < max_steps {
            if adj[curr].is_empty() {
                break;
            }
            let idx = rng.gen_range(adj[curr].len());
            curr = adj[curr][idx];
            steps += 1;
        }
        if curr < 32 && (term_mask & (1u32 << curr)) != 0 {
            completed += 1;
        } else {
            return (
                false,
                completed,
                format!(
                    "Fuzz path exceeded step limit ({}) without reaching terminal",
                    max_steps
                ),
            );
        }
    }

    (
        true,
        completed,
        format!(
            "Successfully fuzzed {}/{} random walks to terminal.",
            completed, trials
        ),
    )
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

pub fn handle_worker_request(payload: &str) -> String {
    if payload == "PING" {
        return format!("{{\"ok\":true,\"version\":{}}}", json_escape(VERSION));
    }
    let mut lines = payload.lines();
    let Some(cmd) = lines.next() else {
        return "{\"ok\":false,\"error\":\"empty command\"}".to_string();
    };
    if cmd == "CHECK" || cmd == "FUZZ" {
        let states: Vec<String> = lines
            .next()
            .unwrap_or("")
            .split(',')
            .filter(|s| !s.is_empty())
            .map(|s| s.to_string())
            .collect();
        let start_str = lines.next().unwrap_or("");
        let terminals: Vec<String> = lines
            .next()
            .unwrap_or("")
            .split(',')
            .filter(|s| !s.is_empty())
            .map(|s| s.to_string())
            .collect();
        let meta_line = if cmd == "FUZZ" {
            lines.next().unwrap_or("100\t42")
        } else {
            ""
        };
        let mut transitions = Vec::new();
        for ln in lines {
            if let Some((f, t)) = ln.split_once('\t') {
                transitions.push((f.to_string(), t.to_string()));
            }
        }
        if cmd == "CHECK" {
            let start_opt = if start_str.is_empty() {
                None
            } else {
                Some(start_str)
            };
            let res = check_invariants_bitmask(&states, start_opt, &terminals, &transitions);
            let errs_json: Vec<String> = res.errors.iter().map(|e| json_escape(e)).collect();
            return format!(
                "{{\"ok\":true,\"valid\":{},\"errors\":[{}],\"reachable_mask\":{},\"coreachable_mask\":{}}}",
                res.valid,
                errs_json.join(","),
                res.reachable_mask,
                res.coreachable_mask
            );
        }
        let mut meta_parts = meta_line.split('\t');
        let trials = meta_parts
            .next()
            .and_then(|v| v.parse::<usize>().ok())
            .unwrap_or(100);
        let seed = meta_parts
            .next()
            .and_then(|v| v.parse::<u64>().ok())
            .unwrap_or(42);
        let (fuzz_ok, walks, msg) =
            fuzz_walks_splitmix(&states, start_str, &terminals, &transitions, trials, seed);
        return format!(
            "{{\"ok\":true,\"fuzz_ok\":{},\"walks\":{},\"message\":{}}}",
            fuzz_ok,
            walks,
            json_escape(&msg)
        );
    }
    "{\"ok\":false,\"error\":\"unknown command\"}".to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_bitmask_7_invariants_valid() {
        let states = vec!["s0".into(), "s1".into(), "done".into()];
        let terminals = vec!["done".into()];
        let transitions = vec![("s0".into(), "s1".into()), ("s1".into(), "done".into())];
        let res = check_invariants_bitmask(&states, Some("s0"), &terminals, &transitions);
        assert!(res.valid, "errors: {:?}", res.errors);
        assert_eq!(res.reachable_mask, 0b111);
        assert_eq!(res.coreachable_mask, 0b111);
    }

    #[test]
    fn test_backward_bfs_catches_cycle_trap() {
        let states = vec!["s0".into(), "trap_a".into(), "trap_b".into(), "done".into()];
        let terminals = vec!["done".into()];
        let transitions = vec![
            ("s0".into(), "done".into()),
            ("s0".into(), "trap_a".into()),
            ("trap_a".into(), "trap_b".into()),
            ("trap_b".into(), "trap_a".into()),
        ];
        let res = check_invariants_bitmask(&states, Some("s0"), &terminals, &transitions);
        assert!(!res.valid);
        assert!(res.errors.iter().any(|e| e.contains("cycle trap")));
    }

    #[test]
    fn test_splitmix64_100k_walks() {
        let states = vec!["init".into(), "mid".into(), "done".into()];
        let terminals = vec!["done".into()];
        let transitions = vec![
            ("init".into(), "mid".into()),
            ("mid".into(), "init".into()),
            ("mid".into(), "done".into()),
        ];
        let (ok, walks, _) =
            fuzz_walks_splitmix(&states, "init", &terminals, &transitions, 100_000, 42);
        assert!(ok);
        assert_eq!(walks, 100_000);
    }

    #[test]
    fn test_worker_protocol_roundtrip() {
        let ping = handle_worker_request("PING");
        assert!(ping.contains("\"ok\":true"));
        let chk = handle_worker_request("CHECK\na,b\na\nb\na\tb\n");
        assert!(chk.contains("\"valid\":true"));
    }
}
