// =============================================================================
// queries.cypher
// Example queries demonstrating the value of the factgraph meta-graph.
// Each query is independent — paste into Neo4j Browser or run via Bolt.
// =============================================================================


// -----------------------------------------------------------------------------
// Q1. Which sources feed which label pack?
// -----------------------------------------------------------------------------

MATCH (lp:LabelPack)-[:APPLIES_TO]->(s:Source)
RETURN lp.name AS label_pack, collect(s.id) AS sources, count(s) AS n_sources
ORDER BY n_sources DESC, label_pack;


// -----------------------------------------------------------------------------
// Q2. Which DQRs affect more than one source?
// -----------------------------------------------------------------------------

MATCH (d:DQR)-[:AFFECTS]->(s:Source)
WITH d, collect(s.id) AS sources, count(s) AS n
WHERE n > 1
RETURN d.id AS dqr, d.severity AS severity, n AS source_count, sources, d.description AS description
ORDER BY n DESC, dqr;


// -----------------------------------------------------------------------------
// Q3. Path from each Pipeline Stage to the contract files it consumes
// -----------------------------------------------------------------------------

MATCH (ps:PipelineStage)-[:CONSUMES]->(cf:ContractFile)
RETURN ps.id AS stage, ps.name AS stage_name,
       collect(replace(cf.path, 'Pipeline/02_extraction_contracts/', '')) AS contract_files,
       count(cf) AS n_files
ORDER BY stage;


// -----------------------------------------------------------------------------
// Q4. Which entity types are extracted by GLiNER vs deterministic read?
// -----------------------------------------------------------------------------

MATCH (e:EntityType)
RETURN e.extraction_method AS method, count(e) AS n_entity_types,
       collect(e.name) AS entity_types
ORDER BY n_entity_types DESC;


// -----------------------------------------------------------------------------
// Q5. Validation rules linked to a DQR (i.e. encoding a known data risk)
// -----------------------------------------------------------------------------

MATCH (d:DQR)-[:ENCODED_AS]->(vr:ValidationRule)
RETURN d.id AS dqr, d.severity AS dqr_severity,
       vr.id AS validation_rule, vr.name AS rule_name, vr.action AS action
ORDER BY dqr, validation_rule;


// -----------------------------------------------------------------------------
// Q6. Module → external-tool dependency map
// -----------------------------------------------------------------------------

MATCH (m:Module)-[:DEPENDS_ON]->(t:ExternalTool)
RETURN m.path AS module, collect({name: t.name, kind: t.kind}) AS depends_on
ORDER BY module;


// -----------------------------------------------------------------------------
// Q7. How central is the Employee anchor (SRC-011)? Count global joins
//     involving SRC-011 on either side.
// -----------------------------------------------------------------------------

MATCH (gj:GlobalJoinKey)-[:LEFT_SOURCE|RIGHT_SOURCE]->(s:Source {id:'SRC-011'})
RETURN count(DISTINCT gj) AS join_keys_touching_employee_anchor;


// -----------------------------------------------------------------------------
// Q8. Self-referential relationship types (subject = object), with their source
// -----------------------------------------------------------------------------

MATCH (rt:RelationshipType)-[:HAS_SUBJECT]->(et:EntityType)<-[:HAS_OBJECT]-(rt)
MATCH (rt)-[:DERIVED_FROM]->(s:Source)
RETURN rt.name AS relationship, et.name AS entity_type, s.id AS derived_from
ORDER BY relationship;


// -----------------------------------------------------------------------------
// Q9. Confidence-tier distribution across all relationship types
// -----------------------------------------------------------------------------

MATCH (rt:RelationshipType)-[:HAS_CONFIDENCE_TIER]->(ct:ConfidenceTier)
RETURN ct.name AS tier, count(rt) AS n_relationships,
       collect(rt.name) AS relationships
ORDER BY
  CASE ct.name
    WHEN 'certain' THEN 1
    WHEN 'high'    THEN 2
    WHEN 'medium'  THEN 3
    WHEN 'low'     THEN 4
  END;


// -----------------------------------------------------------------------------
// Q10. Full data-flow path: Source -> SourceField (gliner_ner) -> LabelPack
//      -> GlinerLabel -> EntityType. Shows what each prose field can produce.
// -----------------------------------------------------------------------------

MATCH (src:Source)-[:HAS_FIELD]->(sf:SourceField)-[:USES_LABEL_PACK]->(lp:LabelPack),
      (sf)-[:ROUTED_TO]->(em:ExtractionMethod {name:'gliner_ner'}),
      (lp)-[:CONTAINS_LABEL]->(gl:GlinerLabel)-[:RESOLVES_TO]->(et:EntityType)
RETURN src.id AS source, sf.field AS field, lp.name AS label_pack,
       collect(DISTINCT et.name) AS resolves_to_entity_types,
       count(DISTINCT et) AS n_entity_types
ORDER BY source, field;
