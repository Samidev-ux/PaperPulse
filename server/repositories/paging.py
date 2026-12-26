"""Reads one page of an ordered query, with the total number of matches."""

from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from server.domain.pagination import Page, PageRequest


def query_page[T](session: Session, statement: Select[tuple[T]], request: PageRequest) -> Page[T]:
    total = _count(session, statement)
    rows = session.scalars(statement.offset(request.offset).limit(request.page_size))
    return Page(list(rows), total, request)


def _count(session: Session, statement: Select[Any]) -> int:
    counted = select(func.count()).select_from(statement.order_by(None).subquery())
    return session.scalar(counted) or 0
