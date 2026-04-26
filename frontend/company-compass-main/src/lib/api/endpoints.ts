// Typed endpoint surface. One method per backend route.
// Routes mirror the FastAPI routers under backend/app/routers/.

import { get } from "./client";
import type {
  SourcesResponse,
  BuildStepsResponse,
  FilesResponse,
  EntityResponse,
  ProvenanceResponse,
  ConflictsResponse,
  GraphResponse,
  UpdatePreviewResponse,
  ChangelogResponse,
} from "./types";

// While the backend is mocked, fixtures live at /api/*.json.
// When the real backend lands, change these paths to /sources, /entities/{id}, etc.
export const api = {
  sources: () => get<SourcesResponse>("/sources.json"),
  buildSteps: () => get<BuildStepsResponse>("/build-steps.json"),
  files: () => get<FilesResponse>("/files.json"),
  entity: (_id: string) => get<EntityResponse>("/entity-acme.json"),
  provenance: () => get<ProvenanceResponse>("/provenance.json"),
  conflicts: () => get<ConflictsResponse>("/conflicts.json"),
  graph: () => get<GraphResponse>("/graph.json"),
  apiContext: () => get<unknown>("/api-context.json"),
  updatePreview: () => get<UpdatePreviewResponse>("/update-preview.json"),
  changelog: () => get<ChangelogResponse>("/changelog.json"),
};
