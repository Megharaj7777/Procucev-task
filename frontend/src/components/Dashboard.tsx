import React, { useState } from 'react';
import {
  Search,
  Edit2,
  Trash2,
  Copy,
  Check,
  FileDown,
  Calendar,
  Clock,
  BookOpen,
  Plus,
  RefreshCw,
} from 'lucide-react';
import type { Transcription } from '../types';

interface DashboardProps {
  transcriptions: Transcription[];
  total: number;
  currentPage: number;
  totalPages: number;
  onPageChange: (page: number) => void;
  onSearchChange: (search: string) => void;
  onLanguageFilter: (lang: string) => void;
  onSortChange: (sortBy: string, order: string) => void;
  onDelete: (id: number) => Promise<void>;
  onEdit: (transcription: Transcription) => void;
  onNewManual: () => void;
  onRefresh: () => void;
  isLoading: boolean;
}

export const Dashboard: React.FC<DashboardProps> = ({
  transcriptions,
  total,
  currentPage,
  totalPages,
  onPageChange,
  onSearchChange,
  onLanguageFilter,
  onSortChange,
  onDelete,
  onEdit,
  onNewManual,
  onRefresh,
  isLoading,
}) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [activeLangTab, setActiveLangTab] = useState('all');
  const [sortField, setSortField] = useState('created_at');
  const [sortOrder, setSortOrder] = useState('desc');
  const [copiedId, setCopiedId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const handleSearch = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setSearchTerm(val);
    onSearchChange(val);
  };

  const handleFilterTab = (langCode: string) => {
    setActiveLangTab(langCode);
    onLanguageFilter(langCode);
  };

  const handleSortToggle = (field: string) => {
    let nextOrder = 'desc';
    if (sortField === field && sortOrder === 'desc') {
      nextOrder = 'asc';
    }
    setSortField(field);
    setSortOrder(nextOrder);
    onSortChange(field, nextOrder);
  };

  const handleCopy = (id: number, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleDeleteClick = async (id: number) => {
    if (window.confirm('Are you sure you want to delete this transcription record from the database?')) {
      setDeletingId(id);
      try {
        await onDelete(id);
      } finally {
        setDeletingId(null);
      }
    }
  };

  const exportAllJSON = () => {
    const blob = new Blob([JSON.stringify(transcriptions, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `procucev-transcriptions-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
  };

  const getLanguageBadge = (lang: string) => {
    const lower = (lang || '').toLowerCase();
    if (lower.includes('kannada')) {
      return 'bg-purple-500/15 text-purple-300 border-purple-500/30';
    }
    if (lower.includes('hinglish') || lower.includes('mixed')) {
      return 'bg-amber-500/15 text-amber-300 border-amber-500/30';
    }
    if (lower.includes('hindi')) {
      return 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
    }
    return 'bg-blue-500/15 text-blue-300 border-blue-500/30';
  };

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur-sm space-y-6">
      {/* Top Bar: Search, Language Filter Tabs, Actions */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        {/* Search Input */}
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={handleSearch}
            placeholder="Search transcriptions by title or keywords..."
            className="w-full pl-10 pr-4 py-2 bg-slate-950 border border-slate-800 rounded-xl text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500 transition-colors"
          />
        </div>

        {/* Filter Tabs & Export */}
        <div className="flex flex-wrap items-center gap-2">
          {/* Language filter pills */}
          <div className="flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800 text-xs font-medium">
            <button
              onClick={() => handleFilterTab('all')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'all'
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              All
            </button>
            <button
              onClick={() => handleFilterTab('kn')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'kn'
                  ? 'bg-purple-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Kannada
            </button>
            <button
              onClick={() => handleFilterTab('hi-en')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'hi-en'
                  ? 'bg-amber-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Hinglish
            </button>
            <button
              onClick={() => handleFilterTab('hi')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'hi'
                  ? 'bg-emerald-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Hindi
            </button>
            <button
              onClick={() => handleFilterTab('en')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'en'
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              English
            </button>
            <button
              onClick={() => handleFilterTab('kn')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'kn'
                  ? 'bg-fuchsia-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Kannada
            </button>
            <button
              onClick={() => handleFilterTab('hi')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'hi'
                  ? 'bg-emerald-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Hindi
            </button>
            <button
              onClick={() => handleFilterTab('en')}
              className={`px-3 py-1.5 rounded-lg transition-colors ${
                activeLangTab === 'en'
                  ? 'bg-blue-600 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              English
            </button>
          </div>

          {/* Action buttons */}
          <button
            onClick={onRefresh}
            className="p-2 text-slate-400 hover:text-white bg-slate-950 hover:bg-slate-800 border border-slate-800 rounded-xl transition-colors"
            title="Refresh database records"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          </button>

          <button
            onClick={onNewManual}
            className="flex items-center gap-1.5 px-3 py-2 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-500 rounded-xl shadow-sm transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Manual Entry</span>
          </button>

          <button
            onClick={exportAllJSON}
            disabled={transcriptions.length === 0}
            className="flex items-center gap-1.5 px-3 py-2 text-xs font-medium text-slate-300 hover:text-white bg-slate-950 hover:bg-slate-800 border border-slate-800 rounded-xl transition-colors disabled:opacity-40"
          >
            <FileDown className="w-3.5 h-3.5" />
            <span>Export JSON</span>
          </button>
        </div>
      </div>

      {/* Sorting bar */}
      <div className="flex items-center justify-between text-xs text-slate-400 px-1">
        <span className="font-medium text-slate-300">
          Showing {transcriptions.length} of {total} records in Relational DB
        </span>
        <div className="flex items-center gap-3">
          <span>Sort by:</span>
          <button
            onClick={() => handleSortToggle('created_at')}
            className={`flex items-center gap-1 px-2 py-1 rounded hover:bg-slate-800 ${
              sortField === 'created_at' ? 'text-indigo-400 font-semibold' : ''
            }`}
          >
            Date {sortField === 'created_at' && (sortOrder === 'desc' ? '↓' : '↑')}
          </button>
          <button
            onClick={() => handleSortToggle('duration')}
            className={`flex items-center gap-1 px-2 py-1 rounded hover:bg-slate-800 ${
              sortField === 'duration' ? 'text-indigo-400 font-semibold' : ''
            }`}
          >
            Duration {sortField === 'duration' && (sortOrder === 'desc' ? '↓' : '↑')}
          </button>
          <button
            onClick={() => handleSortToggle('word_count')}
            className={`flex items-center gap-1 px-2 py-1 rounded hover:bg-slate-800 ${
              sortField === 'word_count' ? 'text-indigo-400 font-semibold' : ''
            }`}
          >
            Words {sortField === 'word_count' && (sortOrder === 'desc' ? '↓' : '↑')}
          </button>
        </div>
      </div>

      {/* Transcriptions List / Cards */}
      {transcriptions.length === 0 ? (
        <div className="py-16 text-center border border-dashed border-slate-800 rounded-2xl bg-slate-950/40">
          <BookOpen className="w-10 h-10 mx-auto text-slate-600 mb-3" />
          <h3 className="text-sm font-semibold text-slate-300">No transcriptions found</h3>
          <p className="text-xs text-slate-500 mt-1">
            Start speaking in the Live Speech tab or create a manual entry.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4">
          {transcriptions.map((item) => (
            <div
              key={item.id}
              className="bg-slate-950 border border-slate-800/90 hover:border-slate-700/80 rounded-xl p-5 transition-all shadow-sm flex flex-col justify-between gap-4"
            >
              {/* Card Header */}
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex-1">
                  <div className="flex flex-wrap items-center gap-2 mb-1.5">
                    <h3 className="font-semibold text-white text-base tracking-tight">
                      {item.title}
                    </h3>
                    <span
                      className={`text-[11px] px-2.5 py-0.5 rounded-full border font-medium ${getLanguageBadge(
                        item.language
                      )}`}
                    >
                      {item.language}
                    </span>
                    {item.status === 'edited' && (
                      <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                        Edited
                      </span>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5 text-slate-500" />
                      {new Date(item.created_at).toLocaleString([], {
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      {item.duration ? `${item.duration}s` : 'N/A'}
                    </span>
                    <span>
                      Words: <strong className="text-slate-300">{item.word_count}</strong>
                    </span>
                    <span className="text-slate-500 font-mono text-[11px]">
                      Engine: {item.engine}
                    </span>
                  </div>
                </div>

                {/* Card Action Buttons (CRUD) */}
                <div className="flex items-center gap-1.5">
                  {/* Copy */}
                  <button
                    onClick={() => handleCopy(item.id, item.content)}
                    className="p-2 text-slate-400 hover:text-white bg-slate-900 hover:bg-slate-800 rounded-lg border border-slate-800 transition-colors"
                    title="Copy transcription"
                  >
                    {copiedId === item.id ? (
                      <Check className="w-4 h-4 text-emerald-400" />
                    ) : (
                      <Copy className="w-4 h-4" />
                    )}
                  </button>

                  {/* Edit (Update) */}
                  <button
                    onClick={() => onEdit(item)}
                    className="p-2 text-slate-400 hover:text-indigo-400 bg-slate-900 hover:bg-indigo-500/10 rounded-lg border border-slate-800 transition-colors"
                    title="Edit transcription (CRUD Update)"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>

                  {/* Delete (Delete) */}
                  <button
                    onClick={() => handleDeleteClick(item.id)}
                    disabled={deletingId === item.id}
                    className="p-2 text-slate-400 hover:text-rose-400 bg-slate-900 hover:bg-rose-500/10 rounded-lg border border-slate-800 transition-colors disabled:opacity-40"
                    title="Delete record (CRUD Delete)"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {/* Card Body - Content */}
              <div className="bg-slate-900/60 rounded-lg p-3.5 border border-slate-800/60 text-slate-200 text-sm leading-relaxed whitespace-pre-wrap">
                {item.content}
              </div>

              {/* Notes if any */}
              {item.notes && (
                <div className="text-xs text-slate-400 bg-indigo-500/5 border border-indigo-500/10 rounded-lg px-3 py-1.5">
                  <span className="font-semibold text-indigo-300">Notes: </span>
                  <span>{item.notes}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Pagination Bar */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between pt-4 border-t border-slate-800">
          <button
            onClick={() => onPageChange(currentPage - 1)}
            disabled={currentPage <= 1}
            className="px-3 py-1.5 text-xs text-slate-300 hover:text-white bg-slate-950 border border-slate-800 rounded-lg disabled:opacity-40 transition-colors"
          >
            Previous
          </button>

          <span className="text-xs text-slate-400">
            Page {currentPage} of {totalPages}
          </span>

          <button
            onClick={() => onPageChange(currentPage + 1)}
            disabled={currentPage >= totalPages}
            className="px-3 py-1.5 text-xs text-slate-300 hover:text-white bg-slate-950 border border-slate-800 rounded-lg disabled:opacity-40 transition-colors"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};
