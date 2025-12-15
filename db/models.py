import datetime as dt
from sqlalchemy import JSON, Date, String, DateTime, ForeignKey, Integer, BigInteger, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .base import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # telegram id
    chat_id: Mapped[int] = mapped_column(BigInteger)
    current_method: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    groups: Mapped[list["Group"]] = relationship(back_populates="owner")
class UserReviewSettings(Base):
    __tablename__ = "user_review_settings"

    user_id = mapped_column(ForeignKey("users.id"), primary_key=True)

    # ["08:00", "09:00", "11:00", "14:00", "18:00"]
    review_slots = mapped_column(JSON, default=list)

    timezone = mapped_column(String(50), default="Asia/Tashkent")

    # spam protection
    last_notified_at = mapped_column(DateTime, nullable=True)

class Group(Base):
    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255))
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    owner: Mapped["User"] = relationship(back_populates="groups")
    words: Mapped[list["Word"]] = relationship(back_populates="group")


class Word(Base):
    __tablename__ = "words"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    source_text: Mapped[str] = mapped_column(String(255))   # EN
    target_text: Mapped[str] = mapped_column(String(255))   # UZ
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    group: Mapped["Group"] = relationship(back_populates="words")


class LearningState(Base):
    __tablename__ = "learning_states"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    word_id: Mapped[int] = mapped_column(ForeignKey("words.id"))
    method: Mapped[str] = mapped_column(String(50))
    next_review_at: Mapped[dt.datetime] = mapped_column(Date, nullable=False)
    correct_in_row: Mapped[int] = mapped_column(Integer, default=0)
    box: Mapped[int | None] = mapped_column(Integer, nullable=True)


class ActiveTest(Base):
    __tablename__ = "active_tests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("groups.id"), nullable=True)
    method: Mapped[str] = mapped_column(String(50))
    questions_json: Mapped[str] = mapped_column(Text)
    current_index: Mapped[int] = mapped_column(Integer, default=0)
    correct_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)


class TestResult(Base):
    __tablename__ = "test_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("groups.id"), nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    total_questions: Mapped[int] = mapped_column(Integer)
    correct_answers: Mapped[int] = mapped_column(Integer)
    mistakes_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
