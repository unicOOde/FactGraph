from .mention_schema import Mention

# Fields that must never reach GLiNER — enforced by VAL-022 and related rules.
_FORBIDDEN_FIELDS = frozenset({
    "emp_id", "sender_emp_id", "recipient_emp_id", "raised_by_emp_id",
    "business_representative_employee", "management_representative_employee",
    "employee_id", "customer_id", "product_id", "client_id", "chat_id",
    "email_id", "sales_record_id", "id",
    "DOJ",                  # VAL-006 — synthetic constant date
    "signature",            # VAL-009 — wrong-employee identity mismatch
    "issues.created_at",    # VAL-012 — constant generation artifact
})

# Fields that require low-linkage-confidence warning (non-terminal, DQR-003)
_LOW_CONFIDENCE_LINK_FIELDS = frozenset({"content"})  # SRC-012 resume content


def validate_mention(
    mention: Mention,
    threshold: float,
    review_margin: float,
) -> str:
    """
    Validate a mention and route it to one of three buckets.

    Returns:
        "accepted"  — confidence ≥ threshold + review_margin, field is allowed
        "review"    — confidence in [threshold, threshold + review_margin)
        "rejected"  — confidence < threshold, or field is forbidden
    """
    # Hard reject: forbidden field reached GLiNER (should not happen if routing
    # is correct, but guard here as per VAL-022)
    if mention.field in _FORBIDDEN_FIELDS:
        return "rejected"

    c = mention.confidence
    if c < threshold:
        return "rejected"
    if c < threshold + review_margin:
        return "review"
    return "accepted"
