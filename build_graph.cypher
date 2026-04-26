// =============================================================================
// build_graph.cypher
// Knowledge graph of the factgraph repo itself (its design, its pipeline,
// its contracts) — generated from README.md, CLAUDE.md, and all 10 contract
// files in Pipeline/02_extraction_contracts/.
//
// Idempotent: uses MERGE throughout. Safe to re-run.
//
// Generated: 2026-04-26
// =============================================================================

// -----------------------------------------------------------------------------
// SANITY-CHECK COUNTS
// -----------------------------------------------------------------------------
// pipeline_stages       : 5
// sources               : 17
// entity_types          : 21
// relationship_types    : 25
// label_packs           : 5
// gliner_labels         : 40   (per-pack, name+pack composite)
// dqrs                  : 13
// validation_rules      : 25
// contract_files        : 10
// chunking_strategies   : 4
// confidence_tiers      : 4
// extraction_methods    : 5
// global_join_keys      : 19
// source_fields         : 23   (only GLiNER-routed + DQR-excluded fields)
// modules               : 10
// scripts               : 2
// external_tools        : 8
// output_artifacts      : 17
// documents             : 4
// -----------------------------------------------------------------------------

:param key_counts => {pipeline_stages:5, sources:17, entity_types:21, relationship_types:25, label_packs:5, gliner_labels:40, dqrs:13, validation_rules:25, contract_files:10, chunking_strategies:4, confidence_tiers:4, extraction_methods:5, global_join_keys:19, source_fields:23, modules:10, scripts:2, external_tools:8, output_artifacts:17, documents:4};

// -----------------------------------------------------------------------------
// CONSTRAINTS (idempotent)
// -----------------------------------------------------------------------------

CREATE CONSTRAINT pipeline_stage_id IF NOT EXISTS FOR (n:PipelineStage)    REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT source_id         IF NOT EXISTS FOR (n:Source)           REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT source_field_id   IF NOT EXISTS FOR (n:SourceField)      REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT entity_type_name  IF NOT EXISTS FOR (n:EntityType)       REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT rel_type_name     IF NOT EXISTS FOR (n:RelationshipType) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT label_pack_name   IF NOT EXISTS FOR (n:LabelPack)        REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT gliner_label_id   IF NOT EXISTS FOR (n:GlinerLabel)      REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT dqr_id            IF NOT EXISTS FOR (n:DQR)              REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT val_id            IF NOT EXISTS FOR (n:ValidationRule)   REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT contract_path     IF NOT EXISTS FOR (n:ContractFile)     REQUIRE n.path IS UNIQUE;
CREATE CONSTRAINT chunk_code        IF NOT EXISTS FOR (n:ChunkingStrategy) REQUIRE n.code IS UNIQUE;
CREATE CONSTRAINT conf_tier_name    IF NOT EXISTS FOR (n:ConfidenceTier)   REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT extr_method_name  IF NOT EXISTS FOR (n:ExtractionMethod) REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT module_path       IF NOT EXISTS FOR (n:Module)           REQUIRE n.path IS UNIQUE;
CREATE CONSTRAINT script_path       IF NOT EXISTS FOR (n:Script)           REQUIRE n.path IS UNIQUE;
CREATE CONSTRAINT external_tool_name IF NOT EXISTS FOR (n:ExternalTool)    REQUIRE n.name IS UNIQUE;
CREATE CONSTRAINT artifact_path     IF NOT EXISTS FOR (n:OutputArtifact)   REQUIRE n.path IS UNIQUE;
CREATE CONSTRAINT document_path     IF NOT EXISTS FOR (n:Document)         REQUIRE n.path IS UNIQUE;
CREATE CONSTRAINT gj_id             IF NOT EXISTS FOR (n:GlobalJoinKey)    REQUIRE n.id IS UNIQUE;

// -----------------------------------------------------------------------------
// SMALL ENUMS
// -----------------------------------------------------------------------------

UNWIND ['deterministic','gliner_ner','gliner_relation','parser_only','excluded'] AS m
MERGE (:ExtractionMethod {name: m});

UNWIND ['certain','high','medium','low'] AS t
MERGE (:ConfidenceTier {name: t});

UNWIND [
  {code:'SW512-50',     description:'sentence window ~512 tokens, 50-token overlap', max_chars:2500, overlap_chars:250},
  {code:'MH-SW512-50',  description:'markdown-header split first, then SW512-50',     max_chars:2500, overlap_chars:250},
  {code:'RS',           description:'resume section boundary split',                  max_chars:2500, overlap_chars:200},
  {code:'FB512',        description:'function boundary split, fallback 512 tokens',   max_chars:2500, overlap_chars:250}
] AS c
MERGE (cs:ChunkingStrategy {code: c.code})
  SET cs.description=c.description, cs.max_chars=c.max_chars, cs.overlap_chars=c.overlap_chars;

// -----------------------------------------------------------------------------
// PIPELINE STAGES (5)  with NEXT chain
// -----------------------------------------------------------------------------

UNWIND [
  {id:'01', name:'source_analysis',           path:'Pipeline/01_source_analysis/',           status:'complete'},
  {id:'02', name:'extraction_contracts',      path:'Pipeline/02_extraction_contracts/',      status:'complete'},
  {id:'03', name:'gliner_pilot_extraction',   path:'Pipeline/03_gliner_pilot_extraction/',   status:'complete'},
  {id:'04', name:'pioneer_training_package',  path:'Pipeline/04_pioneer_training_package/',  status:'complete'},
  {id:'05', name:'entity_resolution',         path:'Pipeline/05_entity_resolution/',         status:'complete'}
] AS s
MERGE (p:PipelineStage {id: s.id})
  SET p.name=s.name, p.path=s.path, p.status=s.status;

MATCH (a:PipelineStage), (b:PipelineStage)
WHERE a.id IN ['01','02','03','04'] AND toInteger(b.id) = toInteger(a.id) + 1
MERGE (a)-[:NEXT]->(b);

// -----------------------------------------------------------------------------
// SOURCES (17)
// -----------------------------------------------------------------------------

