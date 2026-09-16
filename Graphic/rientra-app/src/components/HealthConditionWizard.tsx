import { useState, useEffect, useMemo, useCallback, useRef, forwardRef, useImperativeHandle, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import './HealthConditionWizard.css';
import './UploadOntologyModal.css';
import {
  fetchAllIcfCodes,
  updateHealthConditions,
  type HealthCondition,
  type IcfCodeEntry,
  type HcChangeItem
} from '../api/semanticService';
import { QualifierTooltip, IcfCodeGuide, QualifierHeaderGuide } from './QualifierTooltip';

type Step = 'select' | 'review' | 'saving' | 'done';

type ParsedDescription = {
  main: string;
  inclusion: string;
  exclusion: string;
};

export interface HealthConditionWizardHandle {
  requestClose: (onProceed?: () => void) => boolean;
}

export interface HealthConditionWizardProps {
  workerId: string;
  currentConditions: HealthCondition[];
  allCoreSets: string[];   // passed in from WorkersPage (already fetched & working)
  onClose: () => void;
  onSaved: () => void;
  onStepChange?: (step: Step) => void;
}

const CheckIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="20 6 9 17 4 12"></polyline>
  </svg>
);

const MinusIcon = () => (
  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
    <line x1="5" y1="12" x2="19" y2="12"></line>
  </svg>
);

const CloseIcon = () => (
  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18"></line>
    <line x1="6" y1="6" x2="18" y2="18"></line>
  </svg>
);

const FilterIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
  </svg>
);

const ChevronDownIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="6 9 12 15 18 9"></polyline>
  </svg>
);

const RowExpanderIcon = ({ expanded }: { expanded: boolean }) => (
  <span className={`hc-row-expander-arrow${expanded ? ' is-expanded' : ''}`} aria-hidden="true">
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="6 9 12 15 18 9"></polyline>
    </svg>
  </span>
);

const ArrowRightIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="5" y1="12" x2="19" y2="12"></line>
    <polyline points="12 5 19 12 12 19"></polyline>
  </svg>
);

const SmallXIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18"></line>
    <line x1="6" y1="6" x2="18" y2="18"></line>
  </svg>
);

const SearchIcon = () => (
  <img src="./Search.png" alt="Search" className="hc-search-icon-img" />
);

const ArrowDownIcon = () => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="12" y1="5" x2="12" y2="19" />
    <polyline points="5 12 12 19 19 12" />
  </svg>
);

function parseConditionDescription(description: string): ParsedDescription {
  const normalized = (description || '').replace(/\r\n/g, '\n').trim();
  if (!normalized) return { main: '', inclusion: '', exclusion: '' };

  const inclusionMatch = normalized.match(/\bInclusions?:/i);
  const exclusionMatch = normalized.match(/\bExclusions?:/i);

  const firstMarkerIndex = [inclusionMatch?.index, exclusionMatch?.index]
    .filter((index): index is number => index != null)
    .sort((a, b) => a - b)[0];

  const main = (firstMarkerIndex == null ? normalized : normalized.slice(0, firstMarkerIndex)).trim();

  let inclusion = '';
  if (inclusionMatch?.index != null) {
    const start = inclusionMatch.index + inclusionMatch[0].length;
    const end = exclusionMatch?.index != null && exclusionMatch.index > inclusionMatch.index
      ? exclusionMatch.index
      : normalized.length;
    inclusion = normalized.slice(start, end).trim();
  }

  let exclusion = '';
  if (exclusionMatch?.index != null) {
    const start = exclusionMatch.index + exclusionMatch[0].length;
    exclusion = normalized.slice(start).trim();
  }

  return { main, inclusion, exclusion };
}

