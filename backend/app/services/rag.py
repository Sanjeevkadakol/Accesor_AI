from pathlib import Path
from typing import Any

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from app.config import settings

WCAG_KNOWLEDGE_BASE: list[dict[str, str]] = [
    {
        "rule_id": "image-alt",
        "wcag": "WCAG 2.2 SC 1.1.1 Non-text Content (Level A)",
        "content": (
            "All <img> elements must have an alt attribute. Meaningful images need concise, "
            "descriptive alt text; decorative images should use alt=\"\". "
            "Example: <img src=\"chart.png\" alt=\"2025 quarterly revenue bar chart\">"
        ),
    },
    {
        "rule_id": "color-contrast",
        "wcag": "WCAG 2.2 SC 1.4.3 Contrast (Minimum) (Level AA)",
        "content": (
            "Normal text must have a contrast ratio of at least 4.5:1 against its background; "
            "large text (18pt+ or 14pt+ bold) requires at least 3:1. "
            "Example CSS fix: color: #111827; background-color: #ffffff;"
        ),
    },
    {
        "rule_id": "label",
        "wcag": "WCAG 2.2 SC 1.3.1 Info and Relationships / SC 4.1.2 Name, Role, Value (Level A)",
        "content": (
            "Every form input (<input>, <select>, <textarea>) must have a programmatically associated "
            "<label for=\"id\">, aria-label, or aria-labelledby. "
            "Example: <label for=\"email\">Email</label><input id=\"email\" type=\"email\">"
        ),
    },
    {
        "rule_id": "button-name",
        "wcag": "WCAG 2.2 SC 4.1.2 Name, Role, Value (Level A)",
        "content": (
            "Buttons must have discernible text via inner text, aria-label, or aria-labelledby. "
            "Icon-only buttons should include aria-label=\"Close\" or a visually-hidden <span>."
        ),
    },
    {
        "rule_id": "link-name",
        "wcag": "WCAG 2.2 SC 2.4.4 Link Purpose (In Context) (Level A)",
        "content": (
            "Links must have discernible text describing their destination. Avoid generic text or empty "
            "icon links; add descriptive text or aria-label=\"Read more about accessibility\"."
        ),
    },
    {
        "rule_id": "html-has-lang",
        "wcag": "WCAG 2.2 SC 3.1.1 Language of Page (Level A)",
        "content": (
            "The root <html> element must have a valid lang attribute so screen readers use the right "
            "pronunciation rules. Example: <html lang=\"en\">"
        ),
    },
    {
        "rule_id": "document-title",
        "wcag": "WCAG 2.2 SC 2.4.2 Page Titled (Level A)",
        "content": (
            "Every HTML document must have a non-empty <title> inside <head> that describes the page topic or purpose."
        ),
    },
    {
        "rule_id": "heading-order",
        "wcag": "WCAG 2.2 SC 1.3.1 Info and Relationships (Level A)",
        "content": (
            "Heading levels should increment sequentially (h1 -> h2 -> h3) without skipping levels, "
            "and each page should have one primary <h1>."
        ),
    },
    {
        "rule_id": "landmark-one-main",
        "wcag": "WCAG 2.2 SC 1.3.1 Info and Relationships / Bypass Blocks (Level A)",
        "content": (
            "Pages should have one <main> landmark wrapping the primary content so keyboard and screen reader "
            "users can jump directly to it."
        ),
    },
    {
        "rule_id": "focus-visible",
        "wcag": "WCAG 2.2 SC 2.4.7 Focus Visible / SC 2.4.11 Focus Not Obscured (Level AA)",
        "content": (
            "Interactive elements must have a visible keyboard focus indicator. Never use outline: none without "
            "a clear replacement such as :focus-visible { outline: 2px solid #2563eb; outline-offset: 2px; }."
        ),
    },
    {
        "rule_id": "target-size",
        "wcag": "WCAG 2.2 SC 2.5.8 Target Size (Minimum) (Level AA)",
        "content": (
            "Pointer targets should be at least 24x24 CSS pixels (or have sufficient spacing) so users with "
            "motor impairments can activate controls accurately."
        ),
    },
]

_vector_store: FAISS | None = None


def _get_vector_store() -> FAISS:
    global _vector_store
    if _vector_store is not None:
        return _vector_store

    index_dir = Path(settings.data_path) / "faiss_wcag_index"
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    if index_dir.exists():
        _vector_store = FAISS.load_local(
            str(index_dir), embeddings, allow_dangerous_deserialization=True
        )
        return _vector_store

    docs = [
        Document(
            page_content=f"Rule: {item['rule_id']}\nGuideline: {item['wcag']}\n{item['content']}",
            metadata={"rule_id": item["rule_id"], "wcag": item["wcag"]},
        )
        for item in WCAG_KNOWLEDGE_BASE
    ]
    _vector_store = FAISS.from_documents(docs, embeddings)
    _vector_store.save_local(str(index_dir))
    return _vector_store


def retrieve_wcag_context(rule_id: str, description: str, k: int = 2) -> list[dict[str, Any]]:
    """Retrieve relevant WCAG 2.2 guidelines using rule_id match + FAISS semantic search."""
    try:
        store = _get_vector_store()
        query = f"{rule_id}: {description}"
        docs = store.similarity_search(query, k=k)
        return [
            {
                "rule_id": d.metadata.get("rule_id", rule_id),
                "wcag": d.metadata.get("wcag", "WCAG 2.2"),
                "content": d.page_content,
            }
            for d in docs
        ]
    except Exception:
        # Lightweight fallback if embeddings model is offline
        matched = [item for item in WCAG_KNOWLEDGE_BASE if item["rule_id"] == rule_id]
        return matched[:k] if matched else WCAG_KNOWLEDGE_BASE[:1]
