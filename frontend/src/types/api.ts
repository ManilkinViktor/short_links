export interface LinkRead {
  id: string;
  short_code: string;
  original_url: string;
  expires_at: string | null;
  created_at: string;
  is_active: boolean;
  short_url: string;
}

export interface DayCount {
  date: string;
  count: number;
}

export interface LinkStats {
  total_clicks: number;
  unique_ips: number;
  clicks_by_day: DayCount[];
}

export interface UserRead {
  id: string;
  email: string;
  name: string;
  avatar_url: string | null;
  created_at: string;
}

export interface ValidationError {
  loc: (string | number)[];
  msg: string;
  type: string;
}

export interface ApiErrorBody {
  detail: string | ValidationError[];
}
