import React, { useState } from 'react';
import { createPortal } from 'react-dom';
import './WorkersPage.css';
import { QUALIFIER_SCALE } from '../utils/qualifierUtils';

interface QualifierTooltipProps {
  children: React.ReactNode;
  content: React.ReactNode;
  align?: 'center' | 'right' | 'left';
  width?: number | string;
}

export function QualifierTooltip({ children, content, align = 'center', width }: QualifierTooltipProps) {
  const [visible, setVisible] = useState(false);
  const [coords, setCoords] = useState<{ top: number; left: number; width: number }>({ top: 0, left: 0, width: 0 });

  const handleMouseEnter = (e: React.MouseEvent<HTMLElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    setCoords({
      top: rect.top,
      left: rect.left,
      width: rect.width,
    });
    setVisible(true);
  };

  const handleMouseLeave = () => {
    setVisible(false);
  };

  let leftPos = coords.left + coords.width / 2;
  let transformX = '-50%';
  if (align === 'right') {
    leftPos = coords.left + coords.width;
    transformX = '-100%';
  } else if (align === 'left') {
    leftPos = coords.left;
    transformX = '0%';
  }

  const isNearTop = coords.top < 110;
  const topPos = isNearTop ? coords.top + 30 : coords.top - 8;
  const transformY = isNearTop ? '0%' : '-100%';

  return (
    <div
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      style={{ display: 'inline-flex', alignItems: 'center', verticalAlign: 'middle', cursor: 'pointer' }}
    >
      {children}
      {visible && createPortal(
        <div
          className="wp-service-tooltip"
          style={{
            position: 'fixed',
            top: topPos,
            left: Math.max(12, leftPos),
            transform: `translate(${transformX}, ${transformY})`,
            zIndex: 99999,
            pointerEvents: 'none',
            visibility: 'visible',
            opacity: 1,
            width: width ? width : '310px',
            boxSizing: 'border-box',
          }}
        >
          {content}
        </div>,
        document.body
      )}
    </div>
  );
}

export function IcfCodeGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">WHO ICF Code Categories</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          b / d
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        ICF codes start with a prefix letter indicating the domain:
      </div>
      <div className="wp-service-tooltip-stats">
        <div><span>b — Body Functions:</span> <strong style={{ color: '#4ade80' }}>Functions</strong></div>
        <div><span>d — Activities & Participation:</span> <strong style={{ color: '#fbbf24' }}>Actions</strong></div>
      </div>
      <div className="wp-service-tooltip-elapsed" style={{ marginTop: 4, textAlign: 'left', opacity: 0.65 }}>
        Examples: b130 (Energy functions), d450 (Walking)
      </div>
    </div>
  );
}

export function QualifierHeaderGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">WHO ICF Qualifier Scale</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          0 – 4 Scale
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        Severity of impairment or functional problem:
      </div>
      <div className="wp-service-tooltip-stats">
        <div><span>0 — No impairment:</span> <strong style={{ color: 'rgba(255, 255, 255, 0.7)' }}>0–4%</strong></div>
        <div><span>1 — Mild impairment:</span> <strong style={{ color: '#4ade80' }}>5–24%</strong></div>
        <div><span>2 — Moderate impairment:</span> <strong style={{ color: '#fbbf24' }}>25–49%</strong></div>
        <div><span>3 — Severe impairment:</span> <strong style={{ color: '#fb923c' }}>50–95%</strong></div>
        <div><span>4 — Complete impairment:</span> <strong style={{ color: '#f87171' }}>96–100%</strong></div>
      </div>
    </div>
  );
}

export function JobAnalysisQualifierHeaderGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">Worker ICF Qualifier</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          Worker Impairment
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        Measures the worker's level of impairment or functional limitation for this skill (WHO ICF scale 0–4):
      </div>
      <div className="wp-service-tooltip-stats">
        <div><span>0 — No impairment:</span> <strong style={{ color: 'rgba(255, 255, 255, 0.7)' }}>0–4%</strong></div>
        <div><span>1 — Mild impairment:</span> <strong style={{ color: '#4ade80' }}>5–24%</strong></div>
        <div><span>2 — Moderate impairment:</span> <strong style={{ color: '#fbbf24' }}>25–49%</strong></div>
        <div><span>3 — Severe impairment:</span> <strong style={{ color: '#fb923c' }}>50–95%</strong></div>
        <div><span>4 — Complete impairment:</span> <strong style={{ color: '#f87171' }}>96–100%</strong></div>
        <div><span>5–6 — High / Extended impact:</span> <strong style={{ color: '#f87171' }}>Severe+</strong></div>
      </div>
    </div>
  );
}

export function JobAnalysisScoreHeaderGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">Score & Importance</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          Job Requirement
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        Measures how essential and relevant this skill or ability is for performing the specific job position (O*NET standard scale 0–100).
      </div>
    </div>
  );
}

export function JobAnalysisCriticalityHeaderGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">Criticality Score (CS)</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          Combined Impact
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        Overall criticality rating for job fit, calculated as:
      </div>
      <div className="wp-service-tooltip-stats" style={{ marginBottom: 6 }}>
        <div><strong style={{ color: '#ffffff' }}>CS = Job Importance × Worker Qualifier</strong></div>
      </div>
      <div className="wp-service-tooltip-elapsed" style={{ textAlign: 'left', opacity: 0.75 }}>
        High values indicate essential job skills where the worker has significant impairment.
      </div>
    </div>
  );
}

export function QualifierBadgeGuide({ q }: { q: number | null | undefined }) {
  if (q == null) return <div className="wp-service-tooltip-msg">No qualifier assigned</div>;
  const statusClass = q === 0 ? 'wp-service-tooltip-status--q0' : q === 1 ? 'wp-service-tooltip-status--q1' : q === 2 ? 'wp-service-tooltip-status--q2' : q === 3 ? 'wp-service-tooltip-status--q3' : 'wp-service-tooltip-status--q4';
  const info = QUALIFIER_SCALE[q];

  if (!info) {
    return (
      <div style={{ width: '100%' }}>
        <div className="wp-service-tooltip-header">
          <span className="wp-service-tooltip-title">Qualifier Level</span>
          <span className={`wp-service-tooltip-status ${statusClass}`}>
            Level {q}
          </span>
        </div>
        <div className="wp-service-tooltip-msg" style={{ fontWeight: 600, color: '#ffffff', marginBottom: 6 }}>
          Impairment Severity Level {q}
        </div>
        <div className="wp-service-tooltip-stats">
          <div><span>Skill impact:</span> <strong>High ({q})</strong></div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">Qualifier Severity</span>
        <span className={`wp-service-tooltip-status ${statusClass}`}>
          Level {q}
        </span>
      </div>
      <div className="wp-service-tooltip-msg" style={{ fontWeight: 600, color: '#ffffff', marginBottom: 8 }}>
        {info.label}
      </div>
      <div className="wp-service-tooltip-stats">
        <div><span>Capacity affected:</span> <strong>{info.percentage}</strong></div>
      </div>
    </div>
  );
}

export function SkillCategoryGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">Skill & Ability Categories</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          Domains
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        Ontology domain categorization of job capabilities:
      </div>
      <div className="wp-service-tooltip-stats">
        <div><span>Physical & Motor:</span> <strong style={{ color: '#4ade80' }}>Movement & Body</strong></div>
        <div><span>Sensory & Perceptual:</span> <strong style={{ color: '#38bdf8' }}>Vision & Perception</strong></div>
        <div><span>Cognitive & Mental:</span> <strong style={{ color: '#fbbf24' }}>Reasoning & Memory</strong></div>
        <div><span>Psychomotor & Control:</span> <strong style={{ color: '#c084fc' }}>Dexterity & Control</strong></div>
        <div><span>General Skill:</span> <strong style={{ color: 'rgba(255, 255, 255, 0.7)' }}>Core Skills</strong></div>
      </div>
    </div>
  );
}

export function OnetScoreGuide() {
  return (
    <div style={{ width: '100%' }}>
      <div className="wp-service-tooltip-header">
        <span className="wp-service-tooltip-title">O*NET Importance Score</span>
        <span className="wp-service-tooltip-status wp-service-tooltip-status--q1">
          0 – 100 Scale
        </span>
      </div>
      <div className="wp-service-tooltip-msg">
        Standardized score indicating capability importance:
      </div>
      <div className="wp-service-tooltip-stats">
        <div><span>75 – 100:</span> <strong style={{ color: '#f87171' }}>High Important</strong></div>
        <div><span>50 – 74:</span> <strong style={{ color: '#fb923c' }}>Medium Important</strong></div>
        <div><span>25 – 49:</span> <strong style={{ color: '#60a5fa' }}>Low Important</strong></div>
        <div><span>0 – 24:</span> <strong style={{ color: 'rgba(255, 255, 255, 0.7)' }}>Not Important</strong></div>
      </div>
    </div>
  );
}
