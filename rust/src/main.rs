#![forbid(unsafe_code)]

use std::env;
use std::io::{self, BufRead, BufReader, Read, Write};

use fsm_engine_rs::{handle_worker_request, VERSION};

fn run_worker() -> io::Result<()> {
    let stdin = io::stdin();
    let stdout = io::stdout();
    let mut reader = BufReader::new(stdin.lock());
    let mut writer = stdout.lock();

    let mut header = String::new();
    loop {
        header.clear();
        let n = reader.read_line(&mut header)?;
        if n == 0 {
            break;
        }
        let len_str = header.trim();
        if len_str.is_empty() {
            continue;
        }
        let byte_len: usize = match len_str.parse() {
            Ok(v) => v,
            Err(_) => {
                let err = "{\"ok\":false,\"error\":\"invalid length header\"}";
                writeln!(writer, "{}", err.len())?;
                writer.write_all(err.as_bytes())?;
                writer.flush()?;
                continue;
            }
        };
        let mut buf = vec![0u8; byte_len];
        reader.read_exact(&mut buf)?;
        let payload = String::from_utf8_lossy(&buf);
        let resp = handle_worker_request(&payload);
        writeln!(writer, "{}", resp.len())?;
        writer.write_all(resp.as_bytes())?;
        writer.flush()?;
    }
    Ok(())
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.iter().any(|a| a == "--version") {
        println!("fsm-engine-rs {}", VERSION);
        return;
    }
    if args.iter().any(|a| a == "--worker") {
        if let Err(err) = run_worker() {
            eprintln!("worker error: {}", err);
            std::process::exit(1);
        }
        return;
    }
    println!("fsm-engine-rs {} (use --version or --worker)", VERSION);
}
