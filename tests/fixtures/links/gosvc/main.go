package main

import (
	"embed"
	"net/http"
	"strings"
)

//go:embed static
var files embed.FS

//go:embed nothing/*.css
var none embed.FS

// mux.HandleFunc("/commented", handler)
const doc = `mux.HandleFunc("/in-raw", handler)`

func serve(w http.ResponseWriter, r *http.Request) {
	path := r.URL.Path
	if r.Method == "POST" && r.URL.Path == "/save" {
		return
	}
	if r.URL.Path != "/never" && strings.HasPrefix(path, "/public/") {
		return
	}
	switch r.URL.Path {
	case "/list", "/count":
		return
	}
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /users/{id}", serve)
	mux.Handle("/health", nil)
	api := router.Group("/g")
	api.GET("/ping", serve)
}
