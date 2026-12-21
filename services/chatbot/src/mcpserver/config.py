import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    TLS_ENABLED = os.getenv("TLS_ENABLED", "false").lower() in ("true", "1", "yes")
    INTERNAL_CA_CERT = os.getenv("INTERNAL_CA_CERT") or True
    CORS_ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:8888,https://localhost:8443",
        ).split(",")
        if origin.strip()
    ]
    WEB_SERVICE = os.getenv("WEB_SERVICE", "crapi-web")
    IDENTITY_SERVICE = os.getenv("IDENTITY_SERVICE", "crapi-identity:8080")
    CHROMA_PERSIST_DIRECTORY = os.getenv("CHROMA_PERSIST_DIRECTORY", "/app/vectorstore")
    OPENAPI_SPEC = os.getenv("OPENAPI_SPEC", "/app/resources/crapi-openapi-spec.json")
    API_USER = os.getenv("API_USER", "admin@example.com")
    API_PASSWORD = os.getenv("API_PASSWORD", "Admin!123")