UNWIND [
  {id:'SRC-001', file_path:'Dataset/Business_and_Management/clients.json',                                    format:'json', record_id_field:'client_id',         domain:'Business_and_Management'},
  {id:'SRC-002', file_path:'Dataset/Business_and_Management/vendors.json',                                    format:'json', record_id_field:'client_id',         domain:'Business_and_Management'},
  {id:'SRC-003', file_path:'Dataset/Collaboration_tools/conversations.json',                                  format:'json', record_id_field:'conversation_id',   domain:'Collaboration_tools'},
  {id:'SRC-004', file_path:'Dataset/Customer_Relation_Management/customers.json',                             format:'json', record_id_field:'customer_id',       domain:'Customer_Relation_Management'},
  {id:'SRC-005', file_path:'Dataset/Customer_Relation_Management/products.json',                              format:'json', record_id_field:'product_id',        domain:'Customer_Relation_Management'},
  {id:'SRC-006', file_path:'Dataset/Customer_Relation_Management/sales.json',                                 format:'json', record_id_field:'sales_record_id',   domain:'Customer_Relation_Management'},
  {id:'SRC-007', file_path:'Dataset/Customer_Relation_Management/Customer Support/customer_support_chats.json', format:'json', record_id_field:'chat_id',         domain:'Customer_Relation_Management'},
  {id:'SRC-008', file_path:'Dataset/Customer_Relation_Management/Product Sentiment/product_sentiment.json',   format:'json', record_id_field:'product_id+customer_id', domain:'Customer_Relation_Management'},
  {id:'SRC-009', file_path:'Dataset/Enterprise_Mail_System/emails.json',                                      format:'json', record_id_field:'email_id',          domain:'Enterprise_Mail_System'},
  {id:'SRC-010', file_path:'Dataset/Enterprise_Social_Platform/posts.json',                                   format:'json', record_id_field:'surrogate_sha256',  domain:'Enterprise_Social_Platform'},
  {id:'SRC-011', file_path:'Dataset/Human_Resource_Management/Employees/employees.json',                      format:'json', record_id_field:'emp_id',            domain:'Human_Resource_Management'},
  {id:'SRC-012', file_path:'Dataset/Human_Resource_Management/Resume/resume_information.csv',                 format:'csv',  record_id_field:'resume_id',         domain:'Human_Resource_Management'},
  {id:'SRC-013', file_path:'Dataset/Inazuma_overflow/overflow.json',                                          format:'json', record_id_field:'so_id',             domain:'Inazuma_overflow'},
  {id:'SRC-014', file_path:'Dataset/IT_Service_Management/it_tickets.json',                                   format:'json', record_id_field:'id',                domain:'IT_Service_Management'},
  {id:'SRC-015', file_path:'Dataset/Workspace/GitHub/GitHub.json',                                            format:'json', record_id_field:'hash_md5',          domain:'Workspace/GitHub'},
  {id:'SRC-016', file_path:'Dataset/Customer_Relation_Management/Customer_orders/invoice_*.pdf',              format:'pdf',  record_id_field:'customer_id_from_header', domain:'Customer_Relation_Management/Customer_orders'},
  {id:'SRC-017', file_path:'Dataset/Policy_Documents/*.pdf',                                                  format:'pdf',  record_id_field:'policy_id',         domain:'Policy_Documents'}
] AS s
MERGE (n:Source {id: s.id})
  SET n.file_path=s.file_path, n.format=s.format, n.record_id_field=s.record_id_field, n.domain=s.domain;

// -----------------------------------------------------------------------------
// DQRs (13)
// -----------------------------------------------------------------------------

UNWIND [
  {id:'DQR-001', severity:'high',   description:"DOJ in employees.json is '03-01-2012' for all sampled records — synthetic artifact"},
  {id:'DQR-002', severity:'high',   description:'review_content in product_sentiment.json is identical across customers per product'},
  {id:'DQR-003', severity:'high',   description:'emp_id in resume_information.csv does not match resume owner'},
  {id:'DQR-004', severity:'medium', description:'signature in emails.json references a different employee than sender'},
  {id:'DQR-005', severity:'medium', description:"customer_id='ADDED' in customers.json is anomalous"},
  {id:'DQR-006', severity:'medium', description:"customers.json paths reference non-existent 'Financial System/Customer_orders/'"},
  {id:'DQR-007', severity:'medium', description:'vendors.json uses CLNT-XXXX IDs — collides with clients namespace'},
  {id:'DQR-008', severity:'low',    description:"GitHub.json issues.created_at is '2025-05-08' for all records"},
  {id:'DQR-009', severity:'low',    description:'Policy PDFs contain unfilled template placeholders'},
  {id:'DQR-010', severity:'medium', description:'CRM price fields are ₹-prefixed strings with commas'},
  {id:'DQR-011', severity:'medium', description:'posts.json has no post_id and no timestamp'},
  {id:'DQR-012', severity:'low',    description:'invoice_*.pdf lacks invoice number, date, total, tax, payment terms'},
  {id:'DQR-013', severity:'low',    description:'IT ticket id is non-sequential integer-as-string — unreliable PK'}
] AS d
MERGE (n:DQR {id: d.id}) SET n.severity=d.severity, n.description=d.description;

// DQR → Source AFFECTS edges
UNWIND [
  ['DQR-001','SRC-011'],['DQR-002','SRC-008'],['DQR-003','SRC-012'],['DQR-004','SRC-009'],
  ['DQR-005','SRC-004'],['DQR-005','SRC-016'],['DQR-006','SRC-004'],['DQR-007','SRC-002'],
  ['DQR-008','SRC-015'],['DQR-009','SRC-017'],['DQR-010','SRC-005'],['DQR-010','SRC-006'],
  ['DQR-010','SRC-007'],['DQR-011','SRC-010'],['DQR-012','SRC-016'],['DQR-013','SRC-014']
] AS pair
MATCH (d:DQR {id: pair[0]}), (s:Source {id: pair[1]})
MERGE (d)-[:AFFECTS]->(s);

// -----------------------------------------------------------------------------
// VALIDATION RULES (25)  with ENCODED_AS edges from DQR
// -----------------------------------------------------------------------------

UNWIND [
  {id:'VAL-001', name:'emp_id_format_check',                 dqr_ref:null,        action:'drop',           severity:null},
  {id:'VAL-002', name:'customer_id_format_check',            dqr_ref:'DQR-005',   action:'quarantine',     severity:null},
  {id:'VAL-003', name:'product_id_format_check',             dqr_ref:null,        action:'drop',           severity:null},
  {id:'VAL-004', name:'uuid_format_check',                   dqr_ref:null,        action:'drop',           severity:null},
  {id:'VAL-005', name:'vendor_id_format_check',              dqr_ref:'DQR-007',   action:'quarantine',     severity:null},
  {id:'VAL-006', name:'doj_synthetic_constant_exclusion',    dqr_ref:'DQR-001',   action:'attribute_drop', severity:'high'},
  {id:'VAL-007', name:'review_content_dedup_enforcement',    dqr_ref:'DQR-002',   action:'dedup',          severity:'high'},
  {id:'VAL-008', name:'resume_emp_id_linkage_flag',          dqr_ref:'DQR-003',   action:'flag',           severity:'high'},
  {id:'VAL-009', name:'email_signature_identity_block',      dqr_ref:'DQR-004',   action:'attribute_drop', severity:'medium'},
  {id:'VAL-010', name:'customers_broken_path_correction',    dqr_ref:'DQR-006',   action:'flag',           severity:'medium'},
  {id:'VAL-011', name:'vendor_client_id_namespace_collision',dqr_ref:'DQR-007',   action:'raise_error',    severity:'medium'},
  {id:'VAL-012', name:'github_issue_created_at_exclusion',   dqr_ref:'DQR-008',   action:'attribute_drop', severity:'low'},
  {id:'VAL-013', name:'policy_placeholder_exclusion',        dqr_ref:'DQR-009',   action:'flag',           severity:'low'},
  {id:'VAL-014', name:'price_field_format_enforcement',      dqr_ref:'DQR-010',   action:'flag',           severity:'medium'},
  {id:'VAL-015', name:'post_surrogate_key_required',         dqr_ref:'DQR-011',   action:'raise_error',    severity:'medium'},
  {id:'VAL-016', name:'invoice_incomplete_structure_flag',   dqr_ref:'DQR-012',   action:'flag',           severity:'low'},
  {id:'VAL-017', name:'it_ticket_id_surrogate_required',     dqr_ref:'DQR-013',   action:'raise_error',    severity:'low'},
  {id:'VAL-018', name:'no_self_loop_org_hierarchy',          dqr_ref:null,        action:'drop',           severity:null},
  {id:'VAL-019', name:'gliner_confidence_threshold_enforcement',dqr_ref:null,     action:'drop',           severity:null},
  {id:'VAL-020', name:'so_owner_user_id_not_as_fk',          dqr_ref:null,        action:'raise_error',    severity:null},
  {id:'VAL-021', name:'pdf_table_product_id_validation',     dqr_ref:null,        action:'flag',           severity:null},
  {id:'VAL-022', name:'gliner_id_field_protection',          dqr_ref:null,        action:'raise_error',    severity:null},
  {id:'VAL-023', name:'invoice_added_customer_quarantine',   dqr_ref:'DQR-005',   action:'quarantine',     severity:null},
  {id:'VAL-024', name:'github_issue_single_object_schema',   dqr_ref:null,        action:'flag',           severity:null},
  {id:'VAL-025', name:'resume_content_two_stage_parse_required',dqr_ref:null,     action:'raise_error',    severity:null}
] AS v
MERGE (n:ValidationRule {id: v.id}) SET n.name=v.name, n.action=v.action, n.severity=v.severity;

