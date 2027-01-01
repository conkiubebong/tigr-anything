use std::fmt::{self, Display};
mod other;

/* fn ghost_comment() {} /* nested fn ghost_nested() {} */ */
const TEXT: &str = r#"fn ghost_raw() { " }"#;

#[derive(Debug)]
pub struct Wallet<'a, T: Clone = u8> {
    owner: &'a str,
    items: Vec<T>,
}

pub(crate) struct Unit;

pub enum State { Open, Closed(u8) }

pub trait Ledger {
    fn balance(&self) -> u64;
    fn describe(&self) -> String { format!("{{ {}", '}') }
}

impl<'a, T: Clone> Wallet<'a, T> {
    pub async fn load<K>(&mut self, key: K) -> Result<Option<T>, String>
    where
        K: Into<String>,
    {
        fn helper(x: u8) -> u8 { x }
        Ok(None)
    }

    pub unsafe fn raw(ptr: *const u8) -> u8 { *ptr }
}

impl<'a, T: Clone> Display for Wallet<'a, T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result { Ok(()) }
}

mod inner {
    #[cfg(unix)]
    pub fn pick() -> char { '\'' }
    #[cfg(windows)]
    pub fn pick() -> char { 'w' }
}

macro_rules! ghost {
    () => { fn ghost_macro() {} };
}
