pub trait Out {
    fn put(&self, out: &mut String);
    /// Whether the value survives the boundary unchanged.
    fn fits(&self) -> bool {
        true
    }
}

macro_rules! integers {
    ($($number:ty),*) => {$(
        impl Out for $number {
            fn put(&self, out: &mut String) {
                out.push_str(&self.to_string());
            }
            fn fits(&self) -> bool {
                i64::try_from(*self).is_ok()
            }
        }
    )*};
}
integers!(i8, i16, i32, i64, isize, u8, u16, u32, u64, usize);

impl Out for f32 {
    fn put(&self, out: &mut String) {
        (*self as f64).put(out);
    }
    fn fits(&self) -> bool {
        self.is_finite()
    }
}

impl Out for f64 {
    fn put(&self, out: &mut String) {
        if self.is_nan() {
            out.push_str("NaN");
        } else if self.is_infinite() {
            out.push_str(if *self > 0.0 { "Infinity" } else { "-Infinity" });
        } else {
            out.push_str(&format!("{:?}", self));
        }
    }
    fn fits(&self) -> bool {
        self.is_finite()
    }
}

impl Out for bool {
    fn put(&self, out: &mut String) {
        out.push_str(if *self { "true" } else { "false" });
    }
}

impl Out for str {
    fn put(&self, out: &mut String) {
        out.push('"');
        for c in self.chars() {
            if c == '"' || c == '\\' {
                out.push('\\');
                out.push(c);
            } else if (' '..='~').contains(&c) {
                out.push(c);
            } else {
                let mut units = [0u16; 2];
                for unit in c.encode_utf16(&mut units) {
                    out.push_str(&format!("\\u{:04x}", unit));
                }
            }
        }
        out.push('"');
    }
}

impl Out for String {
    fn put(&self, out: &mut String) {
        self.as_str().put(out);
    }
}

impl<T: Out> Out for [T] {
    fn put(&self, out: &mut String) {
        out.push('[');
        for (index, item) in self.iter().enumerate() {
            if index > 0 {
                out.push(',');
            }
            item.put(out);
        }
        out.push(']');
    }
    fn fits(&self) -> bool {
        self.iter().all(|item| item.fits())
    }
}

impl<T: Out> Out for Vec<T> {
    fn put(&self, out: &mut String) {
        self.as_slice().put(out);
    }
    fn fits(&self) -> bool {
        self.as_slice().fits()
    }
}

fn put_pairs<'a, T: Out + 'a>(mut pairs: Vec<(&'a String, &'a T)>, out: &mut String) {
    pairs.sort_by(|a, b| a.0.cmp(b.0));
    out.push('{');
    for (index, (key, value)) in pairs.into_iter().enumerate() {
        if index > 0 {
            out.push(',');
        }
        key.put(out);
        out.push(':');
        value.put(out);
    }
    out.push('}');
}

impl<T: Out> Out for std::collections::HashMap<String, T> {
    fn put(&self, out: &mut String) {
        put_pairs(self.iter().collect(), out);
    }
    fn fits(&self) -> bool {
        self.values().all(|value| value.fits())
    }
}

impl<T: Out> Out for std::collections::BTreeMap<String, T> {
    fn put(&self, out: &mut String) {
        put_pairs(self.iter().collect(), out);
    }
    fn fits(&self) -> bool {
        self.values().all(|value| value.fits())
    }
}
