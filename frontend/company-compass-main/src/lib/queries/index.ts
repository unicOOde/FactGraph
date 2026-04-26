// Centralized React Query hooks. Pages import these instead of calling
// `api.*` directly so query keys, stale times, and retries stay consistent.

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export const queryKeys = {
  sources: ["sources"] as const,
  buildSteps: ["build-steps"] as const,
  files: ["files"] as const,
  entity: (id: string) => ["entity", id] as const,
  provenance: ["provenance"] as const,
  conflicts: ["conflicts"] as const,
  graph: ["graph"] as const,
  apiContext: ["api-context"] as const,
  updatePreview: ["update-preview"] as const,
  changelog: ["changelog"] as const,
};

export const useSources = () =>
  useQuery({ queryKey: queryKeys.sources, queryFn: api.sources });

export const useBuildSteps = () =>
  useQuery({ queryKey: queryKeys.buildSteps, queryFn: api.buildSteps });

export const useFiles = () =>
  useQuery({ queryKey: queryKeys.files, queryFn: api.files });

export const useEntity = (id: string) =>
  useQuery({ queryKey: queryKeys.entity(id), queryFn: () => api.entity(id) });

export const useProvenance = () =>
  useQuery({ queryKey: queryKeys.provenance, queryFn: api.provenance });

export const useConflicts = () =>
  useQuery({ queryKey: queryKeys.conflicts, queryFn: api.conflicts });

export const useGraph = () =>
  useQuery({ queryKey: queryKeys.graph, queryFn: api.graph });

export const useApiContext = () =>
  useQuery({ queryKey: queryKeys.apiContext, queryFn: api.apiContext });

export const useUpdatePreview = () =>
  useQuery({ queryKey: queryKeys.updatePreview, queryFn: api.updatePreview });

export const useChangelog = () =>
  useQuery({ queryKey: queryKeys.changelog, queryFn: api.changelog });
