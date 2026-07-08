"""Email captcha model used for registration verification."""

from sqlalchemy import Column, Integer, String, DateTime, Index
from sqlalchemy.sql import func

from app.models.base import Base


class EmailCaptcha(Base):
    __tablename__ = "email_captchas"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(100), nullable=False, index=True)
    purpose = Column(String(32), nullable=False, index=True, default="register")
    code_hash = Column(String(64), nullable=False)
    expire_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("idx_email_captchas_email_purpose", "email", "purpose"),
    )
