import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AppLayout } from "@/components/layout/AppLayout";
import SourcesPage from "@/pages/sources/SourcesPage.tsx";
import BuildPage from "@/pages/build/BuildPage.tsx";
import MemoryPage from "@/pages/memory/MemoryPage.tsx";
import ConflictsPage from "@/pages/conflicts/ConflictsPage.tsx";
import GraphPage from "@/pages/graph/GraphPage.tsx";
import ApiContextPage from "@/pages/api-context/ApiContextPage.tsx";
import UpdatesPage from "@/pages/updates/UpdatesPage.tsx";
import ChangelogPage from "@/pages/changelog/ChangelogPage.tsx";
import ReviewQueuePage from "@/pages/review/ReviewQueuePage.tsx";
import SettingsPage from "@/pages/settings/SettingsPage.tsx";
import NotFound from "@/pages/NotFound.tsx";

const queryClient = new QueryClient();

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner theme="dark" />
      <BrowserRouter>
        <AppLayout>
          <Routes>
            <Route path="/" element={<Navigate to="/memory" replace />} />
            <Route path="/memory" element={<MemoryPage />} />
            <Route path="/sources" element={<SourcesPage />} />
            <Route path="/build" element={<BuildPage />} />
            <Route path="/conflicts" element={<ConflictsPage />} />
            <Route path="/graph" element={<GraphPage />} />
            <Route path="/api-context" element={<ApiContextPage />} />
            <Route path="/updates" element={<UpdatesPage />} />
            <Route path="/changelog" element={<ChangelogPage />} />
            <Route path="/review" element={<ReviewQueuePage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </AppLayout>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
