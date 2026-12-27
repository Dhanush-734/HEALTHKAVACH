import React, { useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { usePlatformOverview } from './hooks/usePlatformOverview';
import { DashboardLayout } from './layouts/DashboardLayout';
import { AboutPage } from './pages/AboutPage';
import { AuditTrustPage } from './pages/AuditTrustPage';
import { OverviewPage } from './pages/OverviewPage';
import { PipelinePage } from './pages/PipelinePage';
import { PrivacyPage } from './pages/PrivacyPage';
import { QualityPage } from './pages/QualityPage';
import { QueryStudioPage } from './pages/QueryStudioPage';
import { ReportsPage } from './pages/ReportsPage';
import { ResearchExplorerPage } from './pages/ResearchExplorerPage';
import { SettingsPage } from './pages/SettingsPage';

export default function App() {
  const {
    health,
    architecture,
    ingestionReport,
    normalizationReport,
    normalizationQuality,
    privacyReport,
    researchStatus,
    challengeResult,
    loading,
    error,
    challengeError,
    refresh,
  } = usePlatformOverview();

  const [selectedDataset, setSelectedDataset] = useState('patients');
  const [searchQuery, setSearchQuery] = useState('');

  return (
    <BrowserRouter>
      <DashboardLayout
        health={health}
        privacyReport={privacyReport}
        loading={loading}
        onRefresh={refresh}
        selectedDataset={selectedDataset}
        onSelectDataset={setSelectedDataset}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
      >
        <Routes>
          <Route
            path="/"
            element={
              <OverviewPage
                health={health}
                ingestionReport={ingestionReport}
                normalizationReport={normalizationReport}
                normalizationQuality={normalizationQuality}
                privacyReport={privacyReport}
                researchStatus={researchStatus}
                challengeResult={challengeResult}
                loading={loading}
                error={error}
                challengeError={challengeError}
                onRefresh={refresh}
              />
            }
          />
          <Route
            path="/pipeline"
            element={
              <PipelinePage
                ingestionReport={ingestionReport}
                normalizationReport={normalizationReport}
                privacyReport={privacyReport}
                researchStatus={researchStatus}
                challengeResult={challengeResult}
                loading={loading}
              />
            }
          />
          <Route
            path="/quality"
            element={
              <QualityPage
                normalizationReport={normalizationReport}
                normalizationQuality={normalizationQuality}
                loading={loading}
              />
            }
          />
          <Route
            path="/privacy"
            element={<PrivacyPage privacyReport={privacyReport} loading={loading} />}
          />
          <Route path="/research" element={<ResearchExplorerPage />} />
          <Route
            path="/query-studio"
            element={
              <QueryStudioPage
                selectedDataset={selectedDataset}
                searchQuery={searchQuery}
              />
            }
          />
          <Route
            path="/reports"
            element={
              <ReportsPage
                ingestionReport={ingestionReport}
                normalizationReport={normalizationReport}
                privacyReport={privacyReport}
                challengeResult={challengeResult}
              />
            }
          />
          <Route
            path="/audit"
            element={
              <AuditTrustPage
                ingestionReport={ingestionReport}
                normalizationReport={normalizationReport}
                privacyReport={privacyReport}
                researchStatus={researchStatus}
              />
            }
          />
          <Route
            path="/about"
            element={<AboutPage health={health} architecture={architecture} />}
          />
          <Route
            path="/settings"
            element={<SettingsPage architecture={architecture} />}
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </DashboardLayout>
    </BrowserRouter>
  );
}
