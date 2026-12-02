export interface HealthData {
  status: string;
  app_name: string;
  version: string;
  mode: "demo" | "local_llm";
  offline_mode: boolean;
  database_ready: boolean;
}

export interface ModelStatus {
  mode: "demo" | "local_llm";
  offline_mode: boolean;
  base_model_name: string;
  base_model_path: string;
  base_model_available_locally: boolean;
  loaded: boolean;
  active_adapter: string | null;
  quantization: "none" | "4bit" | "8bit";
  device: string;
  gpu_available: boolean;
  gpu_name: string | null;
  gpu_memory_allocated_gb: number | null;
  gpu_memory_requirement_demonstrated: boolean;
  task1_adapter_available: boolean;
  task2_adapter_available: boolean;
  notes: string | null;
}

export interface AbbreviationResult {
  request_id: string;
  abbreviation: string;
  expansion: string | null;
  confidence: number | null;
  abstained: boolean;
  abstention_reason: string | null;
  status: "requires_clinician_review" | "refused_clinical_advice";
  mode_used: "demo_rule_based" | "local_llm";
  is_mock_or_demo: boolean;
  safety_warnings: string[];
  refusal_message: string | null;
}

export interface SafetySummary {
  passed: boolean;
  refused: boolean;
  warnings: string[];
  violations: string[];
  preserved_numbers: string[];
  missing_numbers: string[];
  preserved_medications: string[];
  missing_medications: string[];
  missing_warnings: string[];
}

export interface InstructionRewriteResult {
  request_id: string;
  simple_english: string;
  translated_text: string;
  target_language: "Bengali" | "Hindi";
  status: "requires_clinician_review" | "refused_clinical_advice";
  mode_used: "demo_rule_based" | "local_llm";
  is_mock_or_demo: boolean;
  safety: SafetySummary;
  refusal_message: string | null;
}

export interface DatasetEntry {
  id: string;
  name: string;
  task: string;
  source_url: string;
  version: string;
  licence: string;
  download_status: string;
  download_date: string | null;
  processing_steps: string[];
  original_records: number;
  cleaned_records: number;
  duplicates_removed: number;
  notes: string;
}
