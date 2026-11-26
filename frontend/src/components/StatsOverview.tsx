import React from 'react';
import { Database, FileText, Clock, Sparkles } from 'lucide-react';
import type { StatsResponse } from '../types';

interface StatsOverviewProps {
  stats: StatsResponse | null;
}

export const StatsOverview: React.FC<StatsOverviewProps> = ({ stats }) => {
  const formatDuration = (totalSeconds: number) => {
    if (!totalSeconds) return '0s';
    const mins = Math.floor(totalSeconds / 60);
    const secs = Math.round(totalSeconds % 60);
    if (mins === 0) return `${secs}s`;
    return `${mins}m ${secs}s`;
  };

  const totalTranscriptions = stats?.total_transcriptions || 0;
  const totalWords = stats?.total_words || 0;
  const totalDuration = stats?.total_duration_seconds || 0;
  const languageCounts = stats?.language_counts || {};

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* Total Sessions */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 backdrop-blur-sm flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Total Transcriptions
          </p>
          <h3 className="text-2xl font-bold text-white mt-1">{totalTranscriptions}</h3>
          <p className="text-[11px] text-emerald-400 mt-1">Stored in Relational DB</p>
        </div>
        <div className="w-12 h-12 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
          <Database className="w-6 h-6" />
        </div>
      </div>

      {/* Words Count */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 backdrop-blur-sm flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Words Transcribed
          </p>
          <h3 className="text-2xl font-bold text-white mt-1">{totalWords.toLocaleString()}</h3>
          <p className="text-[11px] text-slate-400 mt-1">Multilingual vocabulary</p>
        </div>
        <div className="w-12 h-12 rounded-xl bg-violet-500/10 border border-violet-500/20 flex items-center justify-center text-violet-400">
          <FileText className="w-6 h-6" />
        </div>
      </div>

      {/* Audio Duration */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 backdrop-blur-sm flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Audio Processed
          </p>
          <h3 className="text-2xl font-bold text-white mt-1">{formatDuration(totalDuration)}</h3>
          <p className="text-[11px] text-indigo-400 mt-1">Real-time speech stream</p>
        </div>
        <div className="w-12 h-12 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
          <Clock className="w-6 h-6" />
        </div>
      </div>

      {/* Multilingual Mix */}
      <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-5 backdrop-blur-sm flex flex-col justify-between">
        <div className="flex items-center justify-between">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Language Mix
          </p>
          <Sparkles className="w-4 h-4 text-amber-400" />
        </div>
        <div className="flex flex-wrap gap-1.5 mt-2">
          {Object.entries(languageCounts).length > 0 ? (
            Object.entries(languageCounts).slice(0, 3).map(([lang, count]) => (
              <span
                key={lang}
                className="text-[10px] px-2 py-0.5 rounded-full bg-slate-950 border border-slate-800 text-slate-300"
              >
                {lang.split(' ')[0]}: <strong>{count}</strong>
              </span>
            ))
          ) : (
            <span className="text-xs text-slate-500">Kanglish • Hinglish • Kannada • Hindi</span>
          )}
        </div>
        <p className="text-[11px] text-amber-400 mt-1">Code-mixing enabled</p>
      </div>
    </div>
  );
};
