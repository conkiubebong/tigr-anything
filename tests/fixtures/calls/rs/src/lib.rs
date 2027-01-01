pub mod store;
use crate::store::{open, Store};

pub fn start() -> usize {
    let s: Store = open();
    s.size() + store::helper() + String::new().len()
}