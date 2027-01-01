from http.server import BaseHTTPRequestHandler


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        path = self.path
        if path == "/v1/entries":
            self.reply()
        elif path in ("/v1/version", "/version.json"):
            self.reply()


ROUTES = {
    "/v1/settings": Handler.do_POST,
}