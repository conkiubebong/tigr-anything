const API = "/api";
const item = (id: string) => `${API}/items/${encodeURIComponent(id)}`;

const send = (url: string, body: unknown) =>
  fetch(url, { method: "POST", body: JSON.stringify(body) });

export function load(id: string, verb: string, dynamic: string) {
  // fetch("/api/commented")
  /* new WebSocket("/ws/commented") */
  const text = "call fetch('/api/in-a-string') later";
  const pattern = /fetch\("\/api\/in-a-regex"\)/;
  fetch("/api/items");
  fetch("/api/items", { method: "DELETE" });
  fetch(`/api/items/${id}`);
  fetch(`${item(id)}/tags?force=${id}`, { method: "POST" });
  send("/api/login", {});
  fetch("/api/nowhere");
  fetch(dynamic);
  fetch("https://example.com/api/items");
  new WebSocket(`ws://${location.host}/ws/feed`);
  new Worker(new URL("./worker.ts", import.meta.url));
  axios.put("/api/profile", {});
  const go = wsUrl("/ws/feed");
  fetch("/v1/status");
  fetch("/");
  if (verb.includes("/api/login") || verb === "/api/download") return;
}

export const View = ({ on }: { on: boolean }) => (
  <div className="card themed">
    <p>Don't stop: a user's text</p>
    <span className={`title ${on ? "on" : ""}`}>x</span>
    <a href="/api/download">get</a>
  </div>
);
