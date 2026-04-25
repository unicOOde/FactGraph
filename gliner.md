Extraction strategy for your dataset
1. Build canonical anchors first

Load these as trusted canonical nodes:

canonical_entities:
  Employee:
    source: SRC-011
    primary_key: emp_id

  Customer:
    source: SRC-004
    primary_key: customer_id

  Product:
    source: SRC-005
    primary_key: product_id

  Client:
    source: SRC-001
    primary_key: client_id

  Vendor:
    source: SRC-002
    primary_key: vendor_id_surrogate

Important: for vendors, do not use client_id as a global ID. Create:

vendor_id = "vendor:" + client_id

Because your analysis already detected a namespace collision between clients.json and vendors.json.

2. Build deterministic relationships before GLiNER

These should be generated without NER:

deterministic_edges:
  - CLIENT_MANAGED_BY_EMPLOYEE
  - VENDOR_MANAGED_BY_EMPLOYEE
  - CUSTOMER_PURCHASED_PRODUCT
  - SALE_INVOLVES_PRODUCT
  - SALE_BY_CUSTOMER
  - EMPLOYEE_RAISED_TICKET
  - EMPLOYEE_RESOLVED_TICKET
  - EMPLOYEE_SENT_EMAIL
  - EMPLOYEE_RECEIVED_EMAIL
  - EMPLOYEE_REPORTS_TO_EMPLOYEE
  - SUPPORT_CHAT_ABOUT_PRODUCT
  - EMPLOYEE_HANDLED_SUPPORT_CHAT

This gives you a reliable graph backbone before any model touches the data.

3. Use GLiNER only on these fields first

Start with the highest-value unstructured fields:

Source	Field	Why GLiNER is useful
SRC-007 support chats	text	Extract issues, complaints, resolutions, sentiment signals
SRC-014 IT tickets	Issue, Resolution	Extract systems, errors, root causes, actions
SRC-009 emails	subject, body	Extract projects, decisions, risks, deadlines
SRC-003 conversations	text	Extract topics, actions, blockers
SRC-010 posts	Title, Post	Extract knowledge topics, projects, tools
SRC-012 resumes	content	Extract skills, roles, employers, certifications
SRC-017 policies	PDF text sections	Extract obligations, scope, definitions, controlled assets

Do not start with GitHub source code extraction. That is a separate parser problem. Use AST/language-specific parsing for symbols first, GLiNER only for issue descriptions and README-like prose.

4. Create domain-specific GLiNER label packs

Do not use one giant label list. GLiNER accepts custom labels, and the examples show labels being passed directly into predict_entities; the docs also note that labels should generally be lower case or title case.

Use small domain packs.

Support chat label pack
support_chat_labels:
  - customer problem
  - product defect
  - product feature
  - order issue
  - delivery issue
  - refund request
  - warranty issue
  - customer sentiment
  - resolution action
  - unresolved issue
  - escalation reason
IT ticket label pack
it_ticket_labels:
  - software system
  - hardware asset
  - technical issue
  - error message
  - root cause
  - resolution action
  - access problem
  - performance problem
  - security issue
  - affected service
Email/conversation label pack
communication_labels:
  - project
  - decision
  - action item
  - deadline
  - risk
  - blocker
  - stakeholder
  - business process
  - system
  - customer
  - product
Resume label pack
resume_labels:
  - skill
  - job title
  - employer
  - education
  - certification
  - project experience
  - programming language
  - tool
  - domain expertise
Policy label pack
policy_labels:
  - policy section
  - obligation
  - responsible role
  - regulated data
  - security control
  - exception
  - definition
  - scope statement
  - compliance requirement
  - retention requirement

This is the schema-driven part.

5. Define the output schema before extraction

Every GLiNER result should become a mention, not immediately a canonical entity.

{
  "mention_id": "uuid",
  "pipeline_stage": "02_entity_extraction",
  "source_id": "SRC-014",
  "file_path": "Dataset/IT_Service_Management/it_tickets.json",
  "record_id": "ticket:12345",
  "field": "Issue",
  "label": "technical issue",
  "text": "VPN connection fails after password reset",
  "normalized_text": "vpn connection failure after password reset",
  "char_start": 38,
  "char_end": 81,
  "confidence": 0.83,
  "extraction_method": "gliner",
  "model": "knowledgator/gliner-multitask-large-v0.5",
  "label_pack": "it_ticket_labels:v0.1",
  "canonical_entity_id": null,
  "requires_review": false
}

Then resolve mentions into canonical entities later.

This avoids corrupting the graph with premature entity creation.

6. Add validation rules immediately

Example:

validation_rules:
  employee_id:
    pattern: "^emp_[0-9]{4}$"
    canonical_source: SRC-011

  product_id:
    pattern: "^[A-Z0-9]{10}$"
    canonical_source: SRC-005

  customer_id:
    pattern: "^[A-Z]{5}$"
    exceptions:
      - ADDED

  forbidden_sources:
    - field: emails.signature
      reason: signature identity mismatch detected

  excluded_fields:
    - source_id: SRC-011
      field: DOJ
      reason: synthetic constant, unusable for temporal analysis

This prevents known data-quality issues from leaking into the memory layer.

7. Build a small pilot gold sample

Before extracting everything, manually create a small validation set:

20 support chats
20 IT tickets
20 emails
20 conversations
10 resumes
10 policy sections

For each, annotate expected entities and relationships. Then run GLiNER and measure:

evaluation_targets:
  entity_precision_min: 0.85
  entity_recall_min: 0.70
  critical_id_precision_min: 0.98
  relation_precision_min: 0.80

Do not fine-tune yet. First measure whether label design and routing are good enough. GLiNER’s value is flexible label-driven extraction; the multitask paper also emphasizes efficient structured information extraction and relation extraction compared with costly generative LLM approaches.