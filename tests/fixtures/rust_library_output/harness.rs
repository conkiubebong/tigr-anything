use std::io::{self, Write};

#[path = "../rust_library/ledger.rs"]
mod ledger;

fn emit(value: i64, error: &str, message: &str, after: &[i64]) -> io::Result<()> {
    let mut footer = Vec::new();
    footer.extend(value.to_le_bytes());
    for field in [error, message] {
        footer.extend((field.chars().count() as u32).to_le_bytes());
        for ch in field.chars() {
            footer.extend(u32::from(ch).to_le_bytes());
        }
    }
    footer.extend((after.len() as u32).to_le_bytes());
    for item in after {
        footer.extend(item.to_le_bytes());
    }
    footer.extend((footer.len() as u32).to_le_bytes());
    footer.extend(b"TAU1");
    io::stderr().flush()?;
    let mut out = io::stdout().lock();
    out.write_all(&footer)?;
    out.flush()
}

fn logged_delta(values: &mut [i64]) -> Result<i64, &'static str> {
    io::stdout().write_all(b"\0\xffTAU1\n").unwrap();
    let result = ledger::apply_delta(values);
    if result.is_err() {
        io::stderr().write_all(b"ledger:\0\xfe").unwrap();
    }
    result
}

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    match args.next().as_deref() {
        Some("no-footer") => return io::stdout().write_all(b"unfinished"),
        Some("exit") => std::process::exit(9),
        Some("wait") => {
            std::thread::sleep(std::time::Duration::from_secs(3));
            return Ok(());
        }
        Some("unstable") => {
            let marker = args.next().expect("marker path");
            if std::path::Path::new(&marker).exists() {
                io::stdout().write_all(b"second")?;
            } else {
                std::fs::write(&marker, b"first")?;
                io::stdout().write_all(b"first")?;
            }
        }
        Some("observe") => {}
        _ => std::process::exit(2),
    }
    let mut values: Vec<i64> = args.map(|arg| arg.parse().unwrap()).collect();
    match logged_delta(&mut values) {
        Ok(value) => emit(value, "", "", &values),
        Err(message) => emit(0, "invalid", message, &values),
    }
}
