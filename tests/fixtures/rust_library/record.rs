mod ledger;

fn main() {
    for (name, mut input) in [
        ("credit", vec![5, 1, 10]),
        ("debit", vec![5, 1, -5]),
        ("balance_underflow", vec![5, 1, -6]),
        ("balance_overflow", vec![999, 1, 2]),
        ("entry_limit", vec![0, 1000, 0]),
        ("large_positive_delta", vec![0, 0, i64::MAX]),
        ("large_negative_delta", vec![0, 0, i64::MIN]),
        ("arity", vec![0, 0]),
    ] {
        let before = encode(&input);
        let outcome = match ledger::apply_delta(&mut input) {
            Ok(value) => format!("{value}\tok\t"),
            Err(message) => format!("0\tinvalid\t{message}"),
        };
        println!("{name}\t{before}\t{}\t{outcome}", encode(&input));
    }
}

fn encode(values: &[i64]) -> String {
    values.iter().map(i64::to_string).collect::<Vec<_>>().join(",")
}
