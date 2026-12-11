pub mod wallet;
mod policy;
pub mod platform;
pub mod shifted;
#[cfg(any())]
mod disabled;

// mod comment_ghost;
const _TEXT: &str = r##"
mod string_ghost;
pub fn fake() {}
"##;
/* mod comment_ghost; /* nested */ pub fn ghost() {} */

pub fn balance() -> i64 {
    wallet::value()
}
