import React, { useState, useEffect, useRef } from 'react';
import {
  Mic,
  Square,
  HelpCircle,
  Globe2,
} from 'lucide-react';
import { SpeechController } from '../services/speechController';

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

  const controllerRef = useRef<SpeechController | null>(null);
  const timerRef = useRef<any>(null);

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
            <option value="browser_webspeech">Browser WebSpeech (Instant Real-time)</option>
            <option value="gemini">Gemini Live Multimodal STT (API)</option>
            <option value="whisper_groq">Whisper Open-Source (Groq Large-v3)</option>
          </select>

          {/* Language Mode Selector */}
          <select
            value={selectedLanguage}
            onChange={(e) => setSelectedLanguage(e.target.value)}
            disabled={isRecording}
            className="bg-slate-950 border border-slate-700 text-slate-200 text-xs rounded-lg px-3 py-2 font-medium focus:outline-none focus:border-indigo-500 disabled:opacity-50"
          >
            <option value="kn-en">Kanglish (Kannada + English)</option>
            <option value="kn">Kannada Script (ಕನ್ನಡ)</option>
            <option value="hi-en">Hinglish (Hindi + English)</option>
            <option value="hi">Hindi Script (हिन्दी)</option>
            <option value="en">English (Global / Indian)</option>
          </select>
        </div>
      </div>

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
              ? 'Listening in real-time... Speak Hindi, English, or mix both (Hinglish)'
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
            onClick={() => onTranscriptUpdate("Namaskara everyone, ee project tumba important ide, let's complete this deployment today.", true, "Kanglish (Code-Mixed)")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-purple-300 border border-purple-800/40 transition-colors text-left"
          >
            "Namaskara, ee project tumba important ide, let's complete today." (Kanglish)
          </button>
          <button
            onClick={() => onTranscriptUpdate("ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಾ? Welcome to Kannada speech transcription.", true, "Kanglish (Kannada + English)")}
            className="text-xs px-2.5 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 text-purple-300 border border-purple-800/40 transition-colors text-left"
          >
            "ನಮಸ್ಕಾರ, ನೀವು ಹೇಗಿದ್ದೀರಾ? Welcome to transcription." (ಕನ್ನಡ + Eng)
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
            "Yeh project bohot important hai, we will deploy it on cloud today."
          </button>
        </div>
      </div>
    </div>
  );
};
