"""Users and their research runs, in PostgreSQL (DATABASE_URL) or a SQLite file."""
import json
import logging
import re
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import ForeignKey, String, Text, create_engine, event, select, text
from sqlalchemy.exc import IntegrityError, OperationalError, ProgrammingError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from src.utils.helpers import ROOT, env_value

logger = logging.getLogger(__name__)
HISTORY_LENGTH = 50


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    created: Mapped[str] = mapped_column(String(40), default=now)


class ResearchRun(Base):
    __tablename__ = "research_runs"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="CASCADE"), index=True)
    topic: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(20))         # running, completed, no_sources or failed
    step: Mapped[str] = mapped_column(String(200), default="")
    result: Mapped[Optional[str]] = mapped_column(Text)     # the whole run as JSON
    created: Mapped[str] = mapped_column(String(40), default=now)


class Database:
    def __init__(self, url: str = ""):
        url = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url or f"sqlite:///{ROOT / 'ai_research.db'}")
        self.engine = create_engine(url, pool_pre_ping=True)
        self.kind = "PostgreSQL" if self.engine.dialect.name == "postgresql" else "SQLite"
        if self.kind == "SQLite":
            event.listen(self.engine, "connect", lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"))
        try:
            Base.metadata.create_all(self.engine)
        except (IntegrityError, OperationalError, ProgrammingError):
            Base.metadata.create_all(self.engine)       # the web page and the API may start at the same moment

    @contextmanager
    def session(self):
        with Session(self.engine) as session, session.begin():
            yield session

    def is_up(self) -> bool:
        try:
            with self.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except Exception as error:
            logger.warning("Database: %s", type(error).__name__)
            return False

    # --- accounts ---

    def add_account(self, email: str, password_hash: str) -> Optional[int]:
        """None if the email is already registered."""
        try:
            with self.session() as session:
                account = Account(email=email, password_hash=password_hash)
                session.add(account)
                session.flush()
                return account.id
        except IntegrityError:
            return None

    def find_account(self, email: str = "", account_id: int = 0) -> Optional[Dict[str, Any]]:
        condition = Account.email == email if email else Account.id == account_id
        with self.session() as session:
            account = session.scalar(select(Account).where(condition))
            return account and {"id": account.id, "email": account.email, "password_hash": account.password_hash}

    # --- research runs ---

    def save_run(self, run_id: str, account_id: int, topic: str, status: str, step: str = "",
                 result: Optional[Dict[str, Any]] = None) -> None:
        with self.session() as session:
            session.merge(ResearchRun(id=run_id, account_id=account_id, topic=topic, status=status, step=step[:200],
                                      result=json.dumps(result, ensure_ascii=False) if result else None))

    def get_run(self, run_id: str, account_id: int) -> Optional[Dict[str, Any]]:
        """A user can only read their own runs."""
        with self.session() as session:
            run = session.scalar(select(ResearchRun).where(ResearchRun.id == run_id, ResearchRun.account_id == account_id))
            return run and self._as_dict(run)

    def list_runs(self, account_id: int) -> List[Dict[str, Any]]:
        with self.session() as session:
            runs = session.scalars(select(ResearchRun).where(ResearchRun.account_id == account_id)
                                   .order_by(ResearchRun.created.desc()).limit(HISTORY_LENGTH))
            return [self._as_dict(run) for run in runs]

    def delete_run(self, run_id: str, account_id: int) -> bool:
        with self.session() as session:
            run = session.scalar(select(ResearchRun).where(ResearchRun.id == run_id, ResearchRun.account_id == account_id))
            if run:
                session.delete(run)
            return bool(run)

    def close_open_runs(self) -> None:
        """Runs that were cut off when the API stopped."""
        with self.session() as session:
            for run in session.scalars(select(ResearchRun).where(ResearchRun.status == "running")):
                run.status, run.step = "failed", "The server was restarted. Please start this run again."

    @staticmethod
    def _as_dict(run: ResearchRun) -> Dict[str, Any]:
        return {"id": run.id, "topic": run.topic, "status": run.status, "step": run.step, "created": run.created,
                "result": json.loads(run.result) if run.result else None}


_database = None


def get_database() -> Database:
    global _database
    if _database is None:
        _database = Database(env_value("DATABASE_URL"))
    return _database
