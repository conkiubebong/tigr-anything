use std::io::{self, Read, Write};

fn main() -> io::Result<()> {
    let mut stdout = io::stdout().lock();
    for argument in std::env::args().skip(1) {
        stdout.write_all(argument.as_bytes())?;
        stdout.write_all(&[0])?;
    }
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    stdout.write_all(&input)
}
