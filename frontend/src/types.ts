export type Row = Record<string, string | number | boolean | null>;

export interface Meta {
  generated_at: string;
  synthetic: boolean;
  files: string[];
}

export interface Check {
  name: string;
  status: "pass" | "fail" | "skipped";
  detail: string;
}

export interface Validation {
  checks: Check[];
  overall: "pass" | "fail" | "incomplete";
  snapshot_files: number;
}

export interface Accuracy {
  n_labeled_pairs: number;
  n_positive: number;
  auc: number | null;
  sensitivity_at_threshold: number | null;
  note: string;
}
