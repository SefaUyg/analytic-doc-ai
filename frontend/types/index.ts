export type QueryType = "rag" | "analytics";

export interface DocumentMeta {
  filename: string;
  doc_id: string;
  chunk_count: number;
  has_tables: boolean;
  file_type: string;
  size_bytes: number;
}

export interface ChartData {
  chart_type: "bar" | "line" | "pie" | "scatter" | "heatmap" | "image";
  title: string;
  data: Record<string, unknown>[];
  x_key?: string;
  y_key?: string;
  color_key?: string;
  image_base64?: string;
}

export interface Source {
  doc_id: string;
  filename: string;
  page?: number;
  score?: number;
  excerpt: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  query_type?: QueryType;
  sources?: Source[];
  chart?: ChartData;
  analysis_code?: string;
  timestamp: Date;
  isLoading?: boolean;
}

export interface UploadResponse {
  success: boolean;
  message: string;
  document?: DocumentMeta;
}

export interface ChatRequest {
  message: string;
  doc_ids?: string[];
  pii_filter: boolean;
}

export interface ChatResponse {
  answer: string;
  query_type: QueryType;
  sources: Source[];
  chart?: ChartData;
  analysis_code?: string;
  tokens_used?: number;
}
