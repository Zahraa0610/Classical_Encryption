import type { ComponentType } from "react";

// The frontend side of the contract. Do not change these shapes.
export interface Step {
  index: number;
  title: string;
  explanation: string;
  input: string;
  output: string;
  formula?: string | null;
  state?: Record<string, string | number | number[] | number[][]> | null;
  quizzable?: boolean;
}

export interface CipherInfo { id: string; name: string; summary: string }

export interface CipherRun { ok: true; output: string; steps: Step[]; details: any }
export interface ApiError { ok: false; error: string }

export interface KeyInputProps {
  value: unknown;
  onChange: (raw: unknown) => void;
  error?: string;
}

// Default-export one of these from frontend/src/ciphers/<id>/index.ts(x).
export interface CipherUI {
  id: string; // same id as the backend module
  defaultKey: unknown;
  KeyInput: ComponentType<KeyInputProps>;
  // `text` and `mode` are optional extras (the current message and operation) so a
  // cipher can draw a live preview; existing Details components may ignore them.
  Details?: ComponentType<{ details: any; text?: string; mode?: "encrypt" | "decrypt" }>;
  extraTabs?: { label: string; Component: ComponentType }[];
}

// Default-export one of these from frontend/src/{modes,labs,tools,pages}/<name>/index.tsx.
export interface PageEntry {
  path: string;  // e.g. "/practice"
  label: string; // shown in the sidebar
  Component: ComponentType;
  order?: number;
}

export interface Attempt {
  id?: number;
  mode: "practice" | "speedtest";
  cipherId: string;
  correct: number;
  total: number;
  timeMs: number;
}

// Accounts (added by the platform core; the shapes above are unchanged).
export type Theme = "light" | "dark";
export interface User { id: number; name: string; email: string; theme: Theme }
export interface Me { ok: true; user: User | null; guest: boolean; theme: Theme | null; pendingEmail?: string | null }
// Sign up step 1 succeeded: a 6-digit code was emailed; nobody is logged in yet.
export interface PendingSignup { ok: true; pending: true; email: string; resendIn: number; expiresIn: number }
export interface AuthError extends ApiError { needsVerification?: boolean; email?: string; resendIn?: number; retryIn?: number }
