"""User-scoped provider API keys.

Each user can configure their own OpenAI/Anthropic API key.
Keys are stored encrypted-at-rest (best-effort) and are used at call-time.
"""

from __future__ import annotations

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, CheckConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import Base


class UserProviderKey(Base):
    __tablename__ = "user_provider_keys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    # openai=GPT, anthropic=Claude
    provider = Column(String(20), nullable=False, index=True)

    # Encrypted via app.utils.secret_crypto (may contain plaintext for legacy/back-compat)
    api_key_encrypted = Column(String(2048), nullable=False, default="", server_default="")

    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", backref="provider_keys")

    __table_args__ = (
        CheckConstraint("provider IN ('openai', 'anthropic')", name="check_user_provider_key_provider"),
        Index("uq_user_provider_key", "user_id", "provider", unique=True),
    )

    def __repr__(self) -> str:
        return f"<UserProviderKey(id={self.id}, user_id={self.user_id}, provider='{self.provider}')>"
