from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, HttpUrl


class ScanCreate(BaseModel):
    url: HttpUrl
    max_pages: int = 5
    run_lighthouse: bool = True


class CodePatchOut(BaseModel):
    id: int
    violation_id: int
    patch_type: str
    target_selector: str
    original_code: str
    suggested_code: str
    explanation: Optional[str] = None
    rag_references: list[Any] = []
    approval_status: str
    validation_passed: int

    model_config = {"from_attributes": True}


class PatchApprovalUpdate(BaseModel):
    approval_status: str  # approved | rejected | pending
    suggested_code: Optional[str] = None


class ViolationOut(BaseModel):
    id: int
    page_id: int
    rule_id: str
    impact: str
    wcag_tags: list[str] = []
    description: str
    help_text: Optional[str] = None
    help_url: Optional[str] = None
    target_selector: str
    html_snippet: Optional[str] = None
    status: str
    patches: list[CodePatchOut] = []

    model_config = {"from_attributes": True}


class PageScanOut(BaseModel):
    id: int
    scan_id: int
    url: str
    title: Optional[str] = None
    before_screenshot_path: Optional[str] = None
    after_screenshot_path: Optional[str] = None
    lighthouse_score_before: Optional[float] = None
    lighthouse_score_after: Optional[float] = None
    violations: list[ViolationOut] = []

    model_config = {"from_attributes": True}


class ScanOut(BaseModel):
    id: int
    url: str
    status: str
    max_pages: int
    total_pages: int
    total_violations: int
    fixed_violations: int
    accessibility_score_before: Optional[float] = None
    accessibility_score_after: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ScanDetailOut(ScanOut):
    pages: list[PageScanOut] = []
