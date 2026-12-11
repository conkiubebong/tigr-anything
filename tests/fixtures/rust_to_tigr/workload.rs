use std::env;
use std::process::ExitCode;

const MAX_COUNT: i64 = 10_000_000;

fn parse_count(text: &str) -> Option<i64> {
    if text.is_empty() {
        return None;
    }
    let mut result = 0;
    for byte in text.bytes() {
        if !byte.is_ascii_digit() {
            return None;
        }
        result = result * 10 + i64::from(byte - b'0');
        if result > MAX_COUNT {
            return None;
        }
    }
    if result == 0 { None } else { Some(result) }
}

fn checksum(count: i64) -> i64 {
    let mut result = 7;
    for index in 0..count {
        result = (result * 31337 + index % 97) % 1_000_000_007;
    }
    result
}

fn main() -> ExitCode {
    if env::args().nth(1).as_deref() == Some("--fixture-memory") {
        let mut resident = vec![0_u8; 48 * 1024 * 1024];
        for byte in resident.iter_mut().step_by(4096) {
            *byte = 1;
        }
        std::hint::black_box(&resident);
        println!("checksum={}", checksum(6_000_000));
        return ExitCode::SUCCESS;
    }
    match env::args().last().as_deref().and_then(parse_count) {
        Some(count) => {
            println!("checksum={}", checksum(count));
            ExitCode::SUCCESS
        }
        None => {
            println!("count must be 1..10000000");
            ExitCode::from(64)
        }
    }
}
