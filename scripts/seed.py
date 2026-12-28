"""Creates the first Admin, the external sources and the starting categories.

Safe to run more than once: existing records are left unchanged.
Run after migrations:  python -m scripts.seed
"""

import logging

from sqlalchemy.orm import Session

from server.core.config import Settings, get_settings
from server.core.database import build_engine, build_session_factory
from server.core.encryption import SecretCipher
from server.core.logging_config import configure_logging
from server.core.security import TokenService
from server.domain.enums import Role, SourceKind
from server.models import Category, Source
from server.repositories.category_repository import CategoryRepository
from server.repositories.source_repository import SourceRepository
from server.repositories.user_repository import UserRepository
from server.services.auth_service import AuthService
from server.sources.registry import ARXIV_SOURCE_NAME, SEMANTIC_SCHOLAR_SOURCE_NAME

logger = logging.getLogger(__name__)

STARTING_CATEGORIES: list[tuple[str, list[str], list[str]]] = [
    ("NLP", ["cs.CL"], ["language model", "NLP", "machine translation", "text-to-SQL", "RAG"]),
    ("Computer Vision", ["cs.CV"], ["image", "vision", "segmentation", "object detection"]),
    ("Machine Learning", ["cs.LG", "stat.ML"], ["neural network", "deep learning", "optimizer"]),
    ("Artificial Intelligence", ["cs.AI"], ["agent", "reasoning", "planning"]),
    ("Robotics", ["cs.RO"], ["robot", "manipulation", "locomotion"]),
]


def seed_admin(session: Session, settings: Settings) -> None:
    users = UserRepository(session)
    if users.find_by_email(settings.seed_admin_email):
        logger.info("Admin already exists")
        return
    tokens = TokenService(settings.jwt_secret, settings.jwt_algorithm, settings.jwt_expiry_minutes)
    admin = AuthService(users, tokens).register(
        settings.seed_admin_username,
        settings.seed_admin_email,
        settings.seed_admin_password,
        role=Role.ADMIN,
    )
    admin.email_verified = True  # the operator chose this address in .env
    users.save(admin)
    logger.info("Created admin %s", settings.seed_admin_email)


def seed_sources(session: Session, settings: Settings) -> None:
    sources = SourceRepository(session)
    wanted = [
        Source(name=ARXIV_SOURCE_NAME, kind=SourceKind.PAPERS, base_url=settings.arxiv_base_url),
        Source(
            name=SEMANTIC_SCHOLAR_SOURCE_NAME,
            kind=SourceKind.CITATIONS,
            base_url=settings.semantic_scholar_base_url,
            api_key=SecretCipher(settings.jwt_secret).encrypt(settings.semantic_scholar_api_key),
        ),
    ]
    for source in wanted:
        if sources.find_by_name(source.name) is None:
            sources.save(source)
            logger.info("Created source %s", source.name)


def seed_categories(session: Session) -> None:
    categories = CategoryRepository(session)
    for name, codes, keywords in STARTING_CATEGORIES:
        if categories.find_by_name(name) is None:
            categories.add(Category(name=name, source_codes=codes, keywords=keywords))
            logger.info("Created category %s", name)


def main() -> None:
    configure_logging()
    settings = get_settings()
    session_factory = build_session_factory(build_engine(settings.database_url))
    with session_factory() as session:
        seed_admin(session, settings)
        seed_sources(session, settings)
        seed_categories(session)


if __name__ == "__main__":
    main()
