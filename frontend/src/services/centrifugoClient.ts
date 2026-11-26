import { Centrifuge } from 'centrifuge';

export interface DashboardEvent {
  event: 'created' | 'updated' | 'deleted';
  record?: any;
  id?: number;
}

class CentrifugoClient {
  private client: Centrifuge | null = null;
  private isConnected = false;
  private activeSubscriptions = new Map<string, any>();

  public isCentrifugoConnected(): boolean {
    return this.isConnected;
  }

  public init(wsUrl: string = 'ws://localhost:8000/connection/websocket'): void {
    if (this.client) return;

    try {
      this.client = new Centrifuge(wsUrl, {
        token: '', // Anonymous connection allowed by centrifugo_config.json
      });

      this.client.on('connecting', (ctx) => {
        console.log('Centrifugo connecting:', ctx);
      });

      this.client.on('connected', (ctx) => {
        console.log('Centrifugo connected successfully:', ctx);
        this.isConnected = true;
      });

      this.client.on('disconnected', (ctx) => {
        console.warn('Centrifugo disconnected:', ctx);
        this.isConnected = false;
      });

      this.client.on('error', (err) => {
        console.debug('Centrifugo client info/error:', err);
      });

      this.client.connect();
    } catch (err) {
      console.warn('Centrifugo initialization failed (running in fallback mode):', err);
    }
  }

  public subscribeToSession(
    sessionId: string,
    onMessage: (data: any) => void
  ): () => void {
    if (!this.client) return () => {};

    const channel = `transcriptions:${sessionId}`;
    try {
      const sub = this.client.newSubscription(channel);
      
      sub.on('publication', (ctx) => {
        if (ctx.data) {
          onMessage(ctx.data);
        }
      });

      sub.subscribe();
      this.activeSubscriptions.set(channel, sub);

      return () => {
        try {
          sub.unsubscribe();
          this.activeSubscriptions.delete(channel);
        } catch (e) {
          // ignore
        }
      };
    } catch (err) {
      console.warn(`Failed to subscribe to Centrifugo channel ${channel}:`, err);
      return () => {};
    }
  }

  public subscribeToDashboardEvents(
    onEvent: (event: DashboardEvent) => void
  ): () => void {
    if (!this.client) return () => {};

    const channel = 'dashboard:events';
    try {
      const sub = this.client.newSubscription(channel);

      sub.on('publication', (ctx) => {
        if (ctx.data) {
          onEvent(ctx.data as DashboardEvent);
        }
      });

      sub.subscribe();
      this.activeSubscriptions.set(channel, sub);

      return () => {
        try {
          sub.unsubscribe();
          this.activeSubscriptions.delete(channel);
        } catch (e) {
          // ignore
        }
      };
    } catch (err) {
      console.warn(`Failed to subscribe to Centrifugo channel ${channel}:`, err);
      return () => {};
    }
  }

  public disconnect(): void {
    if (this.client) {
      this.client.disconnect();
      this.client = null;
      this.isConnected = false;
    }
  }
}

export const centrifugoClient = new CentrifugoClient();
