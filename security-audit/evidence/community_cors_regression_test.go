package middlewares

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestUnlistedOriginReceivesNoCORSGrant(t *testing.T) {
	t.Setenv("CORS_ALLOWED_ORIGINS", "https://app.example.test")
	request := httptest.NewRequest(http.MethodGet, "/", nil)
	request.Header.Set("Origin", "https://untrusted.invalid")
	response := httptest.NewRecorder()

	AccessControlMiddleware(http.HandlerFunc(func(http.ResponseWriter, *http.Request) {
	})).ServeHTTP(response, request)

	if got := response.Header().Get("Access-Control-Allow-Origin"); got != "" {
		t.Fatalf("unexpected CORS grant for unlisted origin: %q", got)
	}
}

func TestListedOriginReceivesCORSGrant(t *testing.T) {
	t.Setenv("CORS_ALLOWED_ORIGINS", "https://app.example.test")
	request := httptest.NewRequest(http.MethodGet, "/", nil)
	request.Header.Set("Origin", "https://app.example.test")
	response := httptest.NewRecorder()

	AccessControlMiddleware(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	})).ServeHTTP(response, request)

	if got := response.Header().Get("Access-Control-Allow-Origin"); got != "https://app.example.test" {
		t.Fatalf("unexpected allowed origin: %q", got)
	}
}
