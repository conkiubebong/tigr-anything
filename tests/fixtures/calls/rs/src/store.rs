pub struct Store {
    items: Vec<u32>,
}

impl Store {
    pub fn size(&self) -> usize {
        self.items.len()
    }
}

pub fn helper() -> usize {
    1
}

#[derive(Debug)]
pub struct Tag;

pub fn open() -> Store {
    Store { items: Vec::new() }
}