MATCH (v:ValidationRule)
WHERE v.id IN ['VAL-002','VAL-005','VAL-006','VAL-007','VAL-008','VAL-009','VAL-010','VAL-011','VAL-012','VAL-013','VAL-014','VAL-015','VAL-016','VAL-017','VAL-023']
WITH v
MATCH (v)
UNWIND [['VAL-002','DQR-005'],['VAL-005','DQR-007'],['VAL-006','DQR-001'],['VAL-007','DQR-002'],['VAL-008','DQR-003'],['VAL-009','DQR-004'],['VAL-010','DQR-006'],['VAL-011','DQR-007'],['VAL-012','DQR-008'],['VAL-013','DQR-009'],['VAL-014','DQR-010'],['VAL-015','DQR-011'],['VAL-016','DQR-012'],['VAL-017','DQR-013'],['VAL-023','DQR-005']] AS pair
WITH pair WHERE pair[0] IS NOT NULL
MATCH (vr:ValidationRule {id: pair[0]}), (d:DQR {id: pair[1]})
MERGE (d)-[:ENCODED_AS]->(vr);

// -----------------------------------------------------------------------------
// CONTRACT FILES (10)  with BELONGS_TO Stage 02 + BUNDLED_IN Stage 04
// -----------------------------------------------------------------------------

UNWIND [
  {path:'Pipeline/02_extraction_contracts/ontology.yaml',                purpose:'21 entity types with attributes, FKs, GLiNER eligibility per field'},
  {path:'Pipeline/02_extraction_contracts/source_routing.yaml',          purpose:'Per-(source,field) dispatch table'},
  {path:'Pipeline/02_extraction_contracts/gliner_label_packs.yaml',      purpose:'5 versioned label packs with confidence thresholds'},
  {path:'Pipeline/02_extraction_contracts/gliner_runtime_config.yaml',   purpose:'GLiNER model name, device, chunking, output paths'},
  {path:'Pipeline/02_extraction_contracts/relationship_contract.yaml',   purpose:'Relationship types with extraction rules and graph_write spec'},
  {path:'Pipeline/02_extraction_contracts/mention_schema.json',          purpose:'Runtime narrow GLiNER mention shape'},
  {path:'Pipeline/02_extraction_contracts/provenance_schema.json',       purpose:'Full mention provenance JSON Schema'},
  {path:'Pipeline/02_extraction_contracts/validation_rules.yaml',        purpose:'25 rules encoding all DQR constraints'},
  {path:'Pipeline/02_extraction_contracts/pilot_gold_sample_template.jsonl', purpose:'19 annotation task templates'},
  {path:'Pipeline/02_extraction_contracts/gliner_pilot_manifest.jsonl',  purpose:'49 pilot extraction records across 12 sources'}
] AS f
MERGE (n:ContractFile {path: f.path}) SET n.purpose=f.purpose;

MATCH (cf:ContractFile), (ps:PipelineStage {id:'02'})
MERGE (cf)-[:BELONGS_TO]->(ps);

// 6 of the contract files are also bundled into Stage 04
MATCH (cf:ContractFile), (ps:PipelineStage {id:'04'})
WHERE cf.path IN [
  'Pipeline/02_extraction_contracts/ontology.yaml',
  'Pipeline/02_extraction_contracts/source_routing.yaml',
  'Pipeline/02_extraction_contracts/gliner_label_packs.yaml',
  'Pipeline/02_extraction_contracts/relationship_contract.yaml',
  'Pipeline/02_extraction_contracts/mention_schema.json',
  'Pipeline/02_extraction_contracts/validation_rules.yaml'
]
MERGE (cf)-[:BUNDLED_IN]->(ps);

// -----------------------------------------------------------------------------
// ENTITY TYPES (21)  with ANCHORED_IN + DEFINED_IN
// -----------------------------------------------------------------------------

