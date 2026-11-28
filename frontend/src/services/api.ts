import type {
  Transcription,
  TranscriptionListResponse,
  StatsResponse,
  TranscriptionCreatePayload,
  TranscriptionUpdatePayload,
} from '../types';

const API_BASE = '/api';

export async function fetchTranscriptions(params?: {
  page?: number;
  limit?: number;
  search?: string;
  language?: string;
  sort_by?: string;
  order?: string;
}): Promise<TranscriptionListResponse> {
  const query = new URLSearchParams();
  if (params?.page) query.set('page', params.page.toString());
  if (params?.limit) query.set('limit', params.limit.toString());
  if (params?.search) query.set('search', params.search);
  if (params?.language && params.language !== 'all') query.set('language', params.language);
  if (params?.sort_by) query.set('sort_by', params.sort_by);
  if (params?.order) query.set('order', params.order);

  const res = await fetch(`${API_BASE}/transcriptions?${query.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch transcriptions: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchTranscriptionById(id: number): Promise<Transcription> {
  const res = await fetch(`${API_BASE}/transcriptions/${id}`);
  if (!res.ok) {
    throw new Error(`Failed to fetch transcription ${id}: ${res.statusText}`);
  }
  return res.json();
}

export async function createTranscription(
  payload: TranscriptionCreatePayload
): Promise<Transcription> {
  const res = await fetch(`${API_BASE}/transcriptions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`Failed to create transcription: ${res.statusText}`);
  }
  return res.json();
}

export async function updateTranscription(
  id: number,
  payload: TranscriptionUpdatePayload
): Promise<Transcription> {
  const res = await fetch(`${API_BASE}/transcriptions/${id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(`Failed to update transcription ${id}: ${res.statusText}`);
  }
  return res.json();
}

export async function deleteTranscription(id: number): Promise<{ message: string; id: number }> {
  const res = await fetch(`${API_BASE}/transcriptions/${id}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    throw new Error(`Failed to delete transcription ${id}: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchStats(): Promise<StatsResponse> {
  const res = await fetch(`${API_BASE}/stats`);
  if (!res.ok) {
    throw new Error(`Failed to fetch stats: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchSTTEngines(): Promise<{ engines: any[]; default_engine: string }> {
  const res = await fetch(`${API_BASE}/stt/engines`);
  if (!res.ok) {
    throw new Error(`Failed to fetch STT engines: ${res.statusText}`);
  }
  return res.json();
}

export async function testGroqConnection(): Promise<any> {
  const res = await fetch(`${API_BASE}/stt/test-groq`, { method: 'POST' });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || 'Groq API test failed');
  }
  return data;
}

export async function transcribeAudioFile(
  file: File,
  engine: string = 'whisper_groq',
  lang: string = 'hi-en',
  title?: string
): Promise<any> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('engine', engine);
  formData.append('lang', lang);
  if (title) formData.append('title', title);
  formData.append('save_to_db', 'true');

  const res = await fetch(`${API_BASE}/transcribe`, {
    method: 'POST',
    body: formData,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || 'Audio file transcription failed');
  }
  return data;
}

export async function fetchSpeechStatus(): Promise<{
  status: 'online' | 'offline' | 'standalone';
  url?: string;
  service?: string;
  error?: string;
}> {
  try {
    const res = await fetch(`${API_BASE}/speech-status`);
    if (!res.ok) return { status: 'offline' };
    return res.json();
  } catch {
    return { status: 'offline' };
  }
}
