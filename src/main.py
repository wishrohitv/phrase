import logging
import os
from contextlib import asynccontextmanager

import bcrypt
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from redis_fastapi import FastAPIRedis
from sqlalchemy import select
from sqlalchemy.ext.asyncio.session import AsyncSession

from database import AsyncSessionLocal, engine
from models.base import Base
from modules.auth.routes import auth
from modules.billing.routes import billing
from modules.billing.webhooks.dodo.dodo import webhooks
from modules.chat.routes import chats
from modules.feature.routes import feature
from modules.title.routes import title
from modules.user.routes import user
from settings import settings
from utils import BadRequestException
from utils.datetime_utc import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Schedule temp file cleanup
def clean_temp_file():
    dir = os.path.join(os.getcwd(), "src/temp")
    if len(os.listdir(dir)) > 0:
        for f in os.listdir(dir):
            file_created = datetime.fromtimestamp(
                os.path.getctime(os.path.join(dir, f))
            )

            if datetime.utcnow() - file_created > timedelta(minutes=30):
                logger.info(f"Removing file: {os.path.join(dir, f)}")
                os.remove(os.path.join(dir, f))
        logger.info("clean_temp_file")
    else:
        logger.info("Nothing to clean temp")


async def create_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        logger.info("Database table created (if not exist).")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    scheduler = BackgroundScheduler()
    scheduler.add_job(clean_temp_file, "cron", minute="*/20")
    scheduler.start()

    from models import Language, UserRole, Users

    db: AsyncSession = AsyncSessionLocal()
    try:
        # Using object-based query layout instead of text()

        existing_user = await db.scalar(
            select(Users).filter_by(email=settings.ADMIN_EMAIL.get_secret_value())
        )

        if not existing_user:
            # Creating a clean model instance object
            new_admin = Users(
                name=settings.ADMIN_NAME,
                email=settings.ADMIN_EMAIL.get_secret_value(),
                password=bcrypt.hashpw(
                    settings.AMDIN_PASSWORD.get_secret_value().encode("utf-8"),
                    bcrypt.gensalt(rounds=settings.SALT_ROUNDS),
                ),
                is_verified=True,
                native_language=Language.ENGLISH,
                role=UserRole.ADMIN,
            )

            # Add object to context tracking pool
            db.add(new_admin)

            # Commit pushes the transaction and ends it
            await db.commit()
            logger.info("Database successfully seeded using SQLAlchemy models.")
        else:
            logger.info("Seed data already exists.")

    except Exception as e:
        await db.rollback()
        logger.error(f"Failed to seed database: {e}")
    finally:
        await db.close()  # Prevents DetachedInstance bugs down the line
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
FastAPIRedis(app).lifespan().caching()
app.include_router(user, prefix="/api")
app.include_router(auth, prefix="/api")
app.include_router(title, prefix="/api")
app.include_router(feature, prefix="/api")
app.include_router(chats, prefix="/api")
app.include_router(billing, prefix="/api")
app.include_router(webhooks, prefix="/webhook")


@app.get("/health", status_code=200)
async def health():
    return {"status": "ok"}


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """
    Global custom pydantic validation exception
    handler to send only one formated error repsonse
    """
    errors = []

    for err in exc.errors():
        errors.append(
            {
                "location": err["loc"][0],
                "field": ".".join(map(str, err["loc"][1:])),
                "message": err["msg"],
            }
        )

    raise BadRequestException(
        # Send only one error at once
        f"{errors[0]['field']}, {errors[0]['message']}",
    )
