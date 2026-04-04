import time
import logging
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# Import our new router
from src.api.routes import router as document_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AI Document Analysis API",
    description="Production-ready endpoint for extracting and analyzing document entities and sentiment.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # The ultimate wildcard is back!
    allow_credentials=False,  # <-- THIS IS THE SECRET FIX. Set this to False!
    allow_methods=["*"],
    allow_headers=["*"],
)


# Performance Telemetry Middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"Path: {request.url.path} | Method: {request.method} | Time: {process_time:.3f}s")
    response.headers["X-Process-Time"] = str(process_time)
    return response

# Global Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global error handler caught: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "fileName": "unknown", 
            "error_message": f"Internal Server Error: {str(exc)}"
        }
    )

# Hooking up the router
app.include_router(document_router)