// Loading the Tigr library and decoding its replies.

use std::ffi::c_void;
use std::sync::{Mutex, OnceLock};

#[link(name = "kernel32")]
unsafe extern "system" {
    fn LoadLibraryW(path: *const u16) -> *mut c_void;
    fn GetProcAddress(module: *mut c_void, name: *const u8) -> *const c_void;
}

type Text = unsafe extern "system" fn(*mut u8, i64) -> i64;
type Call = unsafe extern "system" fn(*const u8, i64) -> i64;

static API: OnceLock<Option<(Call, Text)>> = OnceLock::new();
static LOCK: Mutex<()> = Mutex::new(());

/// Load the embedded library once. False means: use the Rust original.
pub fn ready() -> bool {
    API.get_or_init(|| {
        if std::env::var_os("TIGR_ANYTHING_DISABLE").is_some() {
            return None;
        }
        match load() {
            Ok(api) => Some(api),
            Err(problem) => {
                eprintln!("tigr-anything: using the Rust original: {problem}");
                None
            }
        }
    })
    .is_some()
}

fn load() -> Result<(Call, Text), String> {
    let folder = std::env::temp_dir().join("tigr-anything").join(HASH);
    let path = folder.join(FILE);
    if std::fs::read(&path).ok().as_deref() != Some(LIBRARY) {
        std::fs::create_dir_all(&folder).map_err(|e| e.to_string())?;
        std::fs::write(&path, LIBRARY).map_err(|e| e.to_string())?;
    }
    let wide: Vec<u16> = std::os::windows::ffi::OsStrExt::encode_wide(path.as_os_str())
        .chain(Some(0))
        .collect();
    let module = unsafe { LoadLibraryW(wide.as_ptr()) };
    if module.is_null() {
        return Err(format!("cannot load {}", path.display()));
    }
    let find = |name: &[u8]| {
        let address = unsafe { GetProcAddress(module, name.as_ptr()) };
        if address.is_null() { Err("a bridge symbol is missing".to_string()) } else { Ok(address) }
    };
    let contract: Text = unsafe { std::mem::transmute::<*const c_void, Text>(find(b"ta_contract\0")?) };
    let call: Call = unsafe { std::mem::transmute::<*const c_void, Call>(find(b"ta_call\0")?) };
    let read: Text = unsafe { std::mem::transmute::<*const c_void, Text>(find(b"ta_read\0")?) };
    let mut buffer = vec![0u8; 65536];
    let size = unsafe { contract(buffer.as_mut_ptr(), buffer.len() as i64) };
    if size < 0 || &buffer[..size as usize] != CONTRACT.as_bytes() {
        return Err("the library was built for a different signature".to_string());
    }
    Ok((call, read))
}

/// Send one request and return the decoded reply.
pub fn run(request: &str) -> Reply {
    let (call, read) = API.get().copied().flatten().expect("tigr-anything: not loaded");
    let output = {
        let _guard = LOCK.lock().unwrap_or_else(|poisoned| poisoned.into_inner());
        let size = unsafe { call(request.as_ptr(), request.len() as i64) };
        assert!(size >= 0, "tigr-anything: the library rejected the request");
        let mut output = vec![0u8; size as usize + 1];
        let copied = unsafe { read(output.as_mut_ptr(), size) };
        assert!(copied == size, "tigr-anything: the library reply was truncated");
        output.truncate(size as usize);
        output
    };
    let mut parser = Parser { text: &output, at: 0 };
    let Value::Map(fields) = parser.value() else { panic!("tigr-anything: malformed reply") };
    let mut reply = Reply { ok: Value::Null, after: Vec::new(), error: None };
    let (mut kind, mut message) = (None, String::new());
    for (key, value) in fields {
        match (key.as_str(), value) {
            ("ok", value) => reply.ok = value,
            ("after", Value::List(items)) => reply.after = items,
            ("error", Value::Str(text)) => kind = Some(text),
            ("message", Value::Str(text)) => message = text,
            _ => panic!("tigr-anything: malformed reply"),
        }
    }
    reply.error = kind.map(|kind| (kind, message));
    reply
}

pub struct Reply {
    pub ok: Value,
    pub after: Vec<Value>,
    pub error: Option<(String, String)>,
}

pub enum Value {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    List(Vec<Value>),
    Map(Vec<(String, Value)>),
}

/// Reads the compact JSON the bridge writes.
struct Parser<'a> {
    text: &'a [u8],
    at: usize,
}

