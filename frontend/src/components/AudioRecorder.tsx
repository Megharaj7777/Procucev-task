import React, { useState, useEffect, useRef } from 'react';
import {
  Mic,
  Square,
  HelpCircle,
  Globe2,
  Upload,
  Cpu,
  CheckCircle,
  AlertTriangle,
  Loader2,
} from 'lucide-react';
import { SpeechController } from '../services/speechController';
import { testGroqConnection, transcribeAudioFile } from '../services/api';

interface AudioRecorderProps {
  onTranscriptUpdate: (text: string, isFinal: boolean, language?: string) => void;
  onRecordingComplete: (text: string, duration: number, engine: string) => void;
  activeEngine: string;
  setActiveEngine: (engine: string) => void;
  selectedLanguage: string;
  setSelectedLanguage: (lang: string) => void;
}

export const AudioRecorder: React.FC<AudioRecorderProps> = ({
  onTranscriptUpdate,
  onRecordingComplete,
  activeEngine,
  setActiveEngine,
  selectedLanguage,
  setSelectedLanguage,
}) => {
  const [isRecording, setIsRecording] = useState(false);
  const [audioLevel, setAudioLevel] = useState(0);
  const [seconds, setSeconds] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [apiStatusMsg, setApiStatusMsg] = useState<{ text: string; type: 'success' | 'error' | 'loading' } | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const controllerRef = useRef<SpeechController | null>(null);
  const timerRef = useRef<any>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    controllerRef.current = new SpeechController(
      {
        onPartial: (text, isFinal, lang) => {
          onTranscriptUpdate(text, isFinal, lang);
        },
        onError: (err) => {
          setErrorMsg(err);
        },
        onAudioLevel: (level) => {
          setAudioLevel(level);
        },
        onStateChange: (recording) => {
          setIsRecording(recording);
        },
      },
      activeEngine,
      selectedLanguage
    );

    return () => {
      if (controllerRef.current) {
        controllerRef.current.stop();
      }
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [activeEngine, selectedLanguage, onTranscriptUpdate]);

  const toggleRecording = async () => {
    setErrorMsg(null);
    if (!isRecording) {
      if (controllerRef.current) {
        controllerRef.current.setEngine(activeEngine);
        controllerRef.current.setLanguage(selectedLanguage);
        await controllerRef.current.start();
        setSeconds(0);
        timerRef.current = setInterval(() => {
          setSeconds((s) => s + 1);
        }, 1000);
      }
    } else {
      if (timerRef.current) clearInterval(timerRef.current);
      if (controllerRef.current) {
        const { duration, text } = controllerRef.current.stop();
        onRecordingComplete(text, duration, activeEngine);
      }
    }
  };

  const handleTestEngine = async () => {
    setApiStatusMsg({ text: `Testing Groq Whisper Large-v3 API connection...`, type: 'loading' });
    try {
      const res = await testGroqConnection();
      const badge = res.proxied_via ? ` (${res.proxied_via})` : '';
      setApiStatusMsg({ text: `Groq Whisper Online: ${res.message || 'Ready for inference'}${badge}`, type: 'success' });
    } catch (e: any) {
      setApiStatusMsg({ text: `Connection status: ${e.message}`, type: 'error' });
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setIsUploading(true);
    setApiStatusMsg({ text: `Uploading and transcribing "${file.name}" via ${activeEngine}...`, type: 'loading' });
    try {
      const res = await transcribeAudioFile(file, activeEngine, selectedLanguage);
      if (res.text) {
        onTranscriptUpdate(res.text, true, res.language);
        onRecordingComplete(res.text, res.duration || 1.0, res.engine || activeEngine);
        setApiStatusMsg({
          text: `Transcribed successfully (${res.language}) via ${res.engine}! Saved to DB.`,
          type: 'success'
        });
      } else {
        setApiStatusMsg({
          text: res.error || 'Transcription completed but no speech was detected.',
          type: 'error'
        });
      }
    } catch (e: any) {
      setApiStatusMsg({ text: `File transcription error: ${e.message}`, type: 'error' });
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const formatTimer = (sec: number) => {
    const mins = Math.floor(sec / 60);
    const remainingSecs = sec % 60;
    return `${mins.toString().padStart(2, '0')}:${remainingSecs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-2xl p-6 shadow-xl backdrop-blur-sm">
      {/* Controls Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-800/80">
        <div className="flex items-center gap-2">
          <Globe2 className="w-5 h-5 text-indigo-400" />
          <h2 className="font-semibold text-white text-base">Speech Recognition Engine</h2>
        </div>

        {/* Engine Switcher */}
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={activeEngine}
            onChange={(e) => setActiveEngine(e.target.value)}
            disabled={isRecording}
            className="bg-slate-950 border border-slate-700 text-slate-200 text-xs rounded-lg px-3 py-2 font-medium focus:outline-none focus:border-indigo-500 disabled:opacity-50"
          >
            <option value="whisper_groq">Whisper Open-Source (Groq Large-v3)</option>
            <option value="browser_webspeech">Browser WebSpeech (Instant Real-time)</option>
          </select>

          {/* Language Mode Selector */}
          <select
            value={selectedLanguage}
            onChange={(e) => setSelectedLanguage(e.target.value)}
            disabled={isRecording}
            className="bg-slate-950 border border-slate-700 text-slate-200 text-xs rounded-lg px-3 py-2 font-medium focus:outline-none focus:border-indigo-500 disabled:opacity-50"
          >
            <option value="kn">Kannada (ಕನ್ನಡ)</option>
            <option value="hi-en">Hinglish (Hindi + English)</option>
            <option value="hi">Hindi (हिन्दी)</option>
            <option value="en">English (Global / Indian)</option>
          </select>
        </div>
      </div>

      {/* STT Microservice Engine Verification & Audio Upload Bar */}
      <div className="mt-4 p-3 bg-slate-950/70 border border-slate-800/80 rounded-xl flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2">
          <Cpu className="w-4 h-4 text-emerald-400" />
          <span className="text-slate-300 font-medium">Groq Engine:</span>
          <button
            onClick={() => handleTestEngine()}
            className="px-2.5 py-1 rounded bg-orange-950/80 hover:bg-orange-900 text-orange-300 border border-orange-700/50 transition-colors"
          >
            Verify Groq Whisper API
          </button>
        </div>

        <div className="flex items-center gap-2">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileUpload}
            accept="audio/*"
            className="hidden"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={isUploading || isRecording}
            className="px-3 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 flex items-center gap-1.5 transition-colors disabled:opacity-50"
          >
            {isUploading ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin text-indigo-400" />
            ) : (
              <Upload className="w-3.5 h-3.5 text-slate-300" />
            )}
            <span>{isUploading ? 'Transcribing...' : 'Upload Audio File'}</span>
          </button>
        </div>
      </div>

      {/* API Verification Toast / Banner */}
      {apiStatusMsg && (
        <div
          className={`mt-2 p-2.5 rounded-lg text-xs flex items-center justify-between gap-2 border ${
            apiStatusMsg.type === 'success'
              ? 'bg-emerald-950/40 border-emerald-800/50 text-emerald-300'
              : apiStatusMsg.type === 'error'
              ? 'bg-rose-950/40 border-rose-800/50 text-rose-300'
              : 'bg-indigo-950/40 border-indigo-800/50 text-indigo-300'
          }`}
        >
          <div className="flex items-center gap-2">
            {apiStatusMsg.type === 'success' && <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />}
            {apiStatusMsg.type === 'error' && <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />}
            {apiStatusMsg.type === 'loading' && <Loader2 className="w-4 h-4 text-indigo-400 animate-spin shrink-0" />}
            <span>{apiStatusMsg.text}</span>
          </div>
          <button
            onClick={() => setApiStatusMsg(null)}
            className="text-slate-400 hover:text-slate-200 text-xs px-1"
          >
            ✕
          </button>
        </div>
      )}

      {/* Main Microphone Interaction Zone */}
      <div className="py-8 flex flex-col items-center justify-center">
        {/* Animated Pulse Rings */}
        <div className="relative flex items-center justify-center">
          {isRecording && (
            <>
              <div
                className="absolute rounded-full bg-rose-500/20 animate-ping"
                style={{
                  width: `${120 + audioLevel * 1.5}px`,
                  height: `${120 + audioLevel * 1.5}px`,
                }}
              />
              <div
                className="absolute rounded-full bg-indigo-500/25 transition-all duration-75"
                style={{
                  width: `${100 + audioLevel * 0.8}px`,
                  height: `${100 + audioLevel * 0.8}px`,
                }}
              />
            </>
          )}

          {/* Big Record Button */}
          <button
            onClick={toggleRecording}
            className={`relative z-10 w-24 h-24 rounded-full flex flex-col items-center justify-center transition-all duration-200 shadow-2xl active:scale-95 ${
              isRecording
                ? 'bg-rose-600 hover:bg-rose-500 text-white shadow-rose-600/40 ring-4 ring-rose-500/30'
                : 'bg-gradient-to-tr from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white shadow-indigo-600/40 hover:scale-105'
            }`}
          >
            {isRecording ? (
              <>
                <Square className="w-8 h-8 fill-current" />
                <span className="text-[10px] uppercase font-bold tracking-wider mt-1">Stop</span>
              </>
            ) : (
              <>
                <Mic className="w-8 h-8" />
                <span className="text-[10px] uppercase font-bold tracking-wider mt-1">Speak</span>
              </>
            )}
          </button>
        </div>

        {/* Live Status and Timer */}
        <div className="mt-6 flex flex-col items-center gap-1.5">
          <div className="flex items-center gap-2">
            <span
              className={`w-2.5 h-2.5 rounded-full ${
                isRecording ? 'bg-rose-500 animate-pulse' : 'bg-slate-600'
              }`}
            />
            <span className="font-mono text-xl font-bold tracking-wider text-slate-200">
              {formatTimer(seconds)}
            </span>
          </div>
          <p className="text-xs text-slate-400">
            {isRecording
              ? 'Listening in real-time... Speak Hindi, Kannada, English, or code-mixed sentences'
              : 'Tap microphone and start speaking'}
          </p>
        </div>

        {/* Waveform Visualizer Bars */}
        <div className="mt-4 flex items-center justify-center gap-1 h-8 w-48">
          {[...Array(16)].map((_, i) => {
            const height = isRecording
              ? Math.max(4, Math.sin((i / 16) * Math.PI) * (audioLevel * 0.6) + Math.random() * 6)
              : 4;
            return (
              <div
                key={i}
                className={`w-1 rounded-full transition-all duration-75 ${
                  isRecording ? 'bg-indigo-400' : 'bg-slate-800'
                }`}
                style={{ height: `${Math.min(32, height)}px` }}
              />
            );
          })}
        </div>
      </div>

      {/* Error alert */}
      {errorMsg && (
        <div className="mt-2 p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-300 text-xs flex items-center gap-2">
          <HelpCircle className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Example Hinglish prompts */}
      <div className="mt-4 pt-4 border-t border-slate-800/80">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Try saying a multilingual sentence:
        </span>
        <div className="mt-2 flex flex-wrap gap-2">
          <button
            onClick={() => onTranscriptUpdate("ನಮಸ್ಕಾರ, ಈ ರಿಯಲ್-ಟೈಮ್ ಆಡಿಯೋ ಟ್ರಾನ್ಸ್‌ಸ್ಕ್ರಿಪ್ಷನ್ ಸಿಸ್ಟಮ್ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ.", true, "Kannada (ಕನ್ನಡ)")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-purple-300 border border-purple-800/40 transition-colors text-left"
          >
            "ನಮಸ್ಕಾರ, ಈ ಸಿಸ್ಟಮ್ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ." (ಕನ್ನಡ)
          </button>
          <button
            onClick={() => onTranscriptUpdate("Namaste everyone, aaj hum machine learning architecture discuss karenge.", true, "Hinglish (Hindi + English)")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-slate-300 border border-slate-800 transition-colors text-left"
          >
            "Namaste everyone, aaj hum ML architecture discuss karenge." (Hinglish)
          </button>
          <button
            onClick={() => onTranscriptUpdate("Yeh project bohot important hai, we will deploy it on cloud today.", true, "Hinglish (Code-Mixed)")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-slate-300 border border-slate-800 transition-colors text-left"
          >
            "Yeh project bohot important hai, we will deploy it on cloud today." (Hinglish)
          </button>
          <button
            onClick={() => onTranscriptUpdate("नमस्ते दोस्तों, आज हम इस प्रोजेक्ट को पूरा करेंगे।", true, "Hindi")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-slate-300 border border-slate-800 transition-colors text-left"
          >
            "नमस्ते दोस्तों, आज हम इस प्रोजेक्ट को पूरा करेंगे।" (हिन्दी)
          </button>
          <button
            onClick={() => onTranscriptUpdate("We are successfully running real-time speech to text with Groq Whisper.", true, "English")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-slate-300 border border-slate-800 transition-colors text-left"
          >
            "We are successfully running real-time speech to text with Groq Whisper." (English)
          </button>
        </div>
      </div>
    </div>
  );
};

