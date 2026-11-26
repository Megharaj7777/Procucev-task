import { useState, useEffect, useCallback } from 'react';
import { Navbar } from './components/Navbar';
import { StatsOverview } from './components/StatsOverview';
import { AudioRecorder } from './components/AudioRecorder';
import { LiveTranscript } from './components/LiveTranscript';
import { Dashboard } from './components/Dashboard';
import { EditModal } from './components/EditModal';
import { ManualCreateModal } from './components/ManualCreateModal';
import {
  fetchTranscriptions,
  createTranscription,
  updateTranscription,
  deleteTranscription,
  fetchStats,
} from './services/api';
import type {
  Transcription,
  TranscriptionListResponse,
  StatsResponse,
  TranscriptionCreatePayload,
  TranscriptionUpdatePayload,
} from './types';
import { CheckCircle2, AlertCircle, Info } from 'lucide-react';
import { centrifugoClient } from './services/centrifugoClient';

export function App() {
  const [activeTab, setActiveTab] = useState<'transcriber' | 'dashboard'>('transcriber');
  const [serverOnline, setServerOnline] = useState<boolean>(false);

  // STT State
  const [activeEngine, setActiveEngine] = useState<string>('browser_webspeech');
  const [selectedLanguage, setSelectedLanguage] = useState<string>('hi-en');
  const [currentTranscript, setCurrentTranscript] = useState<string>('');
  const [detectedLanguage, setDetectedLanguage] = useState<string>('Hinglish (Hindi + English)');
  const [sessionDuration, setSessionDuration] = useState<number>(0);
  const [isSaving, setIsSaving] = useState<boolean>(false);

  // Dashboard Data State
  const [transcriptions, setTranscriptions] = useState<Transcription[]>([]);
  const [totalRecords, setTotalRecords] = useState<number>(0);
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [languageFilter, setLanguageFilter] = useState<string>('all');
  const [sortField, setSortField] = useState<string>('created_at');
  const [sortOrder, setSortOrder] = useState<string>('desc');
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  // Modals
  const [editingItem, setEditingItem] = useState<Transcription | null>(null);
  const [isEditModalOpen, setIsEditModalOpen] = useState<boolean>(false);
  const [isManualModalOpen, setIsManualModalOpen] = useState<boolean>(false);

  // Toast notification
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(
    null
  );

  const showToast = (message: string, type: 'success' | 'error' | 'info' = 'success') => {
    setToast({ message, type });
    setTimeout(() => setToast(null), 3500);
  };

  // Load dashboard data
  const loadTranscriptions = useCallback(async () => {
    setIsLoading(true);
    try {
      const res: TranscriptionListResponse = await fetchTranscriptions({
        page: currentPage,
        limit: 10,
        search: searchQuery,
        language: languageFilter,
        sort_by: sortField,
        order: sortOrder,
      });
      setTranscriptions(res.items);
      setTotalRecords(res.total);
      setTotalPages(res.total_pages);
      setServerOnline(true);
    } catch (err) {
      console.error('Failed to load transcriptions:', err);
      setServerOnline(false);
    } finally {
      setIsLoading(false);
    }
  }, [currentPage, searchQuery, languageFilter, sortField, sortOrder]);

  // Load stats
  const loadStats = useCallback(async () => {
    try {
      const s = await fetchStats();
      setStats(s);
      setServerOnline(true);
    } catch (err) {
      console.warn('Failed to fetch stats:', err);
    }
  }, []);

  useEffect(() => {
    loadTranscriptions();
    loadStats();

    // Initialize Centrifugo Real-Time Messaging Client
    centrifugoClient.init();

    // Subscribe to Centrifugo dashboard:events channel for instant real-time sync across microservices
    const unsubscribe = centrifugoClient.subscribeToDashboardEvents((event) => {
      console.log('Real-time Centrifugo event received:', event);
      loadTranscriptions();
      loadStats();
    });

    return () => {
      unsubscribe();
    };
  }, [loadTranscriptions, loadStats]);

  // Live Speech callbacks
  const handleTranscriptUpdate = useCallback((text: string, _isFinal: boolean, language?: string) => {
    setCurrentTranscript(text);
    if (language) {
      setDetectedLanguage(language);
    } else {
      const KANGLISH_MARKERS = new Set([
        'namaskara', 'namaskar', 'hegiddira', 'hegiddiri', 'hegide', 'chennagide',
        'chennagidiya', 'tumba', 'thumba', 'swalpa', 'kelsa', 'kelasa', 'ide',
        'illa', 'beku', 'beda', 'houdu', 'madbeku', 'madona', 'madtidini',
        'madthini', 'nodona', 'yenu', 'enu', 'yaake', 'yake', 'yavaga',
        'nanna', 'namma', 'nimma', 'avaru', 'ivaru', 'nanu', 'neevu',
        'oota', 'aayitha', 'aitha', 'ayta', 'dayavittu', 'dhanyavada',
        'guru', 'maga', 'machha'
      ]);

      const HINGLISH_MARKERS = new Set([
        'hai', 'ho', 'hain', 'kya', 'kyun', 'nahi', 'nahin', 'mera', 'meri',
        'aap', 'tum', 'kaise', 'karna', 'karo', 'raha', 'rahe', 'tha', 'thi',
        'hoga', 'bhi', 'toh', 'aur', 'lekin', 'hum', 'yeh', 'woh', 'kuch',
        'bahut', 'bohot', 'theek', 'namaste', 'shukriya', 'dhanyawad'
      ]);

      const hasDevanagari = /[\u0900-\u097F]/.test(text);
      const hasKannada = /[\u0C80-\u0CFF]/.test(text);
      const hasLatin = /[a-zA-Z]/.test(text);
      const words = text.toLowerCase().match(/[a-z]+/g) || [];
      const hasKanglishWord = words.some((w) => KANGLISH_MARKERS.has(w));
      const hasHinglishWord = words.some((w) => HINGLISH_MARKERS.has(w));

      if (hasKannada && hasLatin) {
        setDetectedLanguage('Kanglish (Kannada + English)');
      } else if (hasKannada) {
        setDetectedLanguage('Kannada (ಕನ್ನಡ)');
      } else if (hasKanglishWord) {
        setDetectedLanguage('Kanglish (Code-Mixed)');
      } else if (hasDevanagari && hasLatin) {
        setDetectedLanguage('Hinglish (Hindi + English)');
      } else if (hasDevanagari) {
        setDetectedLanguage('Hindi (Devanagari)');
      } else if (hasHinglishWord) {
        setDetectedLanguage('Hinglish (Code-Mixed)');
      } else if (selectedLanguage === 'kn-en') {
        setDetectedLanguage('Kanglish (Kannada + English)');
      } else if (selectedLanguage === 'hi-en') {
        setDetectedLanguage('Hinglish (Hindi + English)');
      } else if (hasLatin) {
        setDetectedLanguage('English');
      }
    }
  }, [selectedLanguage]);

  const handleRecordingComplete = (text: string, duration: number, _engine: string) => {
    setSessionDuration(duration);
    if (text) {
      setCurrentTranscript(text);
    }
  };

  // Save transcription to database
  const handleSaveToDB = async (payload: {
    title: string;
    content: string;
    language: string;
    duration: number;
  }) => {
    setIsSaving(true);
    try {
      let langCode = 'hi-en';
      const lower = (payload.language || '').toLowerCase();
      if (lower.includes('kanglish')) {
        langCode = 'kn-en';
      } else if (lower.includes('kannada')) {
        langCode = 'kn';
      } else if (lower.includes('hinglish')) {
        langCode = 'hi-en';
      } else if (lower.includes('hindi')) {
        langCode = 'hi';
      } else if (lower.includes('english')) {
        langCode = 'en';
      }

      await createTranscription({
        title: payload.title,
        content: payload.content,
        language: payload.language,
        language_code: langCode,
        duration: payload.duration,
        engine: activeEngine,
        status: 'completed',
      });
      showToast('Transcription saved successfully to Relational Database!', 'success');
      loadTranscriptions();
      loadStats();
    } catch (err: any) {
      showToast(err.message || 'Failed to save transcription', 'error');
    } finally {
      setIsSaving(false);
    }
  };

  // Update transcription (CRUD Update)
  const handleUpdate = async (id: number, payload: TranscriptionUpdatePayload) => {
    setIsSaving(true);
    try {
      await updateTranscription(id, payload);
      showToast('Transcription updated successfully!', 'success');
      setIsEditModalOpen(false);
      setEditingItem(null);
      loadTranscriptions();
      loadStats();
    } catch (err: any) {
      showToast(err.message || 'Failed to update transcription', 'error');
    } finally {
      setIsSaving(false);
    }
  };

  // Delete transcription (CRUD Delete)
  const handleDelete = async (id: number) => {
    try {
      await deleteTranscription(id);
      showToast('Transcription deleted from database', 'info');
      loadTranscriptions();
      loadStats();
    } catch (err: any) {
      showToast(err.message || 'Failed to delete transcription', 'error');
    }
  };

  // Manual create (CRUD Create)
  const handleManualCreate = async (payload: TranscriptionCreatePayload) => {
    setIsSaving(true);
    try {
      await createTranscription(payload);
      showToast('New transcription created in Relational Database!', 'success');
      setIsManualModalOpen(false);
      loadTranscriptions();
      loadStats();
    } catch (err: any) {
      showToast(err.message || 'Failed to create record', 'error');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans">
      {/* Top Navigation */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        serverOnline={serverOnline}
        totalTranscriptions={totalRecords}
      />

      {/* Main Content Area */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Top Metric Cards */}
        <StatsOverview stats={stats} />

        {/* Tab 1: Live Speech-to-Text */}
        {activeTab === 'transcriber' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Left Column: Recording Controls & Visualizer */}
              <div className="lg:col-span-5">
                <AudioRecorder
                  onTranscriptUpdate={handleTranscriptUpdate}
                  onRecordingComplete={handleRecordingComplete}
                  activeEngine={activeEngine}
                  setActiveEngine={setActiveEngine}
                  selectedLanguage={selectedLanguage}
                  setSelectedLanguage={setSelectedLanguage}
                />
              </div>

              {/* Right Column: Live Streaming Transcript & Save */}
              <div className="lg:col-span-7">
                <LiveTranscript
                  transcript={currentTranscript}
                  setTranscript={setCurrentTranscript}
                  detectedLanguage={detectedLanguage}
                  duration={sessionDuration}
                  engine={activeEngine}
                  onSave={handleSaveToDB}
                  isSaving={isSaving}
                />
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Dashboard & CRUD History */}
        {activeTab === 'dashboard' && (
          <Dashboard
            transcriptions={transcriptions}
            total={totalRecords}
            currentPage={currentPage}
            totalPages={totalPages}
            onPageChange={(page) => setCurrentPage(page)}
            onSearchChange={(q) => {
              setSearchQuery(q);
              setCurrentPage(1);
            }}
            onLanguageFilter={(lang) => {
              setLanguageFilter(lang);
              setCurrentPage(1);
            }}
            onSortChange={(by, order) => {
              setSortField(by);
              setSortOrder(order);
            }}
            onDelete={handleDelete}
            onEdit={(item) => {
              setEditingItem(item);
              setIsEditModalOpen(true);
            }}
            onNewManual={() => setIsManualModalOpen(true)}
            onRefresh={() => {
              loadTranscriptions();
              loadStats();
              showToast('Data refreshed from Database', 'info');
            }}
            isLoading={isLoading}
          />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-6 text-center text-xs text-slate-500">
        <p>
          Procucev AI Tech Hiring Assignment • Real-time Multilingual Speech to Text & Relational DB
          Dashboard
        </p>
      </footer>

      {/* Edit Modal (CRUD Update) */}
      <EditModal
        transcription={editingItem}
        isOpen={isEditModalOpen}
        onClose={() => {
          setIsEditModalOpen(false);
          setEditingItem(null);
        }}
        onSave={handleUpdate}
        isSaving={isSaving}
      />

      {/* Manual Create Modal (CRUD Create) */}
      <ManualCreateModal
        isOpen={isManualModalOpen}
        onClose={() => setIsManualModalOpen(false)}
        onCreate={handleManualCreate}
        isCreating={isSaving}
      />

      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 flex items-center gap-2.5 px-4 py-3 rounded-xl bg-slate-900 border border-slate-700 shadow-2xl text-xs font-medium text-white animate-bounce">
          {toast.type === 'success' && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
          {toast.type === 'error' && <AlertCircle className="w-4 h-4 text-rose-400" />}
          {toast.type === 'info' && <Info className="w-4 h-4 text-indigo-400" />}
          <span>{toast.message}</span>
        </div>
      )}
    </div>
  );
}

export default App;
