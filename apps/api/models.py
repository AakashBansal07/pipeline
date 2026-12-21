from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import String, Date, DateTime, ForeignKey, Numeric, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

class Segment(Base):
    __tablename__ = "pipeline_segments"
    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    budget: Mapped[Decimal] = mapped_column(Numeric(15,2))

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))

class IngestionRun(Base):
    __tablename__ = "ingestion_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    file_name: Mapped[str] = mapped_column(String(255))
    file_sha256: Mapped[str] = mapped_column(String(64))
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    rows_parsed: Mapped[int] = mapped_column(Integer, default=0)
    rows_inserted: Mapped[int] = mapped_column(Integer, default=0)
    rows_skipped: Mapped[int] = mapped_column(Integer, default=0)
    rows_rejected: Mapped[int] = mapped_column(Integer, default=0)

class Voucher(Base):
    __tablename__ = "vouchers"
    id: Mapped[int] = mapped_column(primary_key=True)
    tally_guid: Mapped[str] = mapped_column(String(100), unique=True)
    voucher_num: Mapped[str] = mapped_column(String(50))
    voucher_type: Mapped[str] = mapped_column(String(50))
    entry_date: Mapped[date] = mapped_column(Date)
    party_ledger: Mapped[str | None] = mapped_column(String(100), nullable=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("ingestion_runs.id"))
    lines: Mapped[list["VoucherLine"]] = relationship(back_populates="voucher", cascade="all, delete-orphan")

class VoucherLine(Base):
    __tablename__ = "voucher_lines"
    id: Mapped[int] = mapped_column(primary_key=True)
    voucher_id: Mapped[int] = mapped_column(ForeignKey("vouchers.id"))
    ledger_name: Mapped[str] = mapped_column(String(100))
    segment_id: Mapped[str | None] = mapped_column(ForeignKey("pipeline_segments.id"), nullable=True)
    debit: Mapped[Decimal] = mapped_column(Numeric(15,2), default=0)
    credit: Mapped[Decimal] = mapped_column(Numeric(15,2), default=0)
    voucher: Mapped[Voucher] = relationship(back_populates="lines")

class RejectedRecord(Base):
    __tablename__ = "rejected_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("ingestion_runs.id"))
    tally_guid: Mapped[str | None] = mapped_column(String(100), nullable=True)
    reason_code: Mapped[str] = mapped_column(String(50))
    reason_text: Mapped[str] = mapped_column(Text)
    raw_xml: Mapped[str] = mapped_column(Text)