const HealthConditionWizard = forwardRef<HealthConditionWizardHandle, HealthConditionWizardProps>(function HealthConditionWizard(
  { workerId, currentConditions, allCoreSets, onClose, onSaved, onStepChange }: HealthConditionWizardProps,
  ref
) {
  const [step, setStep] = useState<Step>('select');
  const [allIcfCodes, setAllIcfCodes] = useState<IcfCodeEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [reviewSearch, setReviewSearch] = useState('');
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const [isReviewSearchFocused, setIsReviewSearchFocused] = useState(false);
  const [coreSetFilterOpen, setCoreSetFilterOpen] = useState(false);
  const [wizardSelectedCoreSets, setWizardSelectedCoreSets] = useState<string[]>([]);
  const [categoryFilterOpen, setCategoryFilterOpen] = useState(false);
  const [selectedCategories, setSelectedCategories] = useState<string[]>([]);
  const [expandedReviewCode, setExpandedReviewCode] = useState<string | null>(null);
  const [showScrollToast, setShowScrollToast] = useState(false);
  const [showMissingValueToast, setShowMissingValueToast] = useState(false);
  const [showSavedToast, setShowSavedToast] = useState(false);
  const [showDiscardPopup, setShowDiscardPopup] = useState(false);
  const [validationAttempted, setValidationAttempted] = useState(false);
  const [pendingProceedCallback, setPendingProceedCallback] = useState<(() => void) | null>(null);
  const [scrollToastDismissedStep, setScrollToastDismissedStep] = useState<Step | null>(null);
  const coreSetFilterRef = useRef<HTMLDivElement>(null);
  const categoryFilterRef = useRef<HTMLDivElement>(null);
  const selectScrollRef = useRef<HTMLDivElement>(null);
  const reviewScrollRef = useRef<HTMLDivElement>(null);

  // Each category maps a display label to the ICF code first-character prefix.
  // The filter state stores prefixes ('b', 'd', …) — never label strings.
  const CATEGORIES = [
    { label: 'Body Functions', prefix: 'b' },
    { label: 'Activities and Participation', prefix: 'd' },
  ];

  // Set of icf_codes that are checked (including currently assigned + newly selected)
  const [selectedCodes, setSelectedCodes] = useState<Set<string>>(() => {
    return new Set((currentConditions || []).map(c => c.icf_code));
  });

  // Map of icf_code -> new qualifier assigned in Step 2. Defaulting to null.
  const [assignedQualifiers, setAssignedQualifiers] = useState<Record<string, number | null>>(() => {
    const initialQuals: Record<string, number | null> = {};
    (currentConditions || []).forEach(c => {
      if (!(c.icf_code in initialQuals)) {
        const q = c.bf_qualifier ?? c.ap1_qualifier ?? null;
        initialQuals[c.icf_code] = q;
      }
    });
    return initialQuals;
  });

  useEffect(() => {
    onStepChange?.(step);
  }, [onStepChange, step]);

  useEffect(() => {
    setScrollToastDismissedStep(null);
    setShowScrollToast(false);
    setShowMissingValueToast(false);
  }, [step]);

  useEffect(() => {
    const hasOpenFilter = coreSetFilterOpen || categoryFilterOpen;
    if (!hasOpenFilter) return;

    function handleClickOutside(event: MouseEvent) {
      const target = event.target as Node;

      if (coreSetFilterOpen && coreSetFilterRef.current && !coreSetFilterRef.current.contains(target)) {
        setCoreSetFilterOpen(false);
      }

      if (categoryFilterOpen && categoryFilterRef.current && !categoryFilterRef.current.contains(target)) {
        setCategoryFilterOpen(false);
      }
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setCoreSetFilterOpen(false);
        setCategoryFilterOpen(false);
      }
    }

    document.addEventListener('mousedown', handleClickOutside);
    document.addEventListener('keydown', handleKeyDown);

    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [coreSetFilterOpen, categoryFilterOpen]);

  useEffect(() => {
    const hasOpenToast = showScrollToast || showMissingValueToast || showSavedToast;
    if (!hasOpenToast) return;

    function handleGlobalClick() {
      setShowScrollToast(false);
      setShowMissingValueToast(false);
      setShowSavedToast(false);
      if (showScrollToast) {
        setScrollToastDismissedStep(step);
      }
    }

    // Delay attaching to prevent the event that opened the toast from immediately closing it
    const timer = setTimeout(() => {
      document.addEventListener('mousedown', handleGlobalClick);
    }, 50);

    return () => {
      clearTimeout(timer);
      document.removeEventListener('mousedown', handleGlobalClick);
    };
  }, [showScrollToast, showMissingValueToast, showSavedToast, step]);

  useEffect(() => {
    // initialize selectedCodes with worker's current conditions
    const current = new Set(currentConditions.map(c => c.icf_code));
    setSelectedCodes(current);

    // initialize qualifiers
    const initialQuals: Record<string, number | null> = {};
    currentConditions.forEach(c => {
      if (!(c.icf_code in initialQuals)) {
        const q = c.bf_qualifier ?? c.ap1_qualifier ?? null;
        initialQuals[c.icf_code] = q;
      }
    });
    setAssignedQualifiers(initialQuals);

    fetchAllIcfCodes()
      .then(codes => {
        setAllIcfCodes(codes);
        setError(null);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [currentConditions]);

  const normalizedIcfCodes = useMemo(() => {
    const byCode = new Map<string, IcfCodeEntry>();

    allIcfCodes.forEach(code => {
      const existing = byCode.get(code.icf_code);
      if (!existing) {
        byCode.set(code.icf_code, {
          ...code,
          description: code.description || '',
          core_sets: [...new Set(code.core_sets || [])],
        });
        return;
      }

      byCode.set(code.icf_code, {
        ...existing,
        icf_name: existing.icf_name || code.icf_name,
        description: existing.description || code.description || '',
        category: existing.category !== 'Other' ? existing.category : code.category,
        core_sets: [...new Set([...(existing.core_sets || []), ...(code.core_sets || [])])],
      });
    });

    return Array.from(byCode.values()).sort((a, b) => a.icf_code.localeCompare(b.icf_code));
  }, [allIcfCodes]);

  // Derive unique core sets from allCoreSets prop, full catalogue and current conditions
  const effectiveCoreSets = useMemo(() => {
    const set = new Set<string>();
    (allCoreSets || []).forEach(cs => { if (cs && cs.trim()) set.add(cs.trim()); });
    (allIcfCodes || []).forEach(c => { (c.core_sets || []).forEach(cs => { if (cs && cs.trim()) set.add(cs.trim()); }); });
    (currentConditions || []).forEach(c => { (c.core_sets || []).forEach(cs => { if (cs && cs.trim()) set.add(cs.trim()); }); });
    return Array.from(set).sort((a, b) => a.localeCompare(b));
  }, [allCoreSets, allIcfCodes, currentConditions]);

  const currentConditionMap = useMemo(() => {
    const map = new Map<string, HealthCondition>();
    for (const c of currentConditions || []) {
      if (!map.has(c.icf_code)) {
        map.set(c.icf_code, c);
      }
    }
    return map;
  }, [currentConditions]);

  const currentSet = useMemo(() => new Set(currentConditionMap.keys()), [currentConditionMap]);

  const getPreviousQualifier = useCallback((icfCode: string) => {
    const currentCondition = currentConditionMap.get(icfCode);
    if (!currentCondition) return null;
    return currentCondition.bf_qualifier ?? currentCondition.ap1_qualifier ?? null;
  }, [currentConditionMap]);

  const hasQualifierChanged = useCallback((icfCode: string) => {
    const previousQualifier = getPreviousQualifier(icfCode);
    const nextQualifier = assignedQualifiers[icfCode] ?? null;
    if (previousQualifier === null || nextQualifier === null) return false;
    return previousQualifier !== nextQualifier;
  }, [getPreviousQualifier, assignedQualifiers]);

  const addedCount = useMemo(() => {
    let count = 0;
    for (const code of selectedCodes) {
      if (!currentSet.has(code)) count++;
    }
    return count;
  }, [selectedCodes, currentSet]);

  const removedCount = useMemo(() => {
    let count = 0;
    for (const code of currentSet) {
      if (!selectedCodes.has(code)) count++;
    }
    return count;
  }, [selectedCodes, currentSet]);

  const editedCount = useMemo(() => {
    if (step === 'select') return 0;
    let count = 0;
    for (const code of currentSet) {
      if (selectedCodes.has(code) && hasQualifierChanged(code)) {
        count++;
      }
    }
    return count;
  }, [step, currentSet, selectedCodes, hasQualifierChanged]);

  const changeSummaryText = useMemo(() => {
    const parts: string[] = [];
    if (removedCount > 0) parts.push(`${removedCount} remove`);
    if (editedCount > 0) parts.push(`${editedCount} edit`);
    if (addedCount > 0) parts.push(`${addedCount} add`);
    return parts.join(' ');
  }, [removedCount, editedCount, addedCount]);

  const filteredCodes = useMemo(() => {
    const q = search.toLowerCase();
    const matchesText = (c: IcfCodeEntry) =>
      c.icf_code.toLowerCase().includes(q) ||
      c.icf_name.toLowerCase().includes(q) ||
      (c.core_sets || []).join(' ').toLowerCase().includes(q);
    const matchesFilter = (c: IcfCodeEntry) =>
      wizardSelectedCoreSets.length === 0 ||
      wizardSelectedCoreSets.every(cs => (c.core_sets || []).includes(cs));
    // selectedCategories holds ICF prefix chars ('b', 'd', …) — check directly against icf_code.
    const matchesCategory = (c: IcfCodeEntry) =>
      selectedCategories.length === 0 ||
      selectedCategories.includes(c.icf_code.toLowerCase().charAt(0));
    return normalizedIcfCodes.filter(c => matchesText(c) && matchesFilter(c) && matchesCategory(c));
  }, [normalizedIcfCodes, search, wizardSelectedCoreSets, selectedCategories]);

  const toggleSelection = (code: string) => {
    const next = new Set(selectedCodes);
    if (next.has(code)) {
      next.delete(code);
    } else {
      next.add(code);
      // explicit missing qualifier logic
      setAssignedQualifiers(prev => ({ ...prev, [code]: null }));
    }
    setSelectedCodes(next);
  };

  const handleQualifierSelect = (code: string, q: number) => {
    setAssignedQualifiers(prev => ({ ...prev, [code]: q }));
  };

  const hasUnsavedChanges = useCallback(() => {
    const currentMap = new Map(currentConditions.map(c => [c.icf_code, c]));
    for (const c of currentConditions) {
      if (!selectedCodes.has(c.icf_code)) return true;
    }
    for (const code of Array.from(selectedCodes)) {
      if (!currentMap.has(code)) return true;
      const oldQual = currentMap.get(code)?.bf_qualifier ?? currentMap.get(code)?.ap1_qualifier ?? null;
      const newQual = assignedQualifiers[code] ?? null;
      if (oldQual !== newQual) return true;
    }
    return false;
  }, [currentConditions, selectedCodes, assignedQualifiers]);

  useImperativeHandle(ref, () => ({
    requestClose: (onProceed?: () => void) => {
      if (step !== 'saving' && step !== 'done' && hasUnsavedChanges()) {
        setPendingProceedCallback(() => onProceed || null);
        setShowDiscardPopup(true);
        return false;
      } else {
        onClose();
        if (onProceed) onProceed();
        return true;
      }
    }
  }), [step, hasUnsavedChanges, onClose]);

  const handleCloseClick = () => {
    if (step !== 'saving' && step !== 'done' && hasUnsavedChanges()) {
      setPendingProceedCallback(null);
      setShowDiscardPopup(true);
    } else {
      onClose();
    }
  };

  const handleConfirm = async () => {
    if (step === 'select') {
      setStep('review');
      setValidationAttempted(false);
      return;
    }

    if (step === 'review') {
      const hasMissing = Array.from(selectedCodes).some(code => assignedQualifiers[code] == null);
      const hasMissingNewCodeValue = Array.from(selectedCodes).some(code => !currentSet.has(code) && assignedQualifiers[code] == null);
      if (hasMissing) {
        setValidationAttempted(true);
        setShowMissingValueToast(hasMissingNewCodeValue);
        setTimeout(() => {
          const container = document.querySelector('.hc-wizard-review-container');
          const firstErrorEl = document.querySelector('.hc-row-error');
          if (container && firstErrorEl) {
            const containerRect = container.getBoundingClientRect();
            const elRect = firstErrorEl.getBoundingClientRect();
            const offsetTop = container.scrollTop + (elRect.top - containerRect.top) - (containerRect.height / 2) + (elRect.height / 2);
            container.scrollTo({ top: offsetTop, behavior: 'smooth' });
          }
        }, 0);
        return;
      }

      setStep('saving');
      setError(null);

      // Build changes payload
      const currentMap = new Map(currentConditions.map(c => [c.icf_code, c]));
      const changes: HcChangeItem[] = [];

      // Find removals (was in current, but not in selected)
      for (const code of currentSet) {
        if (!selectedCodes.has(code)) {
          changes.push({ icf_code: code, action: 'remove', qualifier: null });
        }
      }

      // Find adds and modifies (in selected)
      for (const code of Array.from(selectedCodes)) {
        const isNew = !currentMap.has(code);
        const oldQual = currentMap.get(code)?.bf_qualifier ?? currentMap.get(code)?.ap1_qualifier ?? null;
        const newQual = assignedQualifiers[code] ?? null;

        if (isNew) {
          if (newQual !== null) {
            changes.push({ icf_code: code, action: 'add', qualifier: newQual });
          }
        } else if (oldQual !== newQual && newQual !== null) {
          changes.push({ icf_code: code, action: 'modify', qualifier: newQual });
        }
      }

      if (changes.length === 0) {
        // Nothing to do
        onSaved();
        onClose();
        return;
      }

      try {
        await updateHealthConditions(workerId, changes);
        onClose();
        onSaved();
      } catch (err: any) {
        setError(err.message || 'Failed to save changes.');
        setStep('review');
      }
    }
  };

  // Groups for review step
  const reviewSearchQuery = reviewSearch.toLowerCase();
  const filterReview = (c: { icf_code: string; icf_name?: string }) => {
    if (!reviewSearchQuery) return true;
    return c.icf_code.toLowerCase().includes(reviewSearchQuery) || (c.icf_name || '').toLowerCase().includes(reviewSearchQuery);
  };

  const getReviewDescription = (icfCode: string) => {
    const currentDescription = currentConditions.find(x => x.icf_code === icfCode)?.description;
    const catalogDescription = normalizedIcfCodes.find(x => x.icf_code === icfCode)?.description;
    return currentDescription || catalogDescription || '';
  };

  const toggleReviewExpansion = (icfCode: string) => {
    setExpandedReviewCode(prev => prev === icfCode ? null : icfCode);
  };

  const toModify = normalizedIcfCodes.filter(c => currentSet.has(c.icf_code) && selectedCodes.has(c.icf_code) && filterReview(c));
  const toAdd = normalizedIcfCodes.filter(c => !currentSet.has(c.icf_code) && selectedCodes.has(c.icf_code) && filterReview(c));
  const toRemove = currentConditions.filter(c => !selectedCodes.has(c.icf_code) && filterReview(c));

  useEffect(() => {
    const activeContainer = step === 'select'
      ? selectScrollRef.current
      : step === 'review'
        ? reviewScrollRef.current
        : null;

    if (!activeContainer || scrollToastDismissedStep === step) {
      setShowScrollToast(false);
      return;
    }

    const updateScrollToast = () => {
      const hasOverflow = activeContainer.scrollHeight - activeContainer.clientHeight > 8;
      const hasMoreBelow = activeContainer.scrollTop + activeContainer.clientHeight < activeContainer.scrollHeight - 8;
      setShowScrollToast(hasOverflow && hasMoreBelow);
    };

    updateScrollToast();
    activeContainer.addEventListener('scroll', updateScrollToast);
    window.addEventListener('resize', updateScrollToast);

    return () => {
      activeContainer.removeEventListener('scroll', updateScrollToast);
      window.removeEventListener('resize', updateScrollToast);
    };
  }, [
    step,
    loading,
    filteredCodes.length,
    toModify.length,
    toAdd.length,
    toRemove.length,
    expandedReviewCode,
    scrollToastDismissedStep,
  ]);

  useEffect(() => {
    if (!showSavedToast) return;
    const timer = window.setTimeout(() => setShowSavedToast(false), 2200);
    return () => window.clearTimeout(timer);
  }, [showSavedToast]);


  return (
    <div className="hc-wizard-overlay">
      <div className="hc-wizard-modal">
        {/* Header */}
        <div className="hc-wizard-header">
          <div>
            <h2 className="hc-wizard-title">
              {step === 'select' ? 'Choose New Codes' : 'Review & Qualifiers'}
            </h2>
            <p className="hc-wizard-subtitle">
              {step === 'select'
                ? 'Select additional codes to define the condition of the worker.'
                : 'Select the qualifier number regarding each ICF code.'
              }
            </p>
          </div>
          <button className="hc-wizard-close-btn" onClick={handleCloseClick}><CloseIcon /></button>
        </div>

        {/* Content */}
        <div className="hc-wizard-content">
          {error && (
            <div className="hc-wizard-error">
              ⚠ {error}
            </div>
          )}

          {step === 'select' && (
            <>
              <div className="hc-wizard-toolbar">
                <div className="hc-search-wrapper">
                  <span className="hc-search-icon"><SearchIcon /></span>
                  <input
                    type="text"
                    className="hc-search-input"
                    placeholder="Search..."
                    value={search}
                    onChange={e => setSearch(e.target.value)}
                    onFocus={() => setIsSearchFocused(true)}
                    onBlur={() => setIsSearchFocused(false)}
                  />
                  {search.length > 0 ? (
                    <span className="hc-search-action-icon" onMouseDown={(e) => { e.preventDefault(); setSearch(''); }}>
                      <SmallXIcon />
                    </span>
                  ) : isSearchFocused ? (
                    <span className="hc-search-action-icon">
                      <ArrowRightIcon />
                    </span>
                  ) : null}
                </div>

                {/* Filters Group */}
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: 'var(--text-muted)', fontSize: '0.8rem', fontWeight: 500 }}>
                    <FilterIcon /> Filters:
                  </div>

                  {/* Core Set filter */}
                  <div ref={coreSetFilterRef} style={{ position: 'relative' }}>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (!coreSetFilterOpen) setCategoryFilterOpen(false);
                        setCoreSetFilterOpen(v => !v);
                      }}
                      className={`hc-filter-btn ${coreSetFilterOpen || wizardSelectedCoreSets.length > 0 ? 'active' : ''}`}
                      title="Filter by Core Set"
                    >
                      Core Set
                      {wizardSelectedCoreSets.length > 0 && (
                        <span style={{
                          background: '#ffffff', color: '#0f2233', borderRadius: '99px',
                          fontSize: '0.7rem', fontWeight: 700, padding: '1px 7px',
                        }}>{wizardSelectedCoreSets.length}</span>
                      )}
                      <ChevronDownIcon />
                    </button>

                    {coreSetFilterOpen && (
                      <div style={{
                        position: 'absolute', top: 'calc(100% + 6px)', left: 0, zIndex: 50,
                        minWidth: 260, maxHeight: 320, overflowY: 'auto',
                        background: '#1a2e4a',
                        border: '1px solid rgba(255,255,255,0.12)',
                        borderRadius: 10,
                        boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
                        padding: '6px 0',
                      }}>
                        {/* Header */}
                        <div style={{ padding: '6px 14px 4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'rgba(255,255,255,0.45)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Filter by Core Set</span>
                          {wizardSelectedCoreSets.length > 0 && (
                            <button
                              onClick={() => setWizardSelectedCoreSets([])}
                              style={{ background: 'none', border: 'none', color: '#ffffff', cursor: 'pointer', fontSize: '0.75rem', padding: 0 }}
                            >Clear all</button>
                          )}
                        </div>
                        <div style={{ height: 1, background: 'rgba(255,255,255,0.08)', margin: '4px 0' }} />

                        {effectiveCoreSets.length === 0 ? (
                          <div style={{ padding: '10px 14px', color: 'rgba(255,255,255,0.35)', fontSize: '0.82rem' }}>No core sets available</div>
                        ) : (
                          effectiveCoreSets.map(cs => {
                            const checked = wizardSelectedCoreSets.includes(cs);
                            return (
                              <button
                                key={cs}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  setWizardSelectedCoreSets(prev =>
                                    checked ? prev.filter(x => x !== cs) : [...prev, cs]
                                  );
                                }}
                                style={{
                                  display: 'flex', alignItems: 'center',
                                  gap: 10, width: '100%', padding: '8px 14px',
                                  cursor: 'pointer', transition: 'background 0.15s',
                                  fontSize: '0.83rem', color: 'var(--text-base)',
                                  boxSizing: 'border-box',
                                  background: 'transparent',
                                  border: 'none',
                                  textAlign: 'left',
                                  fontFamily: 'inherit',
                                  outline: 'none',
                                }}
                                onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.06)')}
                                onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
                              >
                                <span style={{
                                  width: 16, height: 16, borderRadius: 4, flexShrink: 0,
                                  border: `2px solid ${checked ? '#ffffff' : 'rgba(255,255,255,0.3)'}`,
                                  background: 'transparent',
                                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                                  transition: 'all 0.15s',
                                  pointerEvents: 'none',
                                }}>
                                  {checked && (
                                    <svg width="10" height="10" viewBox="0 0 12 12" fill="none">
                                      <polyline points="2 6 5 9 10 3" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                                    </svg>
                                  )}
                                </span>
                                {cs}
                              </button>
                            );
                          })
                        )}
                      </div>
                    )}
                  </div>

                  {/* Category filter */}
                  <div ref={categoryFilterRef} style={{ position: 'relative' }}>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (!categoryFilterOpen) setCoreSetFilterOpen(false);
                        setCategoryFilterOpen(v => !v);
                      }}
                      className={`hc-filter-btn ${categoryFilterOpen || selectedCategories.length > 0 ? 'active' : ''}`}
                      title="Filter by Category"
                    >
                      Category
                      {selectedCategories.length > 0 && (
                        <span style={{
                          background: '#ffffff', color: '#0f2233', borderRadius: '99px',
                          fontSize: '0.7rem', fontWeight: 700, padding: '1px 7px',
                        }}>{selectedCategories.length}</span>
                      )}
                      <ChevronDownIcon />
                    </button>

                    {categoryFilterOpen && (
                      <div style={{
                        position: 'absolute', top: 'calc(100% + 6px)', left: 0, zIndex: 50,
                        minWidth: 240, maxHeight: 320, overflowY: 'auto',
                        background: '#1a2e4a',
                        border: '1px solid rgba(255,255,255,0.12)',
                        borderRadius: 10,
                        boxShadow: '0 8px 32px rgba(0,0,0,0.4)',
                        padding: '6px 0',
                      }}>
                        {/* Header */}
                        <div style={{ padding: '6px 14px 4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'rgba(255,255,255,0.45)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>Filter by Category</span>
                          {selectedCategories.length > 0 && (
                            <button
                              onClick={() => setSelectedCategories([])}
                              style={{ background: 'none', border: 'none', color: '#ffffff', cursor: 'pointer', fontSize: '0.75rem', padding: 0 }}
                            >Clear all</button>
                          )}
                        </div>
                        <div style={{ height: 1, background: 'rgba(255,255,255,0.08)', margin: '4px 0' }} />

                        {CATEGORIES.map(({ label, prefix }) => {
                          const checked = selectedCategories.includes(prefix);
                          return (
                            <button
                              key={prefix}
                              onClick={(e) => {
                                e.stopPropagation();
                                setSelectedCategories(prev =>
                                  checked ? prev.filter(x => x !== prefix) : [...prev, prefix]
                                );
                              }}
                              style={{
                                display: 'flex', alignItems: 'center',
                                gap: 10, width: '100%', padding: '8px 14px',
                                cursor: 'pointer', transition: 'background 0.15s',
                                fontSize: '0.83rem', color: 'var(--text-base)',
                                boxSizing: 'border-box',
                                background: 'transparent',
                                border: 'none',
                                textAlign: 'left',
                                fontFamily: 'inherit',
                                outline: 'none',
                              }}
                              onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.06)')}
                              onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
                            >
                              <span style={{
                                width: 16, height: 16, borderRadius: 4, flexShrink: 0,
                                border: `2px solid ${checked ? '#ffffff' : 'rgba(255,255,255,0.3)'}`,
                                background: 'transparent',
                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                transition: 'all 0.15s',
                                pointerEvents: 'none',
                              }}>
                                {checked && (
                                  <svg width="10" height="10" viewBox="0 0 12 12" fill="none">
                                    <polyline points="2 6 5 9 10 3" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                                  </svg>
                                )}
                              </span>
                              {label}
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                </div>
              </div>

              <div ref={selectScrollRef} className="hc-wizard-table-container">
                {loading ? (
                  <div className="hc-wizard-loading">Loading ICF codes...</div>
                ) : (
                  <table className="hc-wizard-table">
                    <thead>
                      <tr>
                        <th style={{ width: 50 }}><CheckIcon /></th>
                        <th style={{ width: 110 }}>ICF Code</th>
                        <th style={{ width: '25%' }}>Code Name</th>
                        <th style={{ width: 140, textAlign: 'center' }}>Status</th>
                        <th style={{ width: '18%' }}>Category</th>
                        <th style={{ width: 'auto' }}>Core Set</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredCodes.map(c => {
                        const isCurrent = currentSet.has(c.icf_code);
                        const isChecked = selectedCodes.has(c.icf_code);
                        const isNewAddition = !isCurrent && isChecked;
                        const isMarkedForRemoval = isCurrent && !isChecked;

                        let rowClass = '';
                        if (isNewAddition) rowClass = 'hc-row-added';
                        else if (isMarkedForRemoval) rowClass = 'hc-row-removed';
                        else if (isChecked) rowClass = 'selected-row';

                        return (
                          <tr
                            key={c.icf_code}
                            onClick={() => toggleSelection(c.icf_code)}
                            className={rowClass}
                          >
                            <td>
                              <div className={`hc-checkbox ${isChecked ? 'checked' : ''} ${isNewAddition ? 'hc-checkbox-added' : ''} ${isMarkedForRemoval ? 'hc-checkbox-removed' : ''}`}>
                                {isChecked && <CheckIcon />}
                                {isMarkedForRemoval && <MinusIcon />}
                              </div>
                            </td>
                            <td className="hc-table-code">{c.icf_code}</td>
                            <td>{c.icf_name || '—'}</td>
                            <td className="hc-table-status-cell">
                              {isNewAddition && (
                                <span className="hc-status-badge hc-badge-add">New addition</span>
                              )}
                              {isMarkedForRemoval && (
                                <span className="hc-status-badge hc-badge-remove">For removal</span>
                              )}
                              {!isNewAddition && !isMarkedForRemoval && (
                                <span className="hc-status-dash">—</span>
                              )}
                            </td>
                            <td className="hc-table-category">{c.category}</td>
                            <td className="hc-table-category" style={{ fontSize: '0.75rem', opacity: 0.8 }}>{(c.core_sets || []).join(', ') || '—'}</td>
                          </tr>
                        );
                      })}
                      {filteredCodes.length === 0 && (
                        <tr><td colSpan={6} className="hc-table-empty">No codes found</td></tr>
                      )}
                    </tbody>
                  </table>
                )}
              </div>
            </>
          )}

          {step === 'review' && (
            <>
              <div className="hc-wizard-toolbar">
                <div className="hc-search-wrapper">
                  <span className="hc-search-icon"><SearchIcon /></span>
                  <input
                    type="text"
                    className="hc-search-input"
                    placeholder="Search..."
                    value={reviewSearch}
                    onChange={e => setReviewSearch(e.target.value)}
                    onFocus={() => setIsReviewSearchFocused(true)}
                    onBlur={() => setIsReviewSearchFocused(false)}
                  />
                  {reviewSearch.length > 0 ? (
                    <span className="hc-search-action-icon" onMouseDown={(e) => { e.preventDefault(); setReviewSearch(''); }}>
                      <SmallXIcon />
                    </span>
                  ) : isReviewSearchFocused ? (
                    <span className="hc-search-action-icon">
                      <ArrowRightIcon />
                    </span>
                  ) : null}
                </div>
              </div>
              <div ref={reviewScrollRef} className="hc-wizard-review-container">

                {toModify.length > 0 && (
                  <div className="hc-review-group">
                    <div className="hc-review-table-wrapper">
                      <ReviewTableHeader />
                      {toModify.map(c => {
                        const prevQ = getPreviousQualifier(c.icf_code);
                        const showPrevious = hasQualifierChanged(c.icf_code);
                        const isExpanded = expandedReviewCode === c.icf_code;
                        const description = getReviewDescription(c.icf_code);
                        const parsedDescription = parseConditionDescription(description);
                        return (
                          <ReviewExpandableRow
                            key={c.icf_code}
                            icfCode={c.icf_code}
                            icfName={c.icf_name}
                            description={description}
                            parsedDescription={parsedDescription}
                            isExpanded={isExpanded}
                            isError={validationAttempted && assignedQualifiers[c.icf_code] == null}
                            statusBadge={
                              showPrevious ? (
                                <span className="hc-status-badge hc-badge-modify">Modified</span>
                              ) : (
                                <span className="hc-status-dash">—</span>
                              )
                            }
                            qualifierContent={(
                              <QualifierSelector
                                val={assignedQualifiers[c.icf_code] ?? null}
                                onChange={(q) => handleQualifierSelect(c.icf_code, q)}
                                allowZero={true}
                              />
                            )}
                            previousContent={showPrevious ? (prevQ ?? '-') : '-'}
                            onToggle={() => toggleReviewExpansion(c.icf_code)}
                          />
                        );
                      })}
                    </div>
                  </div>
                )}

                {toAdd.length > 0 && (
                  <div className="hc-review-group">
                    <h4 className="hc-group-title">New added codes</h4>
                    <div className="hc-review-table-wrapper">
                      <ReviewTableHeader />
                      {toAdd.map(c => {
                        const isExpanded = expandedReviewCode === c.icf_code;
                        const description = getReviewDescription(c.icf_code);
                        const parsedDescription = parseConditionDescription(description);
                        return (
                          <ReviewExpandableRow
                            key={c.icf_code}
                            icfCode={c.icf_code}
                            icfName={c.icf_name}
                            description={description}
                            parsedDescription={parsedDescription}
                            isExpanded={isExpanded}
                            isError={validationAttempted && assignedQualifiers[c.icf_code] == null}
                            statusBadge={<span className="hc-status-badge hc-badge-add">New addition</span>}
                            qualifierContent={(
                              <QualifierSelector
                                val={assignedQualifiers[c.icf_code] ?? null}
                                onChange={(q) => handleQualifierSelect(c.icf_code, q)}
                                allowZero={true}
                              />
                            )}
                            previousContent={'-'}
                            onToggle={() => toggleReviewExpansion(c.icf_code)}
                          />
                        );
                      })}
                    </div>
                  </div>
                )}

                {toRemove.length > 0 && (
                  <div className="hc-review-group">
                    <h4 className="hc-group-title">Codes to be removed</h4>
                    <div className="hc-review-table-wrapper">
                      <ReviewTableHeader />
                      {toRemove.map(c => {
                        const isExpanded = expandedReviewCode === c.icf_code;
                        const description = c.description || '';
                        const parsedDescription = parseConditionDescription(description);
                        const prevQ = c.bf_qualifier ?? c.ap1_qualifier ?? '-';
                        return (
                          <ReviewExpandableRow
                            key={c.icf_code}
                            icfCode={c.icf_code}
                            icfName={c.icf_name}
                            description={description}
                            parsedDescription={parsedDescription}
                            isExpanded={isExpanded}
                            isDimmed={true}
                            statusBadge={<span className="hc-status-badge hc-badge-remove">For removal</span>}
                            qualifierContent={'-'}
                            previousContent={prevQ}
                            onToggle={() => toggleReviewExpansion(c.icf_code)}
                          />
                        );
                      })}
                    </div>
                  </div>
                )}

                {toModify.length === 0 && toAdd.length === 0 && toRemove.length === 0 && (
                  <div className="hc-review-empty">
                    {reviewSearch ? 'No codes match your search.' : 'No changes made.'}
                  </div>
                )}
              </div>
            </>
          )}

          {(step === 'saving' || step === 'done') && (
            <div className="hc-wizard-saving">
              {step === 'saving' ? (
                <>
                  <div className="hc-spinner" />
                  <p>Saving modifications, updating the ontology and rerunning the reasoner...</p>
                </>
              ) : (
                <>
                  <div className="hc-success-icon"><CheckIcon /></div>
                  <p>Changes saved successfully!</p>
                </>
              )}
            </div>
          )}

        </div>

        {/* Footer */}
        {step !== 'saving' && step !== 'done' && (
          <div className="hc-wizard-footer">
            <div className="hc-footer-left">
              {step !== 'select' && (
                <button
                  className="hc-btn-secondary"
                  onClick={() => {
                    setStep('select');
                    setValidationAttempted(false);
                    setShowMissingValueToast(false);
                  }}
                >
                  Back
                </button>
              )}
            </div>
            <div className="hc-footer-right">
              <div className="hc-footer-summary">
                <span className="hc-footer-summary-title">{selectedCodes.size} codes selected</span>
                {changeSummaryText ? (
                  <span className="hc-footer-summary-sub">{changeSummaryText}</span>
                ) : null}
              </div>
              <button
                className="hc-btn-primary"
                onClick={handleConfirm}
                disabled={
                  loading ||
                  (step === 'select' && selectedCodes.size === 0)
                }
              >
                {step === 'select' ? 'Continue' : 'Confirm'}
              </button>
            </div>
          </div>
        )}

        <div className="hc-toast-stack" aria-live="polite">
          {showScrollToast && (
            <div className="hc-toast hc-toast--info">
              <span className="hc-toast-message">More lines below - Scroll down</span>
              <span className="hc-toast-icon" aria-hidden="true"><ArrowDownIcon /></span>
              <button
                type="button"
                className="hc-toast-close"
                aria-label="Dismiss scroll hint"
                onClick={() => {
                  setShowScrollToast(false);
                  setScrollToastDismissedStep(step);
                }}
              >
                <CloseIcon />
              </button>
            </div>
          )}

          {showSavedToast && (
            <div className="hc-toast hc-toast--success">
              <span className="hc-toast-message">All changes are saved.</span>
              <button
                type="button"
                className="hc-toast-close"
                aria-label="Dismiss saved message"
                onClick={() => setShowSavedToast(false)}
              >
                <CloseIcon />
              </button>
            </div>
          )}

          {showMissingValueToast && (
            <div className="hc-toast hc-toast--error">
              <span className="hc-toast-message">Changes couldn&apos;t be saved.</span>
              <button
                type="button"
                className="hc-toast-close"
                aria-label="Dismiss save error"
                onClick={() => setShowMissingValueToast(false)}
              >
                <CloseIcon />
              </button>
            </div>
          )}
        </div>

      </div>

      {showDiscardPopup && createPortal(
        <div className="uom-overlay" style={{ zIndex: 100000 }}>
          <div className="uom-container" style={{ maxWidth: 460 }}>
            <div className="uom-content">
              <div className="uom-icon-wrapper" style={{ borderColor: 'rgba(239, 68, 68, 0.3)' }}>
                <svg className="uom-icon uom-icon-warning" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <h2 className="uom-title">Discard unsaved changes?</h2>
              <p className="uom-description" style={{ marginBottom: 24, fontSize: '0.85rem' }}>
                Your changes haven't been saved. Any modification you have made will be lost if you leave this screen.
              </p>
              <div className="uom-actions">
                <button
                  className="uom-btn-primary"
                  onClick={() => {
                    setShowDiscardPopup(false);
                    setPendingProceedCallback(null);
                  }}
                >
                  Continue Editing
                </button>
                <button
                  className="uom-btn-secondary"
                  onClick={() => {
                    const cb = pendingProceedCallback;
                    setShowDiscardPopup(false);
                    setPendingProceedCallback(null);
                    onClose();
                    if (cb) cb();
                  }}
                >
                  Discard Changes
                </button>
              </div>
            </div>
          </div>
        </div>,
        document.body
      )}
    </div>
  );
});

export default HealthConditionWizard;

function ReviewExpandableRow({
  icfCode,
  icfName,
  description,
  parsedDescription,
  isExpanded,
  isError = false,
  isDimmed = false,
  statusBadge,
  qualifierContent,
  previousContent,
  onToggle,
}: {
  icfCode: string;
  icfName: string;
  description: string;
  parsedDescription: ParsedDescription;
  isExpanded: boolean;
  isError?: boolean;
  isDimmed?: boolean;
  statusBadge: ReactNode;
  qualifierContent: ReactNode;
  previousContent: ReactNode;
  onToggle: () => void;
}) {
  return (
    <>
      <div
        className={`hc-review-row${isExpanded ? ' is-expanded' : ''}${isError ? ' hc-row-error' : ''}${isDimmed ? ' hc-row-dimmed' : ''}`}
        onClick={onToggle}
      >
        <div className="col-code hc-table-code">
          <div className="hc-review-code-cell">
            <RowExpanderIcon expanded={isExpanded} />
            <span>{icfCode}</span>
          </div>
        </div>
        <div className="col-name">{icfName}</div>
        <div className="col-status">{statusBadge}</div>
        <div className="col-qualifier">{qualifierContent}</div>
        <div className="col-prev">{previousContent}</div>
      </div>
      {isExpanded && (
        <div className="hc-review-detail-row">
          <div className="col-code" />
          <div className="col-name hc-review-detail-content">
            <div className="hc-review-description">
              {description ? (
                <>
                  {parsedDescription.main && (
                    <p className="hc-review-description-main">{parsedDescription.main}</p>
                  )}
                  {parsedDescription.inclusion && (
                    <div className="hc-review-description-section">
                      <div className="hc-review-description-label">Inclusion</div>
                      <p className="hc-review-description-text">{parsedDescription.inclusion}</p>
                    </div>
                  )}
                  {parsedDescription.exclusion && (
                    <div className="hc-review-description-section">
                      <div className="hc-review-description-label">Exclusion</div>
                      <p className="hc-review-description-text">{parsedDescription.exclusion}</p>
                    </div>
                  )}
                </>
              ) : (
                'No ontology description available for this ICF code.'
              )}
            </div>
          </div>
          <div className="col-status" />
          <div className="col-qualifier" />
          <div className="col-prev" />
        </div>
      )}
    </>
  );
}

// Inline helper for the 1-4 (or 0-4) toggle buttons
function QualifierSelector({ val, onChange, allowZero = true }: { val: number | null, onChange: (v: number) => void, allowZero?: boolean }) {
  const options = allowZero ? [0, 1, 2, 3, 4] : [1, 2, 3, 4];
  return (
    <div className="hc-qualifier-group">
      {options.map(q => (
        <button
          key={q}
          type="button"
          className={`hc-qualifier-btn ${val === q ? 'active' : ''}`}
          onClick={(e) => { e.stopPropagation(); onChange(q); }}
        >
          {q}
        </button>
      ))}
    </div>
  );
}

function ReviewTableHeader() {
  return (
    <div className="hc-review-table-header">
      <div className="col-code">
        ICF Code{' '}
        <QualifierTooltip content={<IcfCodeGuide />} align="left">
          <img src="./question.png" alt="Help" className="wp-help-icon-img" onClick={(e) => e.stopPropagation()} />
        </QualifierTooltip>
      </div>
      <div className="col-name">Code Name</div>
      <div className="col-status">Status</div>
      <div className="col-qualifier">
        Qualifier{' '}
        <QualifierTooltip content={<QualifierHeaderGuide />} align="right">
          <img src="./question.png" alt="Help" className="wp-help-icon-img" onClick={(e) => e.stopPropagation()} />
        </QualifierTooltip>
      </div>
      <div className="col-prev">Previous</div>
    </div>
  );
}
