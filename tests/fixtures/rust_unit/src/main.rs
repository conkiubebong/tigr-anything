//! A caller that behaves the same with the Rust originals and with the Tigr ports.

use std::collections::BTreeMap;
use textstats::{checksum, scale, tally};

fn main() {
    let words = |list: &[&str]| list.iter().map(|word| word.to_string()).collect::<Vec<_>>();
    let mut totals = BTreeMap::from([("a".to_string(), 2)]);
    println!("{:?} {:?}", tally(&words(&["a", "tiếng", "😀", "q\"\\\n"]), &mut totals), totals);
    println!("{:?} {:?}", tally(&words(&["b", "", "c"]), &mut totals), totals);
    println!("{:?}", tally(&[], &mut BTreeMap::new()));
    let mut values = vec![1.0, -2.5, 1e300];
    println!("{:?} {:?}", scale(&mut values[..2], 3.0), values);
    println!("{:?} {:?}", scale(&mut values, 1e10), values);

    println!("{:?}", checksum(&[0, 1, 255, 128], u32::MAX, 300.5));
    println!("{:?}", checksum(&[], 7, -1e30));

    let wrong: usize = std::thread::scope(|scope| {
        let workers: Vec<_> = (0..16)
            .map(|worker| {
                scope.spawn(move || {
                    let word = "w".repeat(worker + 1);
                    (0..500)
                        .filter(|_| {
                            let mut own = BTreeMap::new();
                            let added = tally(&[word.clone(), word.clone()], &mut own);
                            added != Ok(1) || own[&word] != 2
                        })
                        .count()
                })
            })
            .collect();
        workers.into_iter().map(|worker| worker.join().unwrap()).sum()
    });
    println!("concurrent mistakes: {wrong}");
}
