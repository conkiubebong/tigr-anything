use std::collections::BTreeMap;

/// Adds each word to `totals` and returns how many words were new.
pub fn tally(words: &[String], totals: &mut BTreeMap<String, i64>) -> Result<i64, String> {
    let mut added = 0;
    for word in words {
        if word.is_empty() {
            return Err("empty word: \"\"".to_string());
        }
        if !totals.contains_key(word) {
            added += 1;
        }
        *totals.entry(word.clone()).or_insert(0) += 1;
    }
    Ok(added)
}

/// Multiplies the values in place and returns their new sum.
pub fn scale(values: &mut [f64], factor: f64) -> f64 {
    let mut total = 0.0;
    for value in values.iter_mut() {
        *value *= factor;
        total += *value;
    }
    total
}

/// Folds the bytes into a wrapping 32-bit hash and halves the weight.
pub fn checksum(data: &[u8], seed: u32, weight: f32) -> Result<u32, String> {
    let mut hash = seed;
    for value in data {
        hash = hash.wrapping_mul(31).wrapping_add(u32::from(*value));
    }
    if weight / 2.0 > 100.0 {
        return Ok(hash.wrapping_add(1));
    }
    Ok(hash)
}
