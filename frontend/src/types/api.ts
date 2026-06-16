export interface LinkRead {
  id: string;
  short_code: string;
  original_url: string;
  expires_at: string | null;
  created_at: string;
  short_url: string;
}

export interface ValidationError {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface ApiErrorBody {
  detail: string | ValidationError[];
}
