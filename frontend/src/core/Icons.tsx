import type { ReactNode } from "react";

// Small inline line icons (stroke = currentColor), shared by the shell, workbench and step player.
type IconProps = { size?: number; className?: string };

function svg(children: ReactNode, { size = 18, className }: IconProps, fill = false) {
  return <svg className={className} aria-hidden="true" width={size} height={size} viewBox="0 0 24 24"
    fill={fill ? "currentColor" : "none"} stroke={fill ? "none" : "currentColor"} strokeWidth={1.8}
    strokeLinecap="round" strokeLinejoin="round">{children}</svg>;
}

export const Icon = {
  overview: (p: IconProps = {}) => svg(<><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></>, p),
  caesar: (p: IconProps = {}) => svg(<><path d="M21 12a9 9 0 1 1-3-6.7" /><path d="M21 4v5h-5" /></>, p),
  mono: (p: IconProps = {}) => svg(<><path d="M4 7h16l-3-3" /><path d="M20 17H4l3 3" /></>, p),
  affine: (p: IconProps = {}) => svg(<><path d="M15 4h-2a3 3 0 0 0-3 3v14" /><path d="M6 11h8" /></>, p),
  vigenere: (p: IconProps = {}) => svg(<><circle cx="8" cy="15" r="4" /><path d="M11 12l9-9" /><path d="M17 6l3 3" /></>, p),
  playfair: (p: IconProps = {}) => svg(<><rect x="3" y="3" width="18" height="18" rx="2" /><path d="M3 9h18M3 15h18M9 3v18M15 3v18" /></>, p),
  hill: (p: IconProps = {}) => svg(<><path d="M7 4H4v16h3" /><path d="M17 4h3v16h-3" /><path d="M9 9h.01M15 9h.01M9 15h.01M15 15h.01" strokeWidth={3} /></>, p),
  cipher: (p: IconProps = {}) => svg(<><rect x="4" y="10" width="16" height="11" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></>, p),
  practice: (p: IconProps = {}) => svg(<><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="4" /></>, p),
  timer: (p: IconProps = {}) => svg(<><circle cx="12" cy="13" r="8" /><path d="M12 9v4l2 2M10 2h4" /></>, p),
  chart: (p: IconProps = {}) => svg(<path d="M4 20V10M10 20V4M16 20v-7M2 20h20" />, p),
  divide: (p: IconProps = {}) => svg(<><path d="M5 12h14" /><circle cx="12" cy="6" r="1.5" /><circle cx="12" cy="18" r="1.5" /></>, p),
  hash: (p: IconProps = {}) => svg(<path d="M5 9h14M5 15h14M10 3 8 21M16 3l-2 18" />, p),
  users: (p: IconProps = {}) => svg(<><circle cx="9" cy="8" r="3.5" /><path d="M2 20a7 7 0 0 1 14 0M16 4.5a3.5 3.5 0 0 1 0 7M22 20a6 6 0 0 0-4-5.6" /></>, p),
  school: (p: IconProps = {}) => svg(<><path d="M2 9l10-5 10 5-10 5z" /><path d="M6 11v5c3 2.5 9 2.5 12 0v-5" /></>, p),
  help: (p: IconProps = {}) => svg(<><circle cx="12" cy="12" r="9" /><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7M12 17h.01" /></>, p),
  sun: (p: IconProps = {}) => svg(<><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></>, p),
  moon: (p: IconProps = {}) => svg(<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z" />, p),
  arrowRight: (p: IconProps = {}) => svg(<path d="M5 12h14M13 6l6 6-6 6" />, p),
  arrowDown: (p: IconProps = {}) => svg(<path d="M12 5v14M6 13l6 6 6-6" />, p),
  prev: (p: IconProps = {}) => svg(<path d="M15 6l-6 6 6 6" />, p),
  next: (p: IconProps = {}) => svg(<path d="M9 6l6 6-6 6" />, p),
  play: (p: IconProps = {}) => svg(<path d="M7 4l13 8-13 8z" />, p, true),
  pause: (p: IconProps = {}) => svg(<><rect x="6" y="4" width="4" height="16" rx="1" /><rect x="14" y="4" width="4" height="16" rx="1" /></>, p, true),
  star: (p: IconProps = {}) => svg(<path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z" />, p),
  skip: (p: IconProps = {}) => svg(<><path d="M5 5l9 7-9 7z" /><path d="M19 5v14" /></>, p),
  copy: (p: IconProps = {}) => svg(<><rect x="9" y="9" width="12" height="12" rx="2" /><path d="M5 15V5a2 2 0 0 1 2-2h10" /></>, p),
  download: (p: IconProps = {}) => svg(<path d="M12 4v12M6 10l6 6 6-6M4 20h16" />, p),
  upload: (p: IconProps = {}) => svg(<path d="M12 20V8M6 14l6-6 6 6M4 4h16" />, p),
  check: (p: IconProps = {}) => svg(<path d="M5 12l5 5 9-10" />, p),
  x: (p: IconProps = {}) => svg(<path d="M6 6l12 12M18 6 6 18" />, p),
  search: (p: IconProps = {}) => svg(<><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>, p),
  menu: (p: IconProps = {}) => svg(<path d="M4 7h16M4 12h16M4 17h16" />, p),
  sparkle: (p: IconProps = {}) => svg(<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6" />, p),
};

export type IconName = keyof typeof Icon;
