"""SQLAlchemy models for document metadata."""

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from db.database import Base


class DocumentStatus:
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    DELETING = "deleting"
    REPLACING = "replacing"


class DocumentMetadata(Base):
    """Stores metadata for documents that have been embedded."""

    __tablename__ = "document_metadata"
    __table_args__ = {"schema": "finagentx"}

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False, index=True)
    file_path = Column(Text, nullable=False)
    file_type = Column(String(50), nullable=True)
    chunk_count = Column(Integer, nullable=False, default=0)
    status = Column(
        String(20), nullable=False, default=DocumentStatus.UPLOADED, index=True
    )
    celery_task_id = Column(String(255), nullable=True)
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    chunks = relationship(
        "DocumentChunk", back_populates="document", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<DocumentMetadata(id={self.id}, filename='{self.filename}')>"


class DocumentChunk(Base):
    """Stores individual text chunks from documents."""

    __tablename__ = "document_chunks"
    __table_args__ = {"schema": "finagentx"}

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(
        Integer,
        ForeignKey("finagentx.document_metadata.id"),
        nullable=False,
        index=True,
    )
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("DocumentMetadata", back_populates="chunks")

    def __repr__(self):
        return (
            f"<DocumentChunk(id={self.id}, document_id={self.document_id}, "
            f"chunk_index={self.chunk_index})>"
        )
