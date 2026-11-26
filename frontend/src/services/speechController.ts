export interface SpeechRecognitionCallbacks {
  onPartial: (text: string, isFinal: boolean, language?: string) => void;
  onError: (error: string) => void;
  onAudioLevel?: (level: number) => void;
  onStateChange: (isRecording: boolean) => void;
}

export class SpeechController {
  private isRecording = false;
  private mediaStream: MediaStream | null = null;
  private mediaRecorder: MediaRecorder | null = null;
  private audioContext: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private animationFrameId: number | null = null;
  private websocket: WebSocket | null = null;
  private recognition: any = null;
  private callbacks: SpeechRecognitionCallbacks;
  private accumulatedText = '';
  private startTime = 0;
  private engine: string;
  private lang: string;

  constructor(callbacks: SpeechRecognitionCallbacks, engine: string = 'browser_webspeech', lang: string = 'hi-en') {
    this.callbacks = callbacks;
    this.engine = engine;
    this.lang = lang;
  }

  public setEngine(engine: string) {
    this.engine = engine;
  }

  public setLanguage(lang: string) {
    this.lang = lang;
  }

  public async start(): Promise<void> {
    if (this.isRecording) return;
    this.accumulatedText = '';
    this.startTime = Date.now();

    try {
      // 1. Request microphone permission and setup audio analyser for waveform
      this.mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000,
        },
      });

      this.setupAudioAnalyser(this.mediaStream);

      // 2. Start STT based on engine choice
      if (this.engine === 'browser_webspeech') {
        this.startWebSpeech();
      } else {
        await this.startWebSocketStream();
      }

      this.isRecording = true;
      this.callbacks.onStateChange(true);
    } catch (err: any) {
      console.error('Failed to start recording:', err);
      this.cleanup();
      this.callbacks.onError(err.message || 'Microphone access denied or audio device not found');
    }
  }

  public stop(): { duration: number; text: string } {
    const duration = Math.max(0.5, (Date.now() - this.startTime) / 1000);
    const finalTranscript = this.accumulatedText;

    if (this.engine === 'browser_webspeech') {
      if (this.recognition) {
        try {
          this.recognition.stop();
        } catch (e) {
          // ignore
        }
      }
    } else if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
      try {
        this.websocket.send(JSON.stringify({
          action: 'stop',
          text: finalTranscript,
          duration: duration
        }));
      } catch (e) {
        console.error('Error sending stop via websocket:', e);
      }
    }

    this.cleanup();
    this.isRecording = false;
    this.callbacks.onStateChange(false);

    return { duration, text: finalTranscript };
  }

  private setupAudioAnalyser(stream: MediaStream) {
    try {
      const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
      this.audioContext = new AudioCtx();
      const source = this.audioContext.createMediaStreamSource(stream);
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 64;
      this.analyser.smoothingTimeConstant = 0.8;
      source.connect(this.analyser);

      const bufferLength = this.analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      const checkVolume = () => {
        if (!this.analyser || !this.isRecording) return;
        this.analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < bufferLength; i++) {
          sum += dataArray[i];
        }
        const avg = sum / bufferLength;
        const normalized = Math.min(100, Math.round((avg / 255) * 100));
        if (this.callbacks.onAudioLevel) {
          this.callbacks.onAudioLevel(normalized);
        }
        this.animationFrameId = requestAnimationFrame(checkVolume);
      };

      this.animationFrameId = requestAnimationFrame(checkVolume);
    } catch (e) {
      console.warn('AudioContext analyser not supported:', e);
    }
  }

  private startWebSpeech() {
    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      this.callbacks.onError(
        'Web Speech API is not supported in this browser. Please use Chrome/Edge or select the Gemini Live backend engine.'
      );
      return;
    }

    this.recognition = new SpeechRecognition();
    this.recognition.continuous = true;
    this.recognition.interimResults = true;
    
    // Choose speech recognition language hint
    if (this.lang === 'kn') {
      this.recognition.lang = 'kn-IN'; // Pure Kannada script recognition
    } else if (this.lang === 'hi') {
      this.recognition.lang = 'hi-IN'; // Pure Hindi Devanagari recognition
    } else if (this.lang === 'kn-en') {
      // Chrome's en-IN handles Indian code-mixing (Kanglish) seamlessly without breaking
      this.recognition.lang = 'en-IN';
    } else if (this.lang === 'hi-en') {
      this.recognition.lang = 'en-IN';
    } else {
      this.recognition.lang = 'en-US';
    }

    let currentSessionText = '';

    this.recognition.onresult = (event: any) => {
      let interim = '';
      for (let i = event.resultIndex; i < event.results.length; ++i) {
        const transcriptPart = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          currentSessionText += ' ' + transcriptPart;
        } else {
          interim += transcriptPart;
        }
      }

      const fullText = (currentSessionText + ' ' + interim).trim();
      this.accumulatedText = fullText;
      this.callbacks.onPartial(fullText, false);
    };

    this.recognition.onerror = (event: any) => {
      console.warn('Speech recognition warning/error:', event.error);
      if (event.error !== 'no-speech') {
        this.callbacks.onError(`Speech recognition note: ${event.error}`);
      }
    };

    this.recognition.onend = () => {
      if (this.isRecording) {
        // Auto-restart if user has not explicitly clicked stop
        try {
          this.recognition.start();
        } catch (e) {
          // ignore
        }
      }
    };

    try {
      this.recognition.start();
    } catch (e: any) {
      this.callbacks.onError(`Speech API initialization error: ${e.message}`);
    }
  }

  private async startWebSocketStream(): Promise<void> {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    // If frontend is loaded directly from dashboard-service (port 8002), connect speech websocket directly to speech-service (port 8001)
    const targetHost = window.location.port === '8002'
      ? `${window.location.hostname}:8001`
      : window.location.host;
    const wsUrl = `${protocol}//${targetHost}/ws/transcribe?engine=${encodeURIComponent(this.engine)}&lang=${encodeURIComponent(this.lang)}`;

    return new Promise((resolve, reject) => {
      try {
        this.websocket = new WebSocket(wsUrl);

        this.websocket.onopen = () => {
          this.startMediaRecorder();
          resolve();
        };

        this.websocket.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data);
            if (data.type === 'partial' || data.type === 'final' || data.type === 'saved') {
              if (data.text) {
                this.accumulatedText = data.text;
                this.callbacks.onPartial(data.text, data.is_final || false, data.language);
              }
            }
          } catch (e) {
            console.error('Error parsing websocket message:', e);
          }
        };

        this.websocket.onerror = (err) => {
          console.error('WebSocket error:', err);
          this.callbacks.onError('WebSocket connection to transcription server failed.');
          reject(err);
        };

        this.websocket.onclose = () => {
          // Socket closed
        };
      } catch (err) {
        reject(err);
      }
    });
  }

  private startMediaRecorder() {
    if (!this.mediaStream) return;

    try {
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/webm';

      this.mediaRecorder = new MediaRecorder(this.mediaStream, {
        mimeType,
        audioBitsPerSecond: 64000,
      });

      this.mediaRecorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0 && this.websocket && this.websocket.readyState === WebSocket.OPEN) {
          this.websocket.send(event.data);
        }
      };

      // Emit chunk every 250ms for real-time streaming
      this.mediaRecorder.start(250);
    } catch (e: any) {
      console.error('Failed to start MediaRecorder:', e);
      this.callbacks.onError(`MediaRecorder error: ${e.message}`);
    }
  }

  private cleanup() {
    if (this.animationFrameId) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }

    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      try {
        this.mediaRecorder.stop();
      } catch (e) {
        // ignore
      }
      this.mediaRecorder = null;
    }

    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach((track) => track.stop());
      this.mediaStream = null;
    }

    if (this.audioContext && this.audioContext.state !== 'closed') {
      this.audioContext.close();
      this.audioContext = null;
    }

    if (this.websocket) {
      if (this.websocket.readyState === WebSocket.OPEN) {
        this.websocket.close();
      }
      this.websocket = null;
    }

    if (this.recognition) {
      try {
        this.recognition.stop();
      } catch (e) {
        // ignore
      }
      this.recognition = null;
    }
  }
}
