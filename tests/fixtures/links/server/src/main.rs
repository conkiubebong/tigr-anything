// .route("/api/commented", get(nothing))
/* outer /* nested */ .route("/api/commented2", get(nothing)) */
static GREETING: &str = include_str!("../assets/hello.txt");
static PAGE: &[u8] = include_bytes!(concat!(env!("CARGO_MANIFEST_DIR"), "/assets/page.bin"));
static BUILT: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/built.bin"));

fn app<'a>(name: &'a str) -> Router {
    let note = r#"say .route("/api/in-raw", get(x))"#;
    let quote = '"';
    Router::new()
        .route("/api/items", get(list).delete(clear))
        .route("/api/items/{id}", get(one))
        .route("/api/items/{id}/tags", post(tag))
        .route("/api/login", post(auth::login).layer(limit::max(8)))
        .route("/api/profile", axum::routing::put(profile))
        .route("/api/download", get(download))
        .route("/ws/feed", get(feed::ws))
        .nest("/v1", versioned())
}

fn versioned() -> Router {
    Router::new().route("/status", get(status))
}

#[cfg(test)]
mod tests {
    fn fake() {
        Router::new().route("/api/nowhere", get(mock));
    }
}
