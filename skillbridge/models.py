"""SQLAlchemy 2.0 typed ORM models."""
from __future__ import annotations

from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_id: Mapped[str | None] = mapped_column(String, nullable=True)
    title_raw: Mapped[str] = mapped_column(String)
    title_norm: Mapped[str] = mapped_column(String)
    company: Mapped[str] = mapped_column(String)
    city_raw: Mapped[str] = mapped_column(String)
    city_norm: Mapped[str] = mapped_column(String)
    description_raw: Mapped[str] = mapped_column(String)
    description_norm: Mapped[str] = mapped_column(String)
    experience_level: Mapped[str] = mapped_column(String)
    language: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String)
    category_reason: Mapped[str] = mapped_column(String)
    posted_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String)


class SkillRow(Base):
    __tablename__ = "skills"

    skill_id: Mapped[str] = mapped_column(String, primary_key=True)
    esco_label: Mapped[str] = mapped_column(String)
    esco_group: Mapped[str] = mapped_column(String)
    label_ar: Mapped[str] = mapped_column(String)


class JobSkill(Base):
    __tablename__ = "job_skills"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.skill_id"))
    evidence: Mapped[str] = mapped_column(String)
    method: Mapped[str] = mapped_column(String, default="keyword")


class Course(Base):
    __tablename__ = "courses"

    code: Mapped[str] = mapped_column(String, primary_key=True)
    name_en: Mapped[str] = mapped_column(String)
    name_ar: Mapped[str] = mapped_column(String)
    description_en: Mapped[str] = mapped_column(String)
    description_ar: Mapped[str] = mapped_column(String)
    level: Mapped[int] = mapped_column()


class CourseSkill(Base):
    __tablename__ = "course_skills"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    course_code: Mapped[str] = mapped_column(ForeignKey("courses.code"))
    skill_id: Mapped[str] = mapped_column(ForeignKey("skills.skill_id"))
    evidence: Mapped[str] = mapped_column(String)
