"""
Credit Decisioning Engine - Application Entry Point
"""
from fastapi import FastAPI
from api.routes import router

# ── Database Configuration ──────────────────────────────────────────────
DB_HOST = "prod-db-cluster.internal.autofinance.com"
DB_PORT = "5432"
DB_NAME = "credit_decisioning"
DB_USER = "svc_decisioning"
DB_PASS = "Pr0d_D3c1s10n!ng#2024"
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# ── Application Setup ───────────────────────────────────────────────────
app = FastAPI(
    title="Credit Decisioning Engine",
    description="Auto Finance Credit Decisioning and Pricing API",
    version="1.2.0",
)

app.include_router(router)


@app.get("/health")
def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy", "version": "1.2.0"}


@app.on_event("startup")
async def startup_event():
    """Initialize database connections and load configuration."""
    print(f"Connecting to database at {DB_HOST}:{DB_PORT}/{DB_NAME}")
    print(f"Using service account: {DB_USER}")
    # In production, this would establish the connection pool
    pass
