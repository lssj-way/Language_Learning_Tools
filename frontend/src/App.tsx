import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AudioPage } from "./pages/AudioPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { HomePage } from "./pages/HomePage";
import { NewDocumentPage } from "./pages/NewDocumentPage";
import { ReviewPage } from "./pages/ReviewPage";
import { SettingsPage } from "./pages/SettingsPage";
import { VocabPage } from "./pages/VocabPage";
import { ViewerPage } from "./pages/ViewerPage";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<HomePage />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="documents/new" element={<NewDocumentPage />} />
        <Route path="documents/:id" element={<ViewerPage />} />
        <Route path="vocab" element={<VocabPage />} />
        <Route path="review" element={<ReviewPage />} />
        <Route path="audio" element={<AudioPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<p>ページが見つかりません。</p>} />
      </Route>
    </Routes>
  );
}
