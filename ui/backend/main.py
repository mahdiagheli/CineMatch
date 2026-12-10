from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.routes import router as api_router
from backend.core.exceptions import CineMatchError
from backend.db.movie_repository import movie_repository
from backend.services.mapping_service import mapping_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # بارگذاری یک‌بار دیتاست و Mapping در زمان استارتاپ
    movie_repository.load()
    mapping_service.load()
    yield


app = FastAPI(
    title="CineMatch Backend API",
    version="1.0.0",
    lifespan=lifespan,
)

# اجازه دسترسی به فرانت‌اند محلی (Live Server / file://)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(CineMatchError)
async def cinematch_error_handler(request: Request, exc: CineMatchError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


app.include_router(api_router)