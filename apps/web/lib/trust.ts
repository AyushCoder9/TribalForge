import type { TrustTier } from "./types";

export const TRUST_META: Record<
  TrustTier,
  { label: string; short: string; color: string; bg: string; symbol: string }
> = {
  oem: {
    label: "OEM service manual",
    short: "OEM",
    color: "text-brand",
    bg: "bg-brand/5 border-brand/30",
    symbol: "●",
  },
  regulator: {
    label: "Regulator / safety body",
    short: "REG",
    color: "text-warn",
    bg: "bg-warn/5 border-warn/30",
    symbol: "●",
  },
  vetted_expert: {
    label: "Vetted expert / tribal note",
    short: "VET",
    color: "text-success",
    bg: "bg-success/5 border-success/30",
    symbol: "●",
  },
  forum: {
    label: "Forum thread",
    short: "FORUM",
    color: "text-muted",
    bg: "bg-bg border-line",
    symbol: "○",
  },
  synth: {
    label: "Synthetic incident",
    short: "SYNTH",
    color: "text-danger",
    bg: "bg-danger/5 border-danger/30",
    symbol: "○",
  },
};