impl Parser<'_> {
    fn skip(&mut self, byte: u8) {
        if self.text.get(self.at) == Some(&byte) {
            self.at += 1;
        }
    }

    fn string(&mut self) -> String {
        let mut units: Vec<u16> = Vec::new();
        self.at += 1;
        while self.text[self.at] != b'"' {
            let mut byte = self.text[self.at];
            self.at += 1;
            if byte == b'\\' {
                byte = self.text[self.at];
                self.at += 1;
                if byte == b'u' {
                    let hex = std::str::from_utf8(&self.text[self.at..self.at + 4]).unwrap();
                    units.push(u16::from_str_radix(hex, 16).unwrap());
                    self.at += 4;
                    continue;
                }
                byte = match byte {
                    b'n' => b'\n',
                    b'r' => b'\r',
                    b't' => b'\t',
                    b'b' => 8,
                    b'f' => 12,
                    other => other,
                };
            }
            units.push(byte as u16);
        }
        self.at += 1;
        String::from_utf16_lossy(&units)
    }

    fn value(&mut self) -> Value {
        while self.text[self.at] == b' ' {
            self.at += 1;
        }
        match self.text[self.at] {
            b'{' => {
                self.at += 1;
                let mut fields = Vec::new();
                while self.text[self.at] != b'}' {
                    let key = self.string();
                    self.skip(b':');
                    fields.push((key, self.value()));
                    self.skip(b',');
                }
                self.at += 1;
                Value::Map(fields)
            }
            b'[' => {
                self.at += 1;
                let mut items = Vec::new();
                while self.text[self.at] != b']' {
                    items.push(self.value());
                    self.skip(b',');
                }
                self.at += 1;
                Value::List(items)
            }
            b'"' => Value::Str(self.string()),
            _ => {
                let start = self.at;
                while self.at < self.text.len() && !b",]}".contains(&self.text[self.at]) {
                    self.at += 1;
                }
                let word = std::str::from_utf8(&self.text[start..self.at]).unwrap();
                match word {
                    "true" => Value::Bool(true),
                    "false" => Value::Bool(false),
                    "null" => Value::Null,
                    "NaN" => Value::Float(f64::NAN),
                    "Infinity" => Value::Float(f64::INFINITY),
                    "-Infinity" => Value::Float(f64::NEG_INFINITY),
                    _ => match word.parse::<i64>() {
                        Ok(number) => Value::Int(number),
                        Err(_) => Value::Float(word.parse().unwrap()),
                    },
                }
            }
        }
    }
}

pub trait In: Sized {
    fn take(value: Value) -> Self;
}

impl In for () {
    fn take(_: Value) -> Self {}
}

macro_rules! integer_replies {
    ($($number:ty),*) => {$(
        impl In for $number {
            fn take(value: Value) -> Self {
                match value {
                    Value::Int(number) => <$number>::try_from(number).expect("tigr-anything: integer out of range"),
                    _ => panic!("tigr-anything: expected an integer"),
                }
            }
        }
    )*};
}
integer_replies!(i8, i16, i32, i64, isize, u8, u16, u32, u64, usize);

impl In for f32 {
    fn take(value: Value) -> Self {
        f64::take(value) as f32
    }
}

impl In for f64 {
    fn take(value: Value) -> Self {
        match value {
            Value::Float(number) => number,
            Value::Int(number) => number as f64,
            _ => panic!("tigr-anything: expected a float"),
        }
    }
}

impl In for bool {
    fn take(value: Value) -> Self {
        match value {
            Value::Bool(flag) => flag,
            _ => panic!("tigr-anything: expected a bool"),
        }
    }
}

impl In for String {
    fn take(value: Value) -> Self {
        match value {
            Value::Str(text) => text,
            _ => panic!("tigr-anything: expected a string"),
        }
    }
}

impl<T: In> In for Vec<T> {
    fn take(value: Value) -> Self {
        match value {
            Value::List(items) => items.into_iter().map(T::take).collect(),
            _ => panic!("tigr-anything: expected a list"),
        }
    }
}

fn pairs<T: In>(value: Value) -> impl Iterator<Item = (String, T)> {
    match value {
        Value::Map(fields) => fields.into_iter().map(|(key, item)| (key, T::take(item))),
        _ => panic!("tigr-anything: expected a map"),
    }
}

impl<T: In> In for std::collections::HashMap<String, T> {
    fn take(value: Value) -> Self {
        pairs(value).collect()
    }
}

impl<T: In> In for std::collections::BTreeMap<String, T> {
    fn take(value: Value) -> Self {
        pairs(value).collect()
    }
}
