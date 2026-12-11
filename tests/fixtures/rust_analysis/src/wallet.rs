pub mod limits;

pub fn label() -> i64 {
    2
}

pub fn value() -> i64 {
    crate::policy::adjust() + self::limits::BASE
}
