import type { CipherUI, PageEntry } from "./types";

// Auto-discovery: adding a folder is enough, nobody edits a shared list.
const uiModules = import.meta.glob(["../ciphers/*/index.ts", "../ciphers/*/index.tsx"], {
  eager: true,
}) as Record<string, { default: CipherUI }>;

export const cipherUIs: Record<string, CipherUI> = {};
for (const m of Object.values(uiModules)) {
  if (m.default?.id) cipherUIs[m.default.id] = m.default;
}

const pageModules = import.meta.glob(
  ["../modes/*/index.tsx", "../labs/*/index.tsx", "../tools/*/index.tsx", "../pages/*/index.tsx"],
  { eager: true }
) as Record<string, { default: PageEntry }>;

export const pages: PageEntry[] = Object.values(pageModules)
  .map((m) => m.default)
  .filter((p) => p && p.path)
  .sort((a, b) => (a.order ?? 100) - (b.order ?? 100));
