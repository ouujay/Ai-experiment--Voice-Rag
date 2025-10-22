"""
SQLAlchemy database models for VoiceRAG
Based on PRD v2.0 Section 8.1
"""
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Text,
    ForeignKey, CheckConstraint, UniqueConstraint, TIMESTAMP
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import uuid


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    owner = relationship("User", foreign_keys=[owner_id], back_populates="owned_organization")
    members = relationship("User", foreign_keys="User.organization_id", back_populates="organization")
    connections = relationship("Connection", back_populates="organization", cascade="all, delete-orphan")
    files = relationship("File", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    name = Column(String(255))
    account_type = Column(String(20), nullable=False)  # 'individual' or 'organization'
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    role = Column(String(20))  # 'owner', 'admin', 'member'
    email_verified = Column(Boolean, default=False)
    verification_token = Column(String(255))
    reset_token = Column(String(255))
    reset_token_expires = Column(TIMESTAMP)
    last_login = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    organization = relationship("Organization", foreign_keys=[organization_id], back_populates="members")
    owned_organization = relationship("Organization", foreign_keys="Organization.owner_id", back_populates="owner", uselist=False)
    files = relationship("File", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "account_type IN ('individual', 'organization')",
            name="check_account_type"
        ),
        CheckConstraint(
            "(account_type = 'individual' AND organization_id IS NULL) OR "
            "(account_type = 'organization' AND organization_id IS NOT NULL)",
            name="check_org_users_have_org"
        ),
    )


class Invitation(Base):
    __tablename__ = "invitations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    email = Column(String(255), nullable=False, index=True)
    invited_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    token = Column(String(255), unique=True, nullable=False)
    status = Column(String(20), default="pending")  # 'pending', 'accepted', 'expired'
    expires_at = Column(TIMESTAMP, default=lambda: func.now() + func.make_interval(0, 0, 0, 7))
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'accepted', 'expired')",
            name="check_invitation_status"
        ),
    )


class Connection(Base):
    __tablename__ = "connections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False, default="postgresql")
    host = Column(String(255), nullable=False)
    port = Column(Integer, nullable=False)
    database = Column(String(255), nullable=False)
    username = Column(String(255), nullable=False)
    password = Column(Text, nullable=False)  # Encrypted with Fernet
    status = Column(String(20), default="active")  # 'active', 'error', 'offline'
    last_sync_at = Column(TIMESTAMP)
    last_health_check = Column(TIMESTAMP)
    health_status = Column(String(20), default="unknown")  # 'healthy', 'slow', 'offline', 'unknown'
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    organization = relationship("Organization", back_populates="connections")
    scopes = relationship("Scope", back_populates="connection", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="unique_connection_per_org"),
        CheckConstraint("status IN ('active', 'error', 'offline')", name="check_connection_status"),
        CheckConstraint("health_status IN ('healthy', 'slow', 'offline', 'unknown')", name="check_health_status"),
    )


class Scope(Base):
    __tablename__ = "scopes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    connection_id = Column(UUID(as_uuid=True), ForeignKey("connections.id", ondelete="CASCADE"))
    config = Column(JSONB, nullable=False)  # {"allowed_tables": {...}}
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    # Relationships
    connection = relationship("Connection", back_populates="scopes")


class File(Base):
    __tablename__ = "files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)  # 'pdf', 'docx', 'pptx'
    file_size = Column(Integer, nullable=False)
    file_path = Column(Text, nullable=False)
    chunks_count = Column(Integer)
    status = Column(String(20), default="processing")  # 'processing', 'ready', 'error'
    created_at = Column(TIMESTAMP, server_default=func.now())
    expires_at = Column(TIMESTAMP)

    # Relationships
    user = relationship("User", back_populates="files")
    organization = relationship("Organization", back_populates="files")
    sessions = relationship("Session", back_populates="file", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        CheckConstraint("file_type IN ('pdf', 'docx', 'pptx')", name="check_file_type"),
        CheckConstraint("status IN ('processing', 'ready', 'error')", name="check_file_status"),
    )


class Session(Base):
    __tablename__ = "sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"))
    file_id = Column(UUID(as_uuid=True), ForeignKey("files.id", ondelete="CASCADE"))
    mode = Column(String(20), nullable=False)  # 'file' or 'company'
    created_at = Column(TIMESTAMP, server_default=func.now())
    expires_at = Column(TIMESTAMP, default=lambda: func.now() + func.make_interval(0, 0, 1), index=True)

    # Relationships
    user = relationship("User", back_populates="sessions")
    file = relationship("File", back_populates="sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan")

    # Constraints
    __table_args__ = (
        CheckConstraint("mode IN ('file', 'company')", name="check_session_mode"),
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(UUID(as_uuid=True), ForeignKey("sessions.id", ondelete="CASCADE"), index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    sources = Column(JSONB)  # ["Page 3", "orders table"]
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationships
    session = relationship("Session", back_populates="messages")
    user = relationship("User", back_populates="messages")

    # Constraints
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="check_message_role"),
    )


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50))
    resource_id = Column(UUID(as_uuid=True))
    ip_address = Column(String(45))
    user_agent = Column(Text)
    success = Column(Boolean, default=True)
    error_message = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now(), index=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")
