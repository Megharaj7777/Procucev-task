export interface Transcription {
  id: number;
  session_id: string;
  title: string;
  content: string;
  language: string;
  language_code: string;
  duration: number;
  word_count: number;
  audio_path?: string | null;
  engine: string;
  status: string;
  notes?: string | null;
  segment_data?: any;
  created_at: string;
  updated_at: string;
}

export interface TranscriptionListResponse {
  items: Transcription[];
  total: number;
  page: number;
  limit: number;
  total_pages: number;
}

export interface StatsResponse {
  total_transcriptions: number;
  total_duration_seconds: number;
  total_words: number;
  language_counts: Record<string, number>;
  engine_counts: Record<string, number>;
  recent_activity_count: number;
}

export interface TranscriptionCreatePayload {
  title?: string;
  content: string;
  language?: string;
  language_code?: string;
  duration?: number;
  word_count?: number;
  engine?: string;
  notes?: string;
  status?: string;
}

export interface TranscriptionUpdatePayload {
  title?: string;
  content?: string;
  language?: string;
  language_code?: string;
  notes?: string;
  status?: string;
}