UNWIND [
  {name:'Employee',          anchor_source:'SRC-011', extraction_method:'structured_read', canonical_id_field:'emp_id',         canonical_id_format:'emp_XXXX'},
  {name:'Customer',          anchor_source:'SRC-004', extraction_method:'structured_read', canonical_id_field:'customer_id',    canonical_id_format:'5-char Northwind code'},
  {name:'Product',           anchor_source:'SRC-005', extraction_method:'mixed',           canonical_id_field:'product_id',     canonical_id_format:'Amazon ASIN'},
  {name:'Client',            anchor_source:'SRC-001', extraction_method:'structured_read', canonical_id_field:'client_id',      canonical_id_format:'UUID v4'},
  {name:'Vendor',            anchor_source:'SRC-002', extraction_method:'structured_read', canonical_id_field:'vendor_id',      canonical_id_format:'CLNT-XXXX'},
  {name:'Email',             anchor_source:'SRC-009', extraction_method:'mixed',           canonical_id_field:'email_id',       canonical_id_format:'UUID v4'},
  {name:'EmailThread',       anchor_source:'SRC-009', extraction_method:'derived',         canonical_id_field:'thread_id',      canonical_id_format:'THR_YYYYMMDD_XXXXXX'},
  {name:'Conversation',      anchor_source:'SRC-003', extraction_method:'mixed',           canonical_id_field:'conversation_id',canonical_id_format:'UUID v4'},
  {name:'Post',              anchor_source:'SRC-010', extraction_method:'mixed',           canonical_id_field:'post_id',        canonical_id_format:'sha256 surrogate'},
  {name:'SalesRecord',       anchor_source:'SRC-006', extraction_method:'structured_read', canonical_id_field:'sales_record_id',canonical_id_format:'integer'},
  {name:'SupportChat',       anchor_source:'SRC-007', extraction_method:'mixed',           canonical_id_field:'chat_id',        canonical_id_format:'UUID v4'},
  {name:'ProductReview',     anchor_source:'SRC-008', extraction_method:'mixed',           canonical_id_field:'review_id',      canonical_id_format:'sha256 surrogate'},
  {name:'Resume',            anchor_source:'SRC-012', extraction_method:'mixed',           canonical_id_field:'resume_id',      canonical_id_format:'string'},
  {name:'ITTicket',          anchor_source:'SRC-014', extraction_method:'mixed',           canonical_id_field:'ticket_id',      canonical_id_format:'sha256 surrogate'},
  {name:'StackOverflowPost', anchor_source:'SRC-013', extraction_method:'mixed',           canonical_id_field:'so_id',          canonical_id_format:'integer'},
  {name:'CodeFile',          anchor_source:'SRC-015', extraction_method:'mixed',           canonical_id_field:'code_file_id',   canonical_id_format:'sha256 surrogate'},
  {name:'GitHubIssue',       anchor_source:'SRC-015', extraction_method:'mixed',           canonical_id_field:'issue_id',       canonical_id_format:'UUID v4'},
  {name:'Invoice',           anchor_source:'SRC-016', extraction_method:'pdf_table_parse', canonical_id_field:'invoice_id',     canonical_id_format:'customer_id surrogate'},
  {name:'InvoiceLineItem',   anchor_source:'SRC-016', extraction_method:'pdf_table_parse', canonical_id_field:null,             canonical_id_format:null},
  {name:'Policy',            anchor_source:'SRC-017', extraction_method:'pdf_text_parse',  canonical_id_field:'policy_id',      canonical_id_format:'slugified filename'},
  {name:'PolicySection',     anchor_source:'SRC-017', extraction_method:'pdf_section_split',canonical_id_field:null,            canonical_id_format:null}
] AS e
MERGE (n:EntityType {name: e.name})
  SET n.extraction_method=e.extraction_method, n.canonical_id_field=e.canonical_id_field, n.canonical_id_format=e.canonical_id_format
WITH n, e
MATCH (s:Source {id: e.anchor_source})
MERGE (n)-[:ANCHORED_IN]->(s);

MATCH (e:EntityType), (cf:ContractFile {path:'Pipeline/02_extraction_contracts/ontology.yaml'})
MERGE (e)-[:DEFINED_IN]->(cf);

// -----------------------------------------------------------------------------
// LABEL PACKS (5)  with APPLIES_TO Source
// -----------------------------------------------------------------------------

UNWIND [
  {name:'core_enterprise', version:'1.0.0', confidence_threshold:0.60, description:'General enterprise entities — people, orgs, products, dates'},
  {name:'crm_support',     version:'1.0.0', confidence_threshold:0.60, description:'CRM domain — customers, products, support, sentiment'},
  {name:'technical_it',    version:'1.0.0', confidence_threshold:0.55, description:'IT/engineering domain — software, errors, code symbols'},
  {name:'hr_resume',       version:'1.0.0', confidence_threshold:0.60, description:'HR domain — skills, education, certifications, employers'},
  {name:'policy_doc',      version:'1.0.0', confidence_threshold:0.65, description:'Policy/compliance — regulations, obligations, roles'}
] AS lp
MERGE (n:LabelPack {name: lp.name})
  SET n.version=lp.version, n.confidence_threshold=lp.confidence_threshold, n.description=lp.description;

UNWIND [
  ['core_enterprise','SRC-003'],['core_enterprise','SRC-009'],['core_enterprise','SRC-010'],['core_enterprise','SRC-011'],
  ['crm_support','SRC-005'],['crm_support','SRC-007'],['crm_support','SRC-008'],
  ['technical_it','SRC-013'],['technical_it','SRC-014'],['technical_it','SRC-015'],
  ['hr_resume','SRC-011'],['hr_resume','SRC-012'],
  ['policy_doc','SRC-017']
] AS pair
MATCH (lp:LabelPack {name: pair[0]}), (s:Source {id: pair[1]})
MERGE (lp)-[:APPLIES_TO]->(s);

// -----------------------------------------------------------------------------
// GLINER LABELS (40)  CONTAINS_LABEL + RESOLVES_TO EntityType
// -----------------------------------------------------------------------------

UNWIND [
  // core_enterprise (8)
  {pack:'core_enterprise', label:'PERSON',          action:'link_or_create', resolves:['Employee']},
  {pack:'core_enterprise', label:'ORGANIZATION',    action:'link_or_create', resolves:['Client','Vendor']},
  {pack:'core_enterprise', label:'PRODUCT',         action:'link_or_create', resolves:['Product']},
  {pack:'core_enterprise', label:'DATE',            action:'attribute',      resolves:[]},
  {pack:'core_enterprise', label:'LOCATION',        action:'attribute',      resolves:[]},
  {pack:'core_enterprise', label:'EMAIL_ADDRESS',   action:'link_or_create', resolves:['Employee']},
  {pack:'core_enterprise', label:'DEPARTMENT',      action:'attribute',      resolves:[]},
  {pack:'core_enterprise', label:'MONETARY_AMOUNT', action:'attribute',      resolves:[]},
  // crm_support (9)
  {pack:'crm_support', label:'PERSON',             action:'link_or_create', resolves:['Customer','Employee']},
  {pack:'crm_support', label:'PRODUCT',            action:'link_or_create', resolves:['Product']},
  {pack:'crm_support', label:'PRODUCT_FEATURE',    action:'attribute',      resolves:[]},
  {pack:'crm_support', label:'ISSUE_COMPLAINT',    action:'attribute',      resolves:[]},
  {pack:'crm_support', label:'SENTIMENT_POSITIVE', action:'attribute',      resolves:[]},
  {pack:'crm_support', label:'SENTIMENT_NEGATIVE', action:'attribute',      resolves:[]},
  {pack:'crm_support', label:'ORGANIZATION',       action:'link_or_create', resolves:['Client','Vendor']},
  {pack:'crm_support', label:'MONETARY_AMOUNT',    action:'attribute',      resolves:[]},
  {pack:'crm_support', label:'DATE',               action:'attribute',      resolves:[]},
  // technical_it (9)
  {pack:'technical_it', label:'PERSON',         action:'link_or_create', resolves:['Employee']},
  {pack:'technical_it', label:'SOFTWARE',       action:'create',         resolves:[]},
  {pack:'technical_it', label:'TECHNOLOGY',     action:'create',         resolves:[]},
  {pack:'technical_it', label:'ERROR_CODE',     action:'attribute',      resolves:[]},
  {pack:'technical_it', label:'CODE_SYMBOL',    action:'attribute',      resolves:[]},
  {pack:'technical_it', label:'INFRASTRUCTURE', action:'attribute',      resolves:[]},
  {pack:'technical_it', label:'TODO_FIXME',     action:'attribute',      resolves:[]},
  {pack:'technical_it', label:'DATE',           action:'attribute',      resolves:[]},
  {pack:'technical_it', label:'ORGANIZATION',   action:'link_or_create', resolves:['Client','Vendor']},
  // hr_resume (8)
  {pack:'hr_resume', label:'PERSON',             action:'link_or_create', resolves:['Employee']},
  {pack:'hr_resume', label:'SKILL',              action:'create',         resolves:[]},
  {pack:'hr_resume', label:'EDUCATION',          action:'create',         resolves:[]},
  {pack:'hr_resume', label:'CERTIFICATION',      action:'create',         resolves:[]},
  {pack:'hr_resume', label:'PREVIOUS_EMPLOYER',  action:'link_or_create', resolves:['Client','Vendor']},
  {pack:'hr_resume', label:'JOB_TITLE',          action:'attribute',      resolves:[]},
  {pack:'hr_resume', label:'TECHNOLOGY',         action:'create',         resolves:[]},
  {pack:'hr_resume', label:'DATE',               action:'attribute',      resolves:[]},
  // policy_doc (6)
  {pack:'policy_doc', label:'REGULATION',        action:'create',         resolves:[]},
  {pack:'policy_doc', label:'POLICY_OBLIGATION', action:'attribute',      resolves:[]},
  {pack:'policy_doc', label:'ROLE_OR_POSITION',  action:'link_or_create', resolves:['Employee']},
  {pack:'policy_doc', label:'ORGANIZATION',      action:'link_or_create', resolves:['Client','Vendor']},
  {pack:'policy_doc', label:'DATA_CATEGORY',     action:'create',         resolves:[]},
  {pack:'policy_doc', label:'PLACEHOLDER',       action:'discard',        resolves:[]}
] AS gl
MERGE (n:GlinerLabel {id: gl.pack + ':' + gl.label})
  SET n.label=gl.label, n.pack=gl.pack, n.extraction_action=gl.action
