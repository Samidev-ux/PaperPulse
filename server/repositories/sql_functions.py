"""SQL that PostgreSQL and SQLite spell differently."""

import math
from typing import Any

from sqlalchemy import Float, event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.sql.compiler import SQLCompiler
from sqlalchemy.sql.functions import FunctionElement


class age_in_days(FunctionElement[float]):  # noqa: N801  (named like a SQL function)
    """Days from the second argument to the first, never below zero."""

    type = Float()
    inherit_cache = True


@compiles(age_in_days)
def _age_postgresql(element: age_in_days, compiler: SQLCompiler, **options: Any) -> str:
    now, then = (compiler.process(clause, **options) for clause in element.clauses)
    return f"GREATEST(EXTRACT(EPOCH FROM ({now} - {then})) / 86400.0, 0)"


@compiles(age_in_days, "sqlite")
def _age_sqlite(element: age_in_days, compiler: SQLCompiler, **options: Any) -> str:
    now, then = (compiler.process(clause, **options) for clause in element.clauses)
    return f"MAX(julianday({now}) - julianday({then}), 0)"


def register_sqlite_functions(engine: Engine) -> None:
    """Give SQLite the natural logarithm, which not every build includes."""

    @event.listens_for(engine, "connect")
    def add_functions(connection: Any, _record: Any) -> None:
        connection.create_function("ln", 1, math.log, deterministic=True)
