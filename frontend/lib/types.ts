/** 백엔드 응답 타입 — backend/app/schemas 와 일치 유지. */

export type UserPublic = {
  id: number;
  email: string;
  status: string;
  email_verified_at: string | null;
  created_at: string;
};

export type LoginResponse = {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: UserPublic;
};

export type IngredientPublic = {
  id: number;
  slug: string;
  name_ko: string;
  name_en: string;
  category: "vitamin" | "mineral" | "omega" | "probiotic" | "herb" | "other" | string;
  default_slot: string;
  fat_soluble: boolean;
};

export type IngredientSearchItem = IngredientPublic & {
  aliases_matched: string[];
};

export type ProductPublic = {
  id: number;
  brand: string;
  name: string;
  manufacturer: string | null;
  image_url: string | null;
  default_doses_per_day: number;
};

export type ProductDetail = ProductPublic & {
  ingredients: {
    ingredient: IngredientPublic;
    amount: string | null;
    unit: string | null;
  }[];
};

export type SupplementPublic = {
  id: number;
  custom_name: string | null;
  doses_per_day: number;
  preferred_timing: string | null;
  notes: string | null;
  product: ProductPublic | null;
  ingredients: {
    ingredient: IngredientPublic;
    amount: string | null;
    unit: string | null;
  }[];
};

export type ScheduleWarning = {
  interaction_id: string;
  severity: "info" | "warning" | "danger";
  advice_ko: string;
  source: string;
};

export type ScheduleItem = {
  id: number;
  user_supplement_id: number;
  display_name: string;
  ingredient_summary: string[];
  dose_sequence: number;
  warnings: ScheduleWarning[];
  taken_at: string | null;
};

export type ScheduleSlot = {
  key: string;
  label: string;
  time: string;
  items: ScheduleItem[];
};

export type ScheduleResponse = {
  run_id: number;
  generated_at: string;
  algorithm_version: string;
  slots: ScheduleSlot[];
  summary: {
    total_doses: number;
    conflicts: number;
    warnings: number;
  };
};

export type ProfileResponse = {
  display_name: string | null;
  breakfast_time: string;
  lunch_time: string;
  dinner_time: string;
  bedtime: string;
  stomach_sensitivity: "normal" | "sensitive" | "very_sensitive";
  timezone: string;
};