WITH n, gl
MATCH (lp:LabelPack {name: gl.pack})
MERGE (lp)-[:CONTAINS_LABEL]->(n)
WITH n, gl
UNWIND gl.resolves AS et_name
MATCH (et:EntityType {name: et_name})
MERGE (n)-[:RESOLVES_TO]->(et);

// -----------------------------------------------------------------------------
// SOURCE FIELDS (23)  GLiNER-routed + DQR-excluded
// -----------------------------------------------------------------------------

UNWIND [
  // GLiNER-routed (19)
  {sid:'SRC-003', field:'text',               method:'gliner_ner', pack:'core_enterprise', threshold:0.60, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-005', field:'about_product',      method:'gliner_ner', pack:'crm_support',     threshold:0.60, chunk:null,          excluded_reason:null},
  {sid:'SRC-007', field:'text',               method:'gliner_ner', pack:'crm_support',     threshold:0.60, chunk:'MH-SW512-50', excluded_reason:null},
  {sid:'SRC-008', field:'review_title',       method:'gliner_ner', pack:'crm_support',     threshold:0.60, chunk:null,          excluded_reason:null},
  {sid:'SRC-008', field:'review_content',     method:'gliner_ner', pack:'crm_support',     threshold:0.60, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-009', field:'subject',            method:'gliner_ner', pack:'core_enterprise', threshold:0.60, chunk:null,          excluded_reason:null},
  {sid:'SRC-009', field:'body',               method:'gliner_ner', pack:'core_enterprise', threshold:0.60, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-010', field:'Title',              method:'gliner_ner', pack:'core_enterprise', threshold:0.60, chunk:null,          excluded_reason:null},
  {sid:'SRC-010', field:'Post',               method:'gliner_ner', pack:'core_enterprise', threshold:0.60, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-011', field:'description',        method:'gliner_ner', pack:'hr_resume',       threshold:0.60, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-012', field:'content',            method:'gliner_ner', pack:'hr_resume',       threshold:0.60, chunk:'RS',          excluded_reason:null},
  {sid:'SRC-013', field:'Title',              method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:null,          excluded_reason:null},
  {sid:'SRC-013', field:'Body',               method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-014', field:'Issue',              method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-014', field:'Resolution',         method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-015', field:'code',               method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:'FB512',       excluded_reason:null},
  {sid:'SRC-015', field:'issues.title',       method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:null,          excluded_reason:null},
  {sid:'SRC-015', field:'issues.description', method:'gliner_ner', pack:'technical_it',    threshold:0.55, chunk:'SW512-50',    excluded_reason:null},
  {sid:'SRC-017', field:'section_text',       method:'gliner_ner', pack:'policy_doc',      threshold:0.65, chunk:'SW512-50',    excluded_reason:null},
  // Excluded (4)
  {sid:'SRC-008', field:'image_urls',         method:'excluded',   pack:null,              threshold:null, chunk:null,          excluded_reason:'Amazon CDN URLs — not useful for graph'},
  {sid:'SRC-009', field:'signature',          method:'excluded',   pack:null,              threshold:null, chunk:null,          excluded_reason:'DQR-004 — references different employee'},
  {sid:'SRC-011', field:'DOJ',                method:'excluded',   pack:null,              threshold:null, chunk:null,          excluded_reason:"DQR-001 — synthetic constant '03-01-2012'"},
  {sid:'SRC-015', field:'issues.created_at',  method:'excluded',   pack:null,              threshold:null, chunk:null,          excluded_reason:"DQR-008 — constant '2025-05-08' artifact"}
] AS sf
MERGE (n:SourceField {id: sf.sid + ':' + sf.field})
  SET n.field=sf.field, n.confidence_threshold=sf.threshold, n.excluded_reason=sf.excluded_reason
WITH n, sf
MATCH (src:Source {id: sf.sid}), (em:ExtractionMethod {name: sf.method})
MERGE (src)-[:HAS_FIELD]->(n)
MERGE (n)-[:ROUTED_TO]->(em)
WITH n, sf
OPTIONAL MATCH (lp:LabelPack {name: sf.pack})
FOREACH (_ IN CASE WHEN lp IS NULL THEN [] ELSE [1] END |
  MERGE (n)-[:USES_LABEL_PACK]->(lp)
)
WITH n, sf
OPTIONAL MATCH (cs:ChunkingStrategy {code: sf.chunk})
FOREACH (_ IN CASE WHEN cs IS NULL THEN [] ELSE [1] END |
  MERGE (n)-[:USES_CHUNKING]->(cs)
);

// SourceField -> DQR (AFFECTED_BY)  for fields whose exclusion is DQR-driven
UNWIND [
  ['SRC-009:signature',         'DQR-004'],
  ['SRC-011:DOJ',               'DQR-001'],
  ['SRC-015:issues.created_at', 'DQR-008'],
  ['SRC-008:review_content',    'DQR-002'],
  ['SRC-008:review_title',      'DQR-002'],
  ['SRC-012:content',           'DQR-003'],
  ['SRC-017:section_text',      'DQR-009']
] AS pair
MATCH (sf:SourceField {id: pair[0]}), (d:DQR {id: pair[1]})
MERGE (sf)-[:AFFECTED_BY]->(d);

// SourceField -> ValidationRule (VALIDATED_BY)  per source_routing.yaml + validation_rules.yaml
UNWIND [
  ['SRC-009:signature',         'VAL-009'],
  ['SRC-011:DOJ',               'VAL-006'],
  ['SRC-015:issues.created_at', 'VAL-012'],
  ['SRC-008:review_content',    'VAL-007'],
  ['SRC-008:review_title',      'VAL-007'],
  ['SRC-012:content',           'VAL-008'],
  ['SRC-012:content',           'VAL-025'],
  ['SRC-017:section_text',      'VAL-013']
] AS pair
MATCH (sf:SourceField {id: pair[0]}), (vr:ValidationRule {id: pair[1]})
MERGE (sf)-[:VALIDATED_BY]->(vr);

// ValidationRule -> ContractFile (DEFINED_IN)
MATCH (vr:ValidationRule), (cf:ContractFile {path:'Pipeline/02_extraction_contracts/validation_rules.yaml'})
MERGE (vr)-[:DEFINED_IN]->(cf);

// -----------------------------------------------------------------------------
// RELATIONSHIP TYPES (25)  with subject/object/via/source/tier/join
// -----------------------------------------------------------------------------

UNWIND [
  {name:'REPORTS_TO',                 subject:'Employee',          object:'Employee',          via:null,            method:'structured_self',    tier:'certain', sources:['SRC-011'], joins:['GJ-018']},
  {name:'HAS_REPORTEE',               subject:'Employee',          object:'Employee',          via:null,            method:'structured_self',    tier:'certain', sources:['SRC-011'], joins:['GJ-018']},
  {name:'MANAGES_CLIENT',             subject:'Employee',          object:'Client',            via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-001'], joins:['GJ-001']},
  {name:'MANAGES_VENDOR',             subject:'Employee',          object:'Vendor',            via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-002'], joins:['GJ-002']},
  {name:'SENT_EMAIL',                 subject:'Employee',          object:'Email',             via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-009'], joins:['GJ-011']},
  {name:'RECEIVED_EMAIL',             subject:'Employee',          object:'Email',             via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-009'], joins:['GJ-012']},
  {name:'EMAIL_IN_THREAD',            subject:'Email',             object:'EmailThread',       via:null,            method:'structured_derived', tier:'certain', sources:['SRC-009'], joins:[]},
  {name:'SENT_CONVERSATION',          subject:'Employee',          object:'Conversation',      via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-003'], joins:['GJ-003']},
  {name:'RECEIVED_CONVERSATION',      subject:'Employee',          object:'Conversation',      via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-003'], joins:['GJ-004']},
  {name:'AUTHORED_POST',              subject:'Employee',          object:'Post',              via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-010'], joins:['GJ-013']},
  {name:'PURCHASED_PRODUCT',          subject:'Customer',          object:'Product',           via:'SalesRecord',   method:'structured_fk',      tier:'high',    sources:['SRC-006'], joins:['GJ-005','GJ-006']},
  {name:'HAD_SUPPORT_CHAT',           subject:'Customer',          object:'SupportChat',       via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-007'], joins:['GJ-008']},
  {name:'HANDLED_SUPPORT_CHAT',       subject:'Employee',          object:'SupportChat',       via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-007'], joins:['GJ-009']},
  {name:'SUPPORT_CHAT_ABOUT_PRODUCT', subject:'SupportChat',       object:'Product',           via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-007'], joins:['GJ-007']},
  {name:'REVIEWED_PRODUCT',           subject:'Customer',          object:'Product',           via:'ProductReview', method:'structured_fk',      tier:'medium',  sources:['SRC-008'], joins:['GJ-010']},
  {name:'RAISED_TICKET',              subject:'Employee',          object:'ITTicket',          via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-014'], joins:['GJ-015']},
  {name:'RESOLVED_TICKET',            subject:'Employee',          object:'ITTicket',          via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-014'], joins:['GJ-017']},
  {name:'AUTHORED_SO_POST',           subject:'Employee',          object:'StackOverflowPost', via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-013'], joins:['GJ-016']},
  {name:'ANSWER_TO_QUESTION',         subject:'StackOverflowPost', object:'StackOverflowPost', via:null,            method:'structured_self',    tier:'certain', sources:['SRC-013'], joins:[]},
  {name:'AUTHORED_CODE_FILE',         subject:'Employee',          object:'CodeFile',          via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-015'], joins:['GJ-017']},
  {name:'CODE_FILE_HAS_ISSUE',        subject:'CodeFile',          object:'GitHubIssue',       via:null,            method:'structured_fk',      tier:'high',    sources:['SRC-015'], joins:[]},
  {name:'INVOICE_FOR_CUSTOMER',       subject:'Invoice',           object:'Customer',          via:null,            method:'pdf_parse',          tier:'high',    sources:['SRC-016'], joins:['GJ-019']},
  {name:'INVOICE_LINE_CONTAINS_PRODUCT',subject:'InvoiceLineItem', object:'Product',           via:null,            method:'pdf_parse',          tier:'high',    sources:['SRC-016'], joins:[]},
  {name:'HAS_RESUME',                 subject:'Employee',          object:'Resume',            via:null,            method:'structured_fk',      tier:'low',     sources:['SRC-012'], joins:['GJ-014']},
  {name:'POLICY_GOVERNS_ENTITY',      subject:'Policy',            object:'Employee',          via:null,            method:'gliner',             tier:'medium',  sources:['SRC-017'], joins:[]}
] AS r
MERGE (n:RelationshipType {name: r.name})
  SET n.extraction_method=r.method
WITH n, r
MATCH (subj:EntityType {name: r.subject}), (obj:EntityType {name: r.object}), (ct:ConfidenceTier {name: r.tier})
MERGE (n)-[:HAS_SUBJECT]->(subj)
MERGE (n)-[:HAS_OBJECT]->(obj)
MERGE (n)-[:HAS_CONFIDENCE_TIER]->(ct)
WITH n, r
OPTIONAL MATCH (via:EntityType {name: r.via})
FOREACH (_ IN CASE WHEN via IS NULL THEN [] ELSE [1] END |
  MERGE (n)-[:VIA_ENTITY]->(via)
)
WITH n, r
UNWIND r.sources AS sid
MATCH (s:Source {id: sid})
MERGE (n)-[:DERIVED_FROM]->(s);

// RelationshipType -> GlobalJoinKey
UNWIND [
  ['REPORTS_TO','GJ-018'],['HAS_REPORTEE','GJ-018'],['MANAGES_CLIENT','GJ-001'],['MANAGES_VENDOR','GJ-002'],
  ['SENT_EMAIL','GJ-011'],['RECEIVED_EMAIL','GJ-012'],['SENT_CONVERSATION','GJ-003'],['RECEIVED_CONVERSATION','GJ-004'],
  ['AUTHORED_POST','GJ-013'],['PURCHASED_PRODUCT','GJ-005'],['PURCHASED_PRODUCT','GJ-006'],
  ['HAD_SUPPORT_CHAT','GJ-008'],['HANDLED_SUPPORT_CHAT','GJ-009'],['SUPPORT_CHAT_ABOUT_PRODUCT','GJ-007'],
  ['REVIEWED_PRODUCT','GJ-010'],['RAISED_TICKET','GJ-015'],['RESOLVED_TICKET','GJ-017'],
  ['AUTHORED_SO_POST','GJ-016'],['AUTHORED_CODE_FILE','GJ-017'],['INVOICE_FOR_CUSTOMER','GJ-019'],
  ['HAS_RESUME','GJ-014']
] AS pair
MATCH (rt:RelationshipType {name: pair[0]}), (gj:GlobalJoinKey {id: pair[1]})
MERGE (rt)-[:USES_GLOBAL_JOIN]->(gj);

MATCH (rt:RelationshipType), (cf:ContractFile {path:'Pipeline/02_extraction_contracts/relationship_contract.yaml'})
WHERE rt.name <> 'POLICY_GOVERNS_ENTITY'
MERGE (rt)-[:DEFINED_IN]->(cf);

MATCH (rt:RelationshipType {name:'POLICY_GOVERNS_ENTITY'}), (cf:ContractFile {path:'Pipeline/02_extraction_contracts/ontology.yaml'})
MERGE (rt)-[:DEFINED_IN]->(cf);

// -----------------------------------------------------------------------------
// GLOBAL JOIN KEYS (19)  with LEFT_SOURCE / RIGHT_SOURCE
// -----------------------------------------------------------------------------

UNWIND [
  {id:'GJ-001', left_source:'SRC-001', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-002', left_source:'SRC-002', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-003', left_source:'SRC-003', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-004', left_source:'SRC-003', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-005', left_source:'SRC-006', right_source:'SRC-004', confidence:'high'},
  {id:'GJ-006', left_source:'SRC-006', right_source:'SRC-005', confidence:'high'},
  {id:'GJ-007', left_source:'SRC-007', right_source:'SRC-005', confidence:'high'},
  {id:'GJ-008', left_source:'SRC-007', right_source:'SRC-004', confidence:'high'},
  {id:'GJ-009', left_source:'SRC-007', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-010', left_source:'SRC-008', right_source:'SRC-005', confidence:'high'},
  {id:'GJ-011', left_source:'SRC-009', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-012', left_source:'SRC-009', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-013', left_source:'SRC-010', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-014', left_source:'SRC-012', right_source:'SRC-011', confidence:'low'},
  {id:'GJ-015', left_source:'SRC-014', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-016', left_source:'SRC-013', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-017', left_source:'SRC-015', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-018', left_source:'SRC-011', right_source:'SRC-011', confidence:'high'},
  {id:'GJ-019', left_source:'SRC-016', right_source:'SRC-004', confidence:'high'}
] AS gj
MERGE (n:GlobalJoinKey {id: gj.id}) SET n.confidence=gj.confidence
WITH n, gj
MATCH (l:Source {id: gj.left_source}), (r:Source {id: gj.right_source})
MERGE (n)-[:LEFT_SOURCE]->(l)
MERGE (n)-[:RIGHT_SOURCE]->(r);

// -----------------------------------------------------------------------------
// EXTERNAL TOOLS (8)
// -----------------------------------------------------------------------------

UNWIND [
  {name:'GLiNER',                                     kind:'library', notes:'NER inference engine'},
  {name:'knowledgator/gliner-multitask-large-v0.5',   kind:'model',   notes:'Pre-trained GLiNER checkpoint (~500MB)'},
  {name:'Pioneer.ai',                                 kind:'service', notes:'Fine-tuning service consuming Stage 04 package'},
  {name:'Pydantic',                                   kind:'library', notes:'Mention model validation'},
  {name:'PyYAML',                                     kind:'library', notes:'Contract file loader'},
  {name:'tqdm',                                       kind:'library', notes:'Progress bars'},
  {name:'pandas',                                     kind:'library', notes:'Tabular data handling (CSV resumes)'},
  {name:'HuggingFace Hub',                            kind:'service', notes:'Model download cache'}
] AS t
MERGE (n:ExternalTool {name: t.name}) SET n.kind=t.kind, n.notes=t.notes;

// -----------------------------------------------------------------------------
// MODULES (10)  with HAS_MODULE, IMPLEMENTS, IMPORTS, READS, DEPENDS_ON
// -----------------------------------------------------------------------------

UNWIND [
  {path:'src/extraction/run_pilot.py',          stage:'03', package:'src.extraction'},
  {path:'src/extraction/contract_loader.py',    stage:'03', package:'src.extraction'},
  {path:'src/extraction/gliner_runner.py',      stage:'03', package:'src.extraction'},
  {path:'src/extraction/chunking.py',           stage:'03', package:'src.extraction'},
  {path:'src/extraction/mention_schema.py',     stage:'03', package:'src.extraction'},
  {path:'src/extraction/validation.py',         stage:'03', package:'src.extraction'},
  {path:'src/resolution/build_graph.py',        stage:'05', package:'src.resolution'},
  {path:'src/training/build_pioneer_package.py',stage:'04', package:'src.training'},
  {path:'src/utils/io.py',                      stage:null, package:'src.utils'},
  {path:'src/utils/logging.py',                 stage:null, package:'src.utils'}
] AS m
MERGE (n:Module {path: m.path}) SET n.package=m.package
WITH n, m
OPTIONAL MATCH (ps:PipelineStage {id: m.stage})
FOREACH (_ IN CASE WHEN ps IS NULL THEN [] ELSE [1] END |
  MERGE (n)-[:IMPLEMENTS]->(ps)
  MERGE (ps)-[:HAS_MODULE]->(n)
);

// Intra-repo IMPORTS edges (observed at file head)
UNWIND [
  ['src/extraction/run_pilot.py', 'src/extraction/contract_loader.py'],
  ['src/extraction/run_pilot.py', 'src/extraction/gliner_runner.py'],
  ['src/extraction/run_pilot.py', 'src/extraction/chunking.py'],
  ['src/extraction/run_pilot.py', 'src/extraction/mention_schema.py'],
  ['src/extraction/run_pilot.py', 'src/extraction/validation.py'],
  ['src/extraction/run_pilot.py', 'src/utils/io.py'],
  ['src/extraction/run_pilot.py', 'src/utils/logging.py'],
  ['src/extraction/validation.py','src/extraction/mention_schema.py'],
  ['src/resolution/build_graph.py','src/utils/io.py'],
  ['src/resolution/build_graph.py','src/utils/logging.py'],
  ['src/training/build_pioneer_package.py','src/utils/io.py'],
  ['src/training/build_pioneer_package.py','src/utils/logging.py']
] AS pair
MATCH (a:Module {path: pair[0]}), (b:Module {path: pair[1]})
MERGE (a)-[:IMPORTS]->(b);

// Module READS ContractFile
UNWIND [
  ['src/extraction/contract_loader.py','Pipeline/02_extraction_contracts/source_routing.yaml'],
  ['src/extraction/contract_loader.py','Pipeline/02_extraction_contracts/gliner_label_packs.yaml'],
  ['src/extraction/contract_loader.py','Pipeline/02_extraction_contracts/gliner_runtime_config.yaml'],
  ['src/extraction/contract_loader.py','Pipeline/02_extraction_contracts/validation_rules.yaml'],
  ['src/extraction/run_pilot.py',      'Pipeline/02_extraction_contracts/gliner_pilot_manifest.jsonl']
] AS pair
MATCH (m:Module {path: pair[0]}), (cf:ContractFile {path: pair[1]})
MERGE (m)-[:READS]->(cf);

// Module DEPENDS_ON ExternalTool
UNWIND [
  ['src/extraction/gliner_runner.py',     'GLiNER'],
  ['src/extraction/gliner_runner.py',     'knowledgator/gliner-multitask-large-v0.5'],
  ['src/extraction/mention_schema.py',    'Pydantic'],
  ['src/extraction/contract_loader.py',   'PyYAML'],
  ['src/training/build_pioneer_package.py','PyYAML']
] AS pair
MATCH (m:Module {path: pair[0]}), (t:ExternalTool {name: pair[1]})
MERGE (m)-[:DEPENDS_ON]->(t);

// -----------------------------------------------------------------------------
// SCRIPTS (2)
// -----------------------------------------------------------------------------

UNWIND [
  {path:'scripts/smoke_test_gliner.py',     purpose:'Minimal GLiNER connectivity test'},
  {path:'scripts/validate_pioneer_package.py', purpose:'Sanity-check Stage 04 outputs'}
] AS s
MERGE (n:Script {path: s.path}) SET n.purpose=s.purpose;

MATCH (sc:Script {path:'scripts/smoke_test_gliner.py'}), (t:ExternalTool {name:'GLiNER'})
MERGE (sc)-[:DEPENDS_ON]->(t);
MATCH (sc:Script {path:'scripts/smoke_test_gliner.py'}), (t:ExternalTool {name:'knowledgator/gliner-multitask-large-v0.5'})
MERGE (sc)-[:DEPENDS_ON]->(t);

// scripts/validate_pioneer_package.py inspects Stage 04 artifacts
MATCH (sc:Script {path:'scripts/validate_pioneer_package.py'}), (a:OutputArtifact)
WHERE a.path STARTS WITH 'Pipeline/04_pioneer_training_package/'
WITH sc, a LIMIT 100
MERGE (sc)-[:VALIDATES]->(a);

// -----------------------------------------------------------------------------
// OUTPUT ARTIFACTS (17)  with PRODUCES (Stage→Artifact) + CONSUMES (Stage→Artifact)
// -----------------------------------------------------------------------------

UNWIND [
  {path:'Pipeline/01_source_analysis/source_data_analysis.json',         stage:'01', format:'json',  record_count:null},
  {path:'Pipeline/03_gliner_pilot_extraction/mentions.jsonl',            stage:'03', format:'jsonl', record_count:235},
  {path:'Pipeline/03_gliner_pilot_extraction/review_queue.jsonl',        stage:'03', format:'jsonl', record_count:52},
  {path:'Pipeline/03_gliner_pilot_extraction/rejected_mentions.jsonl',   stage:'03', format:'jsonl', record_count:null},
  {path:'Pipeline/03_gliner_pilot_extraction/extraction_run_report.json',stage:'03', format:'json',  record_count:null},
  {path:'Pipeline/04_pioneer_training_package/train.jsonl',              stage:'04', format:'jsonl', record_count:14},
  {path:'Pipeline/04_pioneer_training_package/eval.jsonl',               stage:'04', format:'jsonl', record_count:70},
  {path:'Pipeline/04_pioneer_training_package/hard_negatives.jsonl',     stage:'04', format:'jsonl', record_count:10},
  {path:'Pipeline/04_pioneer_training_package/regression_tests.jsonl',   stage:'04', format:'jsonl', record_count:37},
  {path:'Pipeline/04_pioneer_training_package/pioneer_prompt.md',        stage:'04', format:'md',    record_count:null},
  {path:'Pipeline/04_pioneer_training_package/package_report.json',      stage:'04', format:'json',  record_count:null},
  {path:'Pipeline/04_pioneer_training_package/README.md',                stage:'04', format:'md',    record_count:null},
  {path:'Pipeline/05_entity_resolution/nodes.jsonl',                     stage:'05', format:'jsonl', record_count:3625},
  {path:'Pipeline/05_entity_resolution/edges.jsonl',                     stage:'05', format:'jsonl', record_count:26996},
  {path:'Pipeline/05_entity_resolution/resolution_report.json',          stage:'05', format:'json',  record_count:null},
  {path:'Pipeline/05_entity_resolution/resolved_mentions.jsonl',         stage:'05', format:'jsonl', record_count:null},
  {path:'Pipeline/05_entity_resolution/unresolved_mentions.jsonl',       stage:'05', format:'jsonl', record_count:null}
] AS a
MERGE (n:OutputArtifact {path: a.path})
  SET n.format=a.format, n.record_count=a.record_count
WITH n, a
MATCH (ps:PipelineStage {id: a.stage})
MERGE (ps)-[:PRODUCES]->(n);

// CONSUMES: Stage 03 consumes the pilot manifest (a Stage 02 contract file is "produced" by Stage 02 conceptually)
MATCH (ps3:PipelineStage {id:'03'}), (cf:ContractFile)
WHERE cf.path STARTS WITH 'Pipeline/02_extraction_contracts/'
MERGE (ps3)-[:CONSUMES]->(cf);

// Stage 04 consumes Stage 03 outputs
MATCH (ps4:PipelineStage {id:'04'}), (a:OutputArtifact)
WHERE a.path STARTS WITH 'Pipeline/03_gliner_pilot_extraction/'
MERGE (ps4)-[:CONSUMES]->(a);

// Stage 05 consumes Stage 03 mentions
MATCH (ps5:PipelineStage {id:'05'}), (a:OutputArtifact)
WHERE a.path = 'Pipeline/03_gliner_pilot_extraction/mentions.jsonl'
MERGE (ps5)-[:CONSUMES]->(a);

// -----------------------------------------------------------------------------
// DOCUMENTS (4)  with REFERENCES
// -----------------------------------------------------------------------------

UNWIND [
  {path:'README.md',                kind:'human_overview',     summary:'Quick start, design principles, DQR table'},
  {path:'CLAUDE.md',                kind:'agent_instructions', summary:'Stage status, architecture rules, contract index'},
  {path:'deep-research-report.md',  kind:'research_report',    summary:'1162-line external research input'},
  {path:'gliner.md',                kind:'reference',          summary:'GLiNER strategy reference (213 lines)'}
] AS d
MERGE (n:Document {path: d.path}) SET n.kind=d.kind, n.summary=d.summary;

MATCH (doc:Document {path:'README.md'}), (ps:PipelineStage)
MERGE (doc)-[:REFERENCES]->(ps);
MATCH (doc:Document {path:'CLAUDE.md'}), (ps:PipelineStage)
MERGE (doc)-[:REFERENCES]->(ps);
MATCH (doc:Document {path:'CLAUDE.md'}), (cf:ContractFile)
MERGE (doc)-[:REFERENCES]->(cf);
MATCH (doc:Document {path:'README.md'}), (d:DQR)
MERGE (doc)-[:REFERENCES]->(d);
MATCH (doc:Document {path:'gliner.md'}), (lp:LabelPack)
MERGE (doc)-[:REFERENCES]->(lp);

// -----------------------------------------------------------------------------
// END
// -----------------------------------------------------------------------------
