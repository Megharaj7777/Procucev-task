import React, { useState, useEffect } from 'react';
import {
  Copy,
  Check,
  Trash2,
  Save,
  Languages,
  Sparkles,
} from 'lucide-react';

interface LiveTranscriptProps {
  transcript: string;
  setTranscript: (text: string) => void;
  detectedLanguage: string;
  duration: number;
  engine: string;
  onSave: (payload: { title: string; content: string; language: string; duration: number }) => Promise<void>;
  isSaving: boolean;
}

export const LiveTranscript: React.FC<LiveTranscriptProps> = ({
  transcript,
  setTranscript,
  detectedLanguage,
  duration,
  onSave,
  isSaving,
}) => {
  const [copied, setCopied] = useState(false);
  const [title, setTitle] = useState('');

  // Auto-set title from first few words if empty
  useEffect(() => {
    if (!title && transcript.trim()) {
      const words = transcript.trim().split(/\s+/).slice(0, 5).join(' ');
      setTitle(words ? `${words}...` : 'Live Audio Transcription');
    }
  }, [transcript, title]);

  const handleCopy = () => {
    if (!transcript) return;
    navigator.clipboard.writeText(transcript);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const wordCount = transcript.trim() ? transcript.trim().split(/\s+/).length : 0;
  const charCount = transcript.length;

  const handleSaveToDB = async () => {
    if (!transcript.trim()) return;
    await onSave({
      title: title.trim() || 'Untitled Transcription',
      content: transcript.trim(),
      language: detectedLanguage,
      duration: duration || 1.0,
    });
  };

  const getLanguageBadge = (lang: string) => {
    const lower = (lang || '').toLowerCase();
    if (lower.includes('kanglish')) {
      return 'bg-purple-500/15 text-purple-300 border-purple-500/30';
    }
    if (lower.includes('kannada')) {
      return 'bg-fuchsia-500/15 text-fuchsia-300 border-fuchsia-500/30';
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
    <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur-sm flex flex-col h-full">
      {/* Header with Title input and Language Badge */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-800">
        <div className="flex-1 min-w-[200px]">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Session Title (e.g. Hinglish Standup Notes)"
            className="w-full bg-slate-950 border border-slate-750 rounded-lg px-3 py-1.5 text-sm font-semibold text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
          />
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`text-xs px-2.5 py-1 rounded-full border font-medium flex items-center gap-1.5 ${getLanguageBadge(
              detectedLanguage
            )}`}
          >
            <Languages className="w-3.5 h-3.5" />
            <span>{detectedLanguage}</span>
          </span>
        </div>
      </div>

      {/* Main Real-Time Transcription Text Box */}
      <div className="flex-1 my-4 min-h-[220px] max-h-[360px] overflow-y-auto bg-slate-950/80 rounded-xl p-4 border border-slate-800/80 text-slate-100 font-sans leading-relaxed text-base">
        {transcript ? (
          <p className="whitespace-pre-wrap">{transcript}</p>
        ) : (
          <div className="h-full flex flex-col items-center justify-center text-slate-500 gap-2">
            <Sparkles className="w-6 h-6 text-slate-600 animate-pulse" />
            <p className="text-sm">Real-time transcribed words will appear here as you speak...</p>
          </div>
        )}
      </div>

      {/* Footer Info & Action Buttons */}
      <div className="pt-3 border-t border-slate-800 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-4 text-xs text-slate-400">
          <span>
            Words: <strong className="text-slate-200">{wordCount}</strong>
          </span>
          <span>
            Characters: <strong className="text-slate-200">{charCount}</strong>
          </span>
          {duration > 0 && (
            <span>
              Duration: <strong className="text-slate-200">{duration.toFixed(1)}s</strong>
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {/* Clear */}
          <button
            onClick={() => {
              setTranscript('');
              setTitle('');
            }}
            disabled={!transcript}
            className="p-2 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg border border-slate-800 disabled:opacity-30 transition-colors"
            title="Clear text"
          >
            <Trash2 className="w-4 h-4" />
          </button>

          {/* Copy */}
          <button
            onClick={handleCopy}
            disabled={!transcript}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-slate-300 hover:text-white bg-slate-950 hover:bg-slate-800 rounded-lg border border-slate-700 disabled:opacity-30 transition-colors"
          >
            {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            <span>{copied ? 'Copied!' : 'Copy'}</span>
          </button>

          {/* Save to Relational DB */}
          <button
            onClick={handleSaveToDB}
            disabled={!transcript || isSaving}
            className="flex items-center gap-1.5 px-4 py-1.5 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 rounded-lg shadow-md shadow-indigo-600/30 disabled:opacity-40 transition-all"
          >
            <Save className="w-3.5 h-3.5" />
            <span>{isSaving ? 'Saving to DB...' : 'Save to DB'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
