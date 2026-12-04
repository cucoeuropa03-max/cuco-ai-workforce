export type CsPlatform = "MIRAVIA" | "ALIEXPRESS";
export type CsStatus = "OPEN" | "DRAFTED" | "SENT" | "CLOSED";

export interface CsKnowledgeHit {
  id: string;
  title: string;
  text: string;
  score: number;
  scope: string | null;
}

export interface CsReply {
  id: number;
  draft_text: string | null;
  final_text: string | null;
  knowledge_hits: CsKnowledgeHit[];
  model_id: string | null;
  sent_at: string | null;
  sent_by: string | null;
  kb_sync_status: "PENDING" | "SYNCED" | "SKIPPED" | "FAILED";
  kb_document_id: string | null;
  kb_error: string | null;
  created_at: string;
}

export interface CsConversation {
  id: number;
  platform: CsPlatform;
  customer_name: string;
  customer_reference: string | null;
  order_reference: string | null;
  language: string;
  intent: string | null;
  message: string;
  status: CsStatus;
  assigned_to: string | null;
  last_activity_at: string | null;
  created_at: string;
  latest_reply: CsReply | null;
  replies?: CsReply[];
}

export interface CsStatusResponse {
  module: string;
  llm_provider: string;
  llm_mode: string;
  weknora: {
    mode: string;
    available: boolean;
    healthy: boolean;
    knowledge_base_id: string;
    write_enabled: boolean;
    auto_sync_replies: boolean;
  };
  seller_centers: Record<CsPlatform, string>;
}

export interface CsMetrics {
  conversations: number;
  open: number;
  drafted: number;
  sent: number;
  closed: number;
  synced_replies: number;
  pending_sync: number;
}
