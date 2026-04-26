// Single source of truth for response shapes shared with the backend.
// In production this file is generated from openapi.json — keep manual edits
// minimal and aligned with the backend's pydantic schemas in `domain/schemas.py`.

export type Confidence = "high" | "medium" | "low";

// ---------- Sources ----------
export interface SourceItem {
  id: string;
  name: string;
  icon: string;
  count: number;
  newCount: number;
  color: string;
}
export interface SourcesResponse {
  lastSyncedMinutesAgo: number;
  totalRecords: number;
  items: SourceItem[];
}

// ---------- Build ----------
export interface BuildStep {
  id: string;
  label: string;
  detail: string;
  done: boolean;
}
export interface BuildStepsResponse {
  progress: number;
  steps: BuildStep[];
}

// ---------- Files (virtual FS) ----------
export interface TreeNode {
  name: string;
  type: "file" | "folder";
  id?: string;
  active?: boolean;
  open?: boolean;
  children?: TreeNode[];
}
export interface FilesResponse {
  tree: TreeNode[];
}

// ---------- Entity viewer ----------
export interface KeyFact {
  id: string;
  label: string;
  value: string;
  confidence: Confidence;
}
export interface RecentChange {
  kind: "fact" | "file" | "graph";
  title: string;
  detail?: string;
  from?: string;
  to?: string;
}
export interface EntityResponse {
  id: string;
  path: string;
  name: string;
  type: string;
  lastUpdated: string;
  summary: string;
  keyFacts: KeyFact[];
  openRisks: string[];
  recentChanges: RecentChange[];
}

// ---------- Provenance ----------
export interface ProvenanceItem {
  claim: string;
  source: string;
  section: string;
  excerpt: string;
  observed: string;
  confidence: number;
  filesUsed: number;
}
export type ProvenanceResponse = Record<string, ProvenanceItem>;

// ---------- Conflicts ----------
export interface ConflictSource {
  label: string;
  ref: string;
  claim: string;
  observed: string;
  confidence: number;
}
export interface Conflict {
  id: string;
  severity: "HIGH" | "MEDIUM" | "LOW";
  title: string;
  sources: ConflictSource[];
  why: string;
  recommended: string;
}
export interface ConflictsResponse {
  items: Conflict[];
}

// ---------- Graph ----------
export interface GraphNode {
  id: string;
  type: string;
  label: string;
}
export interface GraphEdge {
  from: string;
  to: string;
  label: string;
}
export interface GraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

// ---------- Updates ----------
export interface UpdatePreviewResponse {
  ticket: {
    id: string;
    title: string;
    currentStatus: string;
    newStatus: string;
    note: string;
    updateTime: string;
  };
  impact: {
    facts: string;
    files: string;
    graph: string;
    risk: string;
  };
}

// ---------- Changelog ----------
export interface ChangelogItem {
  kind: "fact" | "file" | "graph";
  title: string;
  from?: string;
  to?: string;
  detail?: string;
  when: string;
}
export interface ChangelogResponse {
  items: ChangelogItem[];
}
