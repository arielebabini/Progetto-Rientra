/**
 * qualifierUtils.ts
 * ─────────────────
 * WHO ICF (International Classification of Functioning, Disability and Health)
 * Qualifier Severity Scale helper utilities and tooltips.
 */

export interface QualifierInfo {
  code: number;
  label: string;
  shortLabel: string;
  percentage: string;
  tooltip: string;
}

export const QUALIFIER_SCALE: Record<number, QualifierInfo> = {
  0: {
    code: 0,
    label: 'No impairment',
    shortLabel: 'None',
    percentage: '0–4%',
    tooltip: '0 — No impairment / problem (0–4%)',
  },
  1: {
    code: 1,
    label: 'Mild impairment',
    shortLabel: 'Mild',
    percentage: '5–24%',
    tooltip: '1 — Mild impairment / problem (5–24%)',
  },
  2: {
    code: 2,
    label: 'Moderate impairment',
    shortLabel: 'Moderate',
    percentage: '25–49%',
    tooltip: '2 — Moderate impairment / problem (25–49%)',
  },
  3: {
    code: 3,
    label: 'Severe impairment',
    shortLabel: 'Severe',
    percentage: '50–95%',
    tooltip: '3 — Severe impairment / problem (50–95%)',
  },
  4: {
    code: 4,
    label: 'Complete impairment',
    shortLabel: 'Complete',
    percentage: '96–100%',
    tooltip: '4 — Complete impairment / problem (96–100%)',
  },
};

export const QUALIFIER_HEADER_TOOLTIP =
  'WHO ICF Qualifier Scale (Impairment Severity):\n' +
  '0: No impairment (0–4%)\n' +
  '1: Mild impairment (5–24%)\n' +
  '2: Moderate impairment (25–49%)\n' +
  '3: Severe impairment (50–95%)\n' +
  '4: Complete impairment (96–100%)';

export function getQualifierTooltip(qualifier: number | null | undefined): string {
  if (qualifier === null || qualifier === undefined) return 'No qualifier assigned';
  const info = QUALIFIER_SCALE[qualifier];
  return info ? info.tooltip : `Qualifier ${qualifier}`;
}
