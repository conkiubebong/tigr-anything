pub fn apply_delta(values: &mut [i64]) -> Result<i64, &'static str> {
    let [balance, entries, delta] = values else {
        return Err("expected three integers");
    };
    if !(0..=1000).contains(balance) || !(0..1000).contains(entries) || !(-1000..=1000).contains(delta) {
        return Err("outside ledger limits");
    }
    let next = *balance + *delta;
    if !(0..=1000).contains(&next) {
        return Err("balance would leave range");
    }
    *balance = next;
    *entries += 1;
    Ok(next)
}
