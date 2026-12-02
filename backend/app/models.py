from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Scan(Base):
    __tablename__ = "scans"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), nullable=False)
    status = Column(String(50), default="pending", index=True)  # pending, scanning, repairing, validating, completed, failed
    max_pages = Column(Integer, default=5)
    total_pages = Column(Integer, default=0)
    total_violations = Column(Integer, default=0)
    fixed_violations = Column(Integer, default=0)
    accessibility_score_before = Column(Float, nullable=True)
    accessibility_score_after = Column(Float, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    pages = relationship("PageScan", back_populates="scan", cascade="all, delete-orphan")


class PageScan(Base):
    __tablename__ = "page_scans"

    id = Column(Integer, primary_key=True, index=True)
    scan_id = Column(Integer, ForeignKey("scans.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(2048), nullable=False)
    title = Column(String(512), nullable=True)
    original_html = Column(Text, nullable=True)
    improved_html = Column(Text, nullable=True)
    before_screenshot_path = Column(String(1024), nullable=True)
    after_screenshot_path = Column(String(1024), nullable=True)
    lighthouse_score_before = Column(Float, nullable=True)
    lighthouse_score_after = Column(Float, nullable=True)
    axe_raw_before = Column(JSON, nullable=True)
    axe_raw_after = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    scan = relationship("Scan", back_populates="pages")
    violations = relationship("Violation", back_populates="page", cascade="all, delete-orphan")


class Violation(Base):
    __tablename__ = "violations"

    id = Column(Integer, primary_key=True, index=True)
    page_id = Column(Integer, ForeignKey("page_scans.id", ondelete="CASCADE"), nullable=False)
    rule_id = Column(String(128), nullable=False, index=True)
    impact = Column(String(32), nullable=False, default="moderate")  # critical, serious, moderate, minor
    wcag_tags = Column(JSON, default=list)
    description = Column(Text, nullable=False)
    help_text = Column(Text, nullable=True)
    help_url = Column(String(1024), nullable=True)
    target_selector = Column(Text, nullable=False)
    html_snippet = Column(Text, nullable=True)
    status = Column(String(32), default="open")  # open, patched, verified, failed

    page = relationship("PageScan", back_populates="violations")
    patches = relationship("CodePatch", back_populates="violation", cascade="all, delete-orphan")


class CodePatch(Base):
    __tablename__ = "code_patches"

    id = Column(Integer, primary_key=True, index=True)
    violation_id = Column(Integer, ForeignKey("violations.id", ondelete="CASCADE"), nullable=False)
    patch_type = Column(String(32), nullable=False)  # html, css, js
    target_selector = Column(Text, nullable=False)
    original_code = Column(Text, nullable=False)
    suggested_code = Column(Text, nullable=False)
    explanation = Column(Text, nullable=True)
    rag_references = Column(JSON, default=list)
    approval_status = Column(String(32), default="pending")  # pending, approved, rejected
    validation_passed = Column(Integer, default=0)  # 0 = not tested / failed, 1 = passed
    created_at = Column(DateTime(timezone=True), default=utcnow)

    violation = relationship("Violation", back_populates="patches")
