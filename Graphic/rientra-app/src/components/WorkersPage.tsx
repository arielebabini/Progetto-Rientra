import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import './WorkersPage.css';
import JobPositionsView from './JobPositionsView';
import {
  fetchStatus,
  fetchWorkers,
  fetchHealthConditions,
  fetchMatchResults,
  fetchCoreSets,
  selectWorker,
  importWorkers,
  deleteWorker,
  reloadService,
  type ServiceStatus,
  type Worker,
  type HealthCondition,
  type ImportWorkersResult,
} from '../api/semanticService';
import HealthConditionWizard, { type HealthConditionWizardHandle } from './HealthConditionWizard';
import JobAnalysisView, { type JobAnalysisViewHandle } from './JobAnalysisView';
import { exportWorkerPdf } from '../utils/pdfGenerator';
import { QualifierTooltip, IcfCodeGuide, QualifierHeaderGuide, QualifierBadgeGuide } from './QualifierTooltip';


/* ─────────────────────────────────────────────
   Inline SVG icons
───────────────────────────────────────────── */
const SearchIcon = () => (
  <img src="./Search.png" alt="Search" className="wp-search-icon-img" />
);
const ListIcon = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="8" y1="6" x2="21" y2="6" /><line x1="8" y1="12" x2="21" y2="12" />
    <line x1="8" y1="18" x2="21" y2="18" /><line x1="3" y1="6" x2="3.01" y2="6" />
    <line x1="3" y1="12" x2="3.01" y2="12" /><line x1="3" y1="18" x2="3.01" y2="18" />
  </svg>
);
const PlusIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
    <line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" />
  </svg>
);
const EditIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
    <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" />
  </svg>
);
const DotsIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
    <circle cx="5" cy="12" r="2" /><circle cx="12" cy="12" r="2" /><circle cx="19" cy="12" r="2" />
  </svg>
);
const ArchiveIcon = () => (
  <span style={{
    display: 'inline-block',
    width: 16,
    height: 16,
    backgroundColor: 'currentColor',
    maskImage: 'url(./Archive.png)',
    maskSize: 'contain',
    maskRepeat: 'no-repeat',
    maskPosition: 'center',
    WebkitMaskImage: 'url(./Archive.png)',
    WebkitMaskSize: 'contain',
    WebkitMaskRepeat: 'no-repeat',
    WebkitMaskPosition: 'center'
  }} />
);
const PdfIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
  </svg>
);
const RefreshIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="23 4 23 10 17 10" /><polyline points="1 20 1 14 7 14" />
    <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
  </svg>
);
const FilterIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
  </svg>
);
const ArrowRightIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="5" y1="12" x2="19" y2="12"></line>
    <polyline points="12 5 19 12 12 19"></polyline>
  </svg>
);
const XIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18"></line>
    <line x1="6" y1="6" x2="18" y2="18"></line>
  </svg>
);
const TrashIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="3 6 5 6 21 6"></polyline>
    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
    <line x1="10" y1="11" x2="10" y2="17"></line>
    <line x1="14" y1="11" x2="14" y2="17"></line>
  </svg>
);

type ParsedDescription = {
  main: string;
  inclusion: string;
  exclusion: string;
};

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

/* ─────────────────────────────────────────────
   Loading / status animation component
───────────────────────────────────────────── */
interface LoadingScreenProps {
  status: ServiceStatus | null;
  error: string | null;
  onRetry: () => void;
}

function LoadingScreen({ status, error, onRetry }: LoadingScreenProps) {
  const [dots, setDots] = useState('');

  useEffect(() => {
    const t = setInterval(() => setDots(d => d.length >= 3 ? '' : d + '.'), 500);
    return () => clearInterval(t);
  }, []);

  if (error) {
    return (
      <div className="wp-loading-screen">
        <div className="wp-loading-error-icon">⚠</div>
        <h3 className="wp-loading-title">Service unavailable</h3>
        <p className="wp-loading-sub">{error}</p>
        <button className="wp-btn-primary" onClick={onRetry} style={{ marginTop: 24 }}>
          <RefreshIcon /> Retry
        </button>
      </div>
    );
  }

  const isConnecting = !status;
  const phase = isConnecting
    ? 'Connecting to semantic service…'
    : status?.status === 'loading'
      ? 'Pellet is reasoning over the ontology…'
      : 'Finalising…';

  return (
    <div className="wp-loading-screen">
      {/* Static larger logo loader */}
      <div className="wp-loading-orb">
        <div className="wp-orb-logo-container">
          <img src="./logo-rientra.png" alt="Loading" className="wp-orb-logo-img" />
        </div>
      </div>

      <h3 className="wp-loading-title">
        {isConnecting ? `Waiting for service${dots}` : `Reasoning${dots}`}
      </h3>
      <p className="wp-loading-phase">{phase}</p>

      {/* Progress bar — indeterminate */}
      <div className="wp-loading-bar-track">
        <div className="wp-loading-bar-fill" />
      </div>
    </div>
  );
}

/* ─────────────────────────────────────────────
   Types & props
───────────────────────────────────────────── */
interface WorkersPageProps {
  onNavigateHome: () => void;
  initialNav?: 'workers' | 'jobs-analysis' | 'jobs-positions';
}

/* ─────────────────────────────────────────────
   Main component
───────────────────────────────────────────── */
export default function WorkersPage({ onNavigateHome, initialNav = 'workers' }: WorkersPageProps) {
  // ── service state ──────────────────────────────────────────────────
  const [serviceStatus, setServiceStatus] = useState<ServiceStatus | null>(null);
  const [serviceError, setServiceError] = useState<string | null>(null);
  const [isReady, setIsReady] = useState(false);
  const pollRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const prevStatusRef = useRef<'loading' | 'ready' | 'error' | null>(null);

  // ── data state ─────────────────────────────────────────────────────
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [loadingWorkers, setLoadingWorkers] = useState(false);
  const [selectedWorker, setSelectedWorker] = useState<Worker | null>(null);

  const [archivedWorkerIds, setArchivedWorkerIds] = useState<Set<string>>(() => {
    try {
      const stored = localStorage.getItem('archivedWorkers');
      if (stored) {
        const parsed = JSON.parse(stored);
        if (Array.isArray(parsed)) {
          const ids = parsed.map((id: string) => (id === 'GinoRossi' ? '614925' : id));
          return new Set(ids);
        }
      }
      return new Set();
    } catch {
      return new Set();
    }
  });

  useEffect(() => {
    localStorage.setItem('archivedWorkers', JSON.stringify(Array.from(archivedWorkerIds)));
  }, [archivedWorkerIds]);
  const [conditions, setConditions] = useState<HealthCondition[]>([]);
  const [loadingConditions, setLoadingConditions] = useState(false);

  // ── UI state ───────────────────────────────────────────────────────
  const [searchQuery, setSearchQuery] = useState('');
  const [conditionSearchQuery, setConditionSearchQuery] = useState('');
  const [dotsMenuOpen, setDotsMenuOpen] = useState(false);
  const [coreSetFilterOpen, setCoreSetFilterOpen] = useState(false);
  const [selectedCoreSets, setSelectedCoreSets] = useState<string[]>([]);
  const [allCoreSets, setAllCoreSets] = useState<string[]>([]);
  const [activeNav, setActiveNav] = useState<'workers' | 'jobs-analysis' | 'jobs-positions'>(initialNav);
  const [navOrigin, setNavOrigin] = useState<'jobs-positions' | null>(null);
  const [selectedJobPositionId, setSelectedJobPositionId] = useState<string | null>(null);
  const [expandedConditionCode, setExpandedConditionCode] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'active' | 'archived'>('active');
  const [isSearchFocused, setIsSearchFocused] = useState(false);
  const [isConditionSearchFocused, setIsConditionSearchFocused] = useState(false);

  const [switchingWorkerId, setSwitchingWorkerId] = useState<string | null>(null);
  const [isWizardOpen, setIsWizardOpen] = useState(false);
  const [isEditJobsOpen, setIsEditJobsOpen] = useState(false);
  const [healthWizardStep, setHealthWizardStep] = useState<'select' | 'review' | 'saving' | 'done'>('select');
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const wizardRef = useRef<HealthConditionWizardHandle>(null);
  const jobAnalysisRef = useRef<JobAnalysisViewHandle>(null);

  const handleNavigateWithWizardCheck = (navigateAction: () => void) => {
    if (isWizardOpen && wizardRef.current) {
      wizardRef.current.requestClose(navigateAction);
    } else if (activeNav === 'jobs-analysis' && isEditJobsOpen && jobAnalysisRef.current) {
      jobAnalysisRef.current.requestClose(navigateAction);
    } else {
      navigateAction();
    }
  };

  // ── Import modal state ────────────────────────────────────────────────────
  type ImportPhase = 'idle' | 'instructions' | 'picking' | 'uploading' | 'done' | 'error';
  const [importPhase, setImportPhase] = useState<ImportPhase>('idle');
  const [importResult, setImportResult] = useState<ImportWorkersResult | null>(null);
  const [importError, setImportError] = useState<string | null>(null);
  const [importModalOpen, setImportModalOpen] = useState(false);

  // ── PDF Export state ──────────────────────────────────────────────────────
  const [isExportingPdf, setIsExportingPdf] = useState(false);
  const [pdfToast, setPdfToast] = useState<{
    type: 'success' | 'error' | 'info';
    message: string;
    filePath?: string;
  } | null>(null);

  useEffect(() => {
    if (pdfToast) {
      const timer = setTimeout(() => {
        setPdfToast(null);
      }, 7000);
      return () => clearTimeout(timer);
    }
  }, [pdfToast]);

  // ── Click outside / Escape logic for dropdowns ──
  const coreSetDropdownRef = useRef<HTMLDivElement>(null);
  const dotsMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (coreSetFilterOpen && coreSetDropdownRef.current && !coreSetDropdownRef.current.contains(event.target as Node)) {
        setCoreSetFilterOpen(false);
      }
      if (dotsMenuOpen && dotsMenuRef.current && !dotsMenuRef.current.contains(event.target as Node)) {
        setDotsMenuOpen(false);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (coreSetFilterOpen && event.key === 'Escape') {
        setCoreSetFilterOpen(false);
      }
      if (dotsMenuOpen && event.key === 'Escape') {
        setDotsMenuOpen(false);
      }
    }

    if (coreSetFilterOpen || dotsMenuOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [coreSetFilterOpen, dotsMenuOpen]);

  // ── Global ESC key event listener to deselect worker ──
  useEffect(() => {
    function handleGlobalKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        if (coreSetFilterOpen || dotsMenuOpen || isWizardOpen || importModalOpen) {
          return;
        }
        if (selectedWorker !== null) {
          setSelectedWorker(null);
        }
      }
    }

    document.addEventListener('keydown', handleGlobalKeyDown);
    return () => {
      document.removeEventListener('keydown', handleGlobalKeyDown);
    };
  }, [selectedWorker, coreSetFilterOpen, dotsMenuOpen, isWizardOpen, importModalOpen]);
  // ── Table sort state ───────────────────────────────────────────────
  // icf_code cycles: 'b' → 'd' → removed
  // name / eff_qualifier cycle: 'asc' → 'desc' → removed
  type SortCol = 'icf_code' | 'name' | 'eff_qualifier';
  type SortDir = 'asc' | 'desc' | 'b-first' | 'd-first';
  type SortRule = { col: SortCol; dir: SortDir };
  const [sortRules, setSortRules] = useState<SortRule[]>([]);

  const handleSort = (col: SortCol) => {
    setSortRules(prev => {
      const existing = prev.find(rule => rule.col === col);
      const cycle = col === 'icf_code'
        ? ['b-first', 'd-first', null] as const
        : ['asc', 'desc', null] as const;
      const currentIndex = existing ? cycle.indexOf(existing.dir as any) : -1;
      const next = cycle[(currentIndex + 1) % cycle.length];

      if (next === null) {
        return prev.filter(rule => rule.col !== col);
      }

      const remainingRules = prev.filter(rule => rule.col !== col);
      return [{ col, dir: next }, ...remainingRules];
    });
  };

  const compareConditions = (a: HealthCondition, b: HealthCondition, rule: SortRule) => {
    if (rule.col === 'icf_code') {
      const prefix = rule.dir === 'b-first' ? 'b' : 'd';
      const aP = a.icf_code.toLowerCase().startsWith(prefix) ? 0 : 1;
      const bP = b.icf_code.toLowerCase().startsWith(prefix) ? 0 : 1;
      if (aP !== bP) return aP - bP;
      return a.icf_code.localeCompare(b.icf_code);
    }

    if (rule.col === 'name') {
      const dir = rule.dir === 'asc' ? 1 : -1;
      return dir * (a.icf_name || '').localeCompare(b.icf_name || '');
    }

    const dir = rule.dir === 'asc' ? 1 : -1;
    const effA = Math.max(a.bf_qualifier ?? 0, a.ap1_qualifier ?? 0);
    const effB = Math.max(b.bf_qualifier ?? 0, b.ap1_qualifier ?? 0);
    return dir * (effA - effB);
  };

  const sortedConditions = [...conditions].sort((a, b) => {
    for (const rule of sortRules) {
      const result = compareConditions(a, b, rule);
      if (result !== 0) return result;
    }
    return 0;
  });

  const sortIcon = (col: SortCol) => {
    const ruleIndex = sortRules.findIndex(rule => rule.col === col);
    if (ruleIndex === -1) return <img src="./up-down.png" alt="Sort" className="wp-sort-icon-img" />;

    const rule = sortRules[ruleIndex];
    let label = '';
    if (col === 'icf_code') {
      label = rule.dir === 'b-first' ? 'b' : 'd';
    } else if (col === 'name') {
      label = rule.dir === 'asc' ? 'a-z' : 'z-a';
    } else if (col === 'eff_qualifier') {
      label = rule.dir === 'asc' ? '0-4' : '4-0';
    } else {
      label = rule.dir === 'asc' ? 'a-z' : 'z-a';
    }

    return <span className="wp-sort-badge">{label}</span>;
  };

  // All available core set labels — combined from API catalogue and current conditions
  const availableCoreSets = useMemo(() => {
    const set = new Set<string>();
    (allCoreSets || []).forEach(cs => {
      if (cs && cs.trim()) set.add(cs.trim());
    });
    (conditions || []).forEach(c => {
      (c.core_sets || []).forEach(cs => {
        if (cs && cs.trim()) set.add(cs.trim());
      });
    });
    return Array.from(set).sort((a, b) => a.localeCompare(b));
  }, [allCoreSets, conditions]);

  const filteredConditions = sortedConditions.filter(c => {
    const q = conditionSearchQuery.toLowerCase();
    const matchesSearch = (
      c.icf_code.toLowerCase().includes(q) ||
      (c.icf_name || '').toLowerCase().includes(q) ||
      (c.core_sets || []).join(' ').toLowerCase().includes(q)
    );
    const matchesFilter =
      selectedCoreSets.length === 0 ||
      selectedCoreSets.every(cs => (c.core_sets || []).includes(cs));
    const icfSortRule = sortRules.find(rule => rule.col === 'icf_code');
    const matchesIcfPrefix =
      !icfSortRule ||
      c.icf_code.toLowerCase().startsWith(icfSortRule.dir === 'b-first' ? 'b' : 'd');
    return matchesSearch && matchesFilter && matchesIcfPrefix;
  });


  // ── Polling /status continuously to monitor reasoning updates ──────
  const poll = useCallback(async () => {
    try {
      const s = await fetchStatus();
      setServiceStatus(s);
      setServiceError(null);

      const prevStatus = prevStatusRef.current;
      prevStatusRef.current = s.status;

      if (s.status === 'ready') {
        setIsReady(true);
        // If we transitioned back to ready from loading or error, reload workers list & core sets!
        if (prevStatus && prevStatus !== 'ready') {
          setLoadingWorkers(true);
          fetchWorkers()
            .then(setWorkers)
            .catch(e => console.error('fetchWorkers:', e))
            .finally(() => setLoadingWorkers(false));
          fetchCoreSets()
            .then(setAllCoreSets)
            .catch(e => console.error('fetchCoreSets:', e));
        }
        // Poll again in 3000ms
        pollRef.current = setTimeout(poll, 3000);
        return;
      }
      if (s.status === 'error') {
        setIsReady(false);
        setServiceError(s.message);
        // Poll again in 3000ms even in error state to recover
        pollRef.current = setTimeout(poll, 3000);
        return;
      }
      // still loading — poll again in 2000ms
      setIsReady(false);
      pollRef.current = setTimeout(poll, 2000);
    } catch (err) {
      // service not yet reachable — retry in 2000ms
      setIsReady(false);
      pollRef.current = setTimeout(poll, 2000);
    }
  }, []);

  useEffect(() => {
    poll();
    return () => { if (pollRef.current) clearTimeout(pollRef.current); };
  }, [poll]);

  const handleRetry = useCallback(async () => {
    setServiceError(null);
    try {
      await reloadService();
    } catch (e) {
      console.error('Failed to trigger reload:', e);
    }
    poll();
  }, [poll]);

  // ── Fetch workers once service is ready ────────────────────────────
  useEffect(() => {
    if (!isReady) return;
    setLoadingWorkers(true);
    fetchWorkers()
      .then(setWorkers)
      .catch(e => console.error('fetchWorkers:', e))
      .finally(() => setLoadingWorkers(false));
    // Also fetch all available core set labels once (for the filter dropdown)
    fetchCoreSets()
      .then(setAllCoreSets)
      .catch(e => console.error('fetchCoreSets:', e));
  }, [isReady]);

  // ── Fetch health conditions when a worker is selected ──────────────
  useEffect(() => {
    if (!selectedWorker || !isReady) return;
    setConditions([]);
    setExpandedConditionCode(null);
    setLoadingConditions(true);
    fetchHealthConditions(selectedWorker.id)
      .then(r => setConditions(r.conditions))
      .catch(e => console.error('fetchHealthConditions:', e))
      .finally(() => setLoadingConditions(false));
  }, [selectedWorker, isReady]);

  const toggleArchiveStatus = (workerId: string) => {
    setArchivedWorkerIds(prev => {
      const next = new Set(prev);
      if (next.has(workerId)) {
        next.delete(workerId);
      } else {
        next.add(workerId);
      }
      return next;
    });
  };

  // ── Save / Export Worker Technical Sheet as PDF ────────────────────────────
  const handleSavePdf = async () => {
    if (!selectedWorker) return;
    setDotsMenuOpen(false);
    setIsExportingPdf(true);
    setPdfToast(null);

    try {
      // Ensure we have complete health conditions and match results for this worker
      const [conditionsData, matchResults] = await Promise.all([
        fetchHealthConditions(selectedWorker.id).catch(() => ({ worker_id: selectedWorker.id, conditions })),
        fetchMatchResults(selectedWorker.id).catch(() => []),
      ]);

      const workerConditions = conditionsData.conditions || conditions;
      const isArchived = archivedWorkerIds.has(selectedWorker.id);

      const result = await exportWorkerPdf(
        selectedWorker,
        workerConditions,
        matchResults,
        isArchived
      );

      if (result.canceled) {
        setIsExportingPdf(false);
        return;
      }

      if (result.ok) {
        setPdfToast({
          type: 'success',
          message: result.filePath
            ? 'Worker technical report PDF saved successfully.'
            : 'Worker technical report PDF generated successfully.',
          filePath: result.filePath,
        });
      } else {
        setPdfToast({
          type: 'error',
          message: result.error || 'Error while saving PDF.',
        });
      }
    } catch (err: any) {
      console.error('Error generating PDF:', err);
      setPdfToast({
        type: 'error',
        message: err?.message || 'Unexpected error while generating PDF report.',
      });
    } finally {
      setIsExportingPdf(false);
    }
  };

  // ── Filtered worker list ───────────────────────────────────────────
  const displayName = (w: Worker) =>
    [w.first_name, w.surname].filter(Boolean).join(' ') || w.id;

  const activeWorkers = workers.filter(w => !archivedWorkerIds.has(w.id));
  const archivedWorkersList = workers.filter(w => archivedWorkerIds.has(w.id));
  const displayedWorkers = (activeNav === 'jobs-analysis' || activeTab === 'active')
    ? activeWorkers
    : archivedWorkersList;

  // If in Job Analysis view and current selected worker is archived, deselect them
  useEffect(() => {
    if (activeNav === 'jobs-analysis' && selectedWorker && archivedWorkerIds.has(selectedWorker.id)) {
      setSelectedWorker(null);
    }
  }, [activeNav, selectedWorker, archivedWorkerIds]);

  const filteredWorkers = displayedWorkers
    .filter(w => {
      const q = searchQuery.toLowerCase();
      return (
        w.id.toLowerCase().includes(q) ||
        w.first_name.toLowerCase().includes(q) ||
        w.surname.toLowerCase().includes(q)
      );
    })
    .sort((a, b) => a.id.localeCompare(b.id, undefined, { sensitivity: 'base', numeric: true }));

  // Await the selection API so the ontology is flipped BEFORE JobAnalysisView
  // fires its /match request. Without this, the SPARQL FILTER(?selected = true)
  // would still point to the old worker and return empty results.
  const handleSelectWorker = async (w: Worker) => {
    if (w.id === selectedWorker?.id || switchingWorkerId) return;
    setSwitchingWorkerId(w.id);
    try {
      await selectWorker(w.id);   // POST /workers/select — flips isSelected
      // Optimistically update the is_selected flag in the local list
      setWorkers(prev =>
        prev.map(x => ({ ...x, is_selected: x.id === w.id }))
      );
      setSelectedWorker({ ...w, is_selected: true });
    } catch (e) {
      console.error('selectWorker failed:', e);
      // Even on API error, still show the worker (health tab works fine;
      // Job Analysis will display its own error message if /match fails).
      setSelectedWorker(w);
    } finally {
      setSwitchingWorkerId(null);
    }
  };

  const handleDeleteWorker = async (e: React.MouseEvent, w: Worker) => {
    e.stopPropagation();
    const fullName = displayName(w);
    const confirmDelete = window.confirm(`Are you sure you want to permanently remove worker "${fullName}" and all their associated data from the ontology?`);
    if (!confirmDelete) return;

    try {
      if (selectedWorker?.id === w.id) {
        setSelectedWorker(null);
      }
      await deleteWorker(w.id);
      poll();
    } catch (err: any) {
      alert(`Error during deletion: ${err?.message || err}`);
    }
  };


  // ── Add Worker: show instructions first, then import SQL dataset ───────
  const triggerFileSelection = async () => {
    const electronAPI = (window as any).electronAPI;
    if (!electronAPI?.showOpenDialog) {
      setImportError('File dialog not available (Electron API missing).');
      setImportPhase('error');
      return;
    }

    setImportPhase('picking');
    const dialogResult = await electronAPI.showOpenDialog({
      title: 'Select SQL Dataset',
      filters: [{ name: 'SQL Files', extensions: ['sql'] }],
      properties: ['openFile'],
    });

    if (dialogResult.canceled || !dialogResult.filePaths?.length) {
      setImportPhase('instructions');
      return;
    }

    const filePath = dialogResult.filePaths[0];
    const fileName = filePath.split('/').pop() || 'dataset.sql';

    // Read file bytes via Electron IPC
    setImportPhase('uploading');
    const readResult = await electronAPI.readFileBuffer(filePath);
    if (!readResult.ok) {
      setImportError(`Cannot read file: ${readResult.error}`);
      setImportPhase('error');
      return;
    }

    // Upload to Python service
    try {
      const result = await importWorkers(readResult.data as number[], fileName);
      setImportResult(result);
      if (result.validation_errors && result.validation_errors.length > 0) {
        setImportError(result.error || `Validation failed: ${result.validation_errors.length} issue(s) detected in the SQL file.`);
        setImportPhase('error');
      } else if (result.error) {
        setImportError(result.error);
        setImportPhase('error');
      } else {
        setImportPhase('done');
        // Reload worker list and wait for reasoning recompute
        if (result.persons_added > 0) {
          if (pollRef.current) {
            clearTimeout(pollRef.current);
          }
          poll();
        }
      }
    } catch (err: any) {
      setImportError(err?.message ?? 'Import failed.');
      setImportPhase('error');
    }
  };

  const handleAddWorker = () => {
    if (importPhase === 'uploading') return;
    setImportPhase('instructions');
    setImportModalOpen(true);
    setImportResult(null);
    setImportError(null);
  };


  // ── Render ─────────────────────────────────────────────────────────
  return (
    <div className="wp-page">
      <div className="bg-blob bg-blob-1" />
      <div className="bg-blob bg-blob-2" />
      <div className="bg-blob bg-blob-3" />

      {/* ── Top Navigation Bar ── */}
      <nav className="wp-navbar">
        <div className="wp-nav-brand-container">
          {!isSidebarOpen && (
            <button
              className="wp-nav-home-btn"
              style={{ marginRight: '16px', padding: '6px 8px' }}
              onClick={() => setIsSidebarOpen(true)}
              aria-label="Open sidebar"
            >
              <ListIcon />
            </button>
          )}
          <div className="wp-nav-brand" onClick={() => handleNavigateWithWizardCheck(onNavigateHome)} role="button"
            onKeyDown={e => e.key === 'Enter' && handleNavigateWithWizardCheck(onNavigateHome)}>
            <img src="./logo-rientra.png" alt="Rientra Logo" className="wp-nav-logo" />
            <span className="wp-nav-title">RIENTR@</span>
          </div>
        </div>
        <div className="wp-breadcrumbs-container">
          <button
            className="wp-breadcrumb-back-btn"
            onClick={() => {
              handleNavigateWithWizardCheck(() => {
                if (navOrigin === 'jobs-positions' && activeNav === 'workers') {
                  setNavOrigin(null);
                  setActiveNav('jobs-positions');
                } else {
                  setNavOrigin(null);
                  onNavigateHome();
                }
              });
            }}
            aria-label="Back"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <line x1="19" y1="12" x2="5" y2="12"></line>
              <polyline points="12 19 5 12 12 5"></polyline>
            </svg>
          </button>
          <div className="wp-breadcrumbs-box">
            {(() => {
              const breadcrumbItems: { label: string; onClick?: () => void }[] = [];
              breadcrumbItems.push({
                label: 'Home',
                onClick: () => {
                  handleNavigateWithWizardCheck(() => {
                    setNavOrigin(null);
                    onNavigateHome();
                  });
                }
              });

              if (navOrigin === 'jobs-positions' && activeNav === 'workers') {
                breadcrumbItems.push({
                  label: 'Job Positions',
                  onClick: () => {
                    handleNavigateWithWizardCheck(() => {
                      setNavOrigin(null);
                      setActiveNav('jobs-positions');
                    });
                  }
                });
                breadcrumbItems.push({
                  label: 'Worker Information',
                  onClick: isWizardOpen ? () => {
                    handleNavigateWithWizardCheck(() => {
                      setIsWizardOpen(false);
                      setHealthWizardStep('select');
                    });
                  } : undefined
                });
              } else {
                const navTitle = activeNav === 'workers' ? 'Worker Information' : activeNav === 'jobs-analysis' ? 'Job Analysis' : 'Job Positions';
                breadcrumbItems.push({
                  label: navTitle,
                  onClick: isWizardOpen ? () => {
                    handleNavigateWithWizardCheck(() => {
                      setIsWizardOpen(false);
                      setHealthWizardStep('select');
                    });
                  } : (activeNav === 'jobs-analysis' && isEditJobsOpen) ? () => {
                    handleNavigateWithWizardCheck(() => {
                      setIsEditJobsOpen(false);
                    });
                  } : undefined
                });
              }

              if (activeNav === 'workers' && isWizardOpen) {
                breadcrumbItems.push({ label: 'Modify Health Conditions' });
              }
              if (activeNav === 'workers' && isWizardOpen && healthWizardStep === 'review') {
                breadcrumbItems.push({ label: 'Assign Points & Review Changes' });
              }
              if (activeNav === 'jobs-analysis' && isEditJobsOpen) {
                breadcrumbItems.push({ label: 'Edit Job Assignments' });
              }

              return breadcrumbItems.map((item, index) => {
                const isCurrent = index === breadcrumbItems.length - 1;
                const isLastBeforeCurrent = index === breadcrumbItems.length - 2;

                return (
                  <span key={index} className="wp-breadcrumb-segment">
                    <span
                      className={`wp-breadcrumb-text ${isCurrent ? 'current' : ''} ${isLastBeforeCurrent ? 'last-before-current' : ''}`}
                      onClick={item.onClick}
                      role={item.onClick ? "button" : undefined}
                    >
                      {item.label}
                    </span>
                    {!isCurrent && (
                      <span className="wp-breadcrumb-separator">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                          <polyline points="9 18 15 12 9 6"></polyline>
                        </svg>
                      </span>
                    )}
                  </span>
                );
              });
            })()}
          </div>
        </div>

        {/* Service status pill */}
        <div className="wp-service-badge-container">
          {serviceStatus?.status === 'ready' ? (
            <div className="wp-service-badge wp-service-badge--ready">
              <span className="wp-service-dot" />
              Online
            </div>
          ) : serviceStatus?.status === 'error' ? (
            <div className="wp-service-badge wp-service-badge--error">
              <span className="wp-service-dot" />
              Error
            </div>
          ) : (
            <div className="wp-service-loading-wrap">
              <div className="wp-service-loading-spinner"></div>
              <img src="./logo-rientra.png" className="wp-service-loading-logo" alt="Loading" />
            </div>
          )}

          {/* Status Tooltip popup */}
          <div className="wp-service-tooltip">
            <div className="wp-service-tooltip-header">
              <span className="wp-service-tooltip-title">System Status</span>
              <span className={`wp-service-tooltip-status wp-service-tooltip-status--${serviceStatus?.status ?? 'loading'}`}>
                {serviceStatus?.status ?? 'loading'}
              </span>
            </div>
            <div className="wp-service-tooltip-msg">
              {serviceStatus?.message || (serviceStatus?.status === 'error' ? 'Service connection failed.' : 'Connecting to service…')}
            </div>
            {serviceStatus?.stats && (
              <div className="wp-service-tooltip-stats">
                <div><span>Classes:</span> <strong>{serviceStatus.stats.classes}</strong></div>
                <div><span>Individuals:</span> <strong>{serviceStatus.stats.individuals}</strong></div>
                <div><span>Properties:</span> <strong>{serviceStatus.stats.properties}</strong></div>
              </div>
            )}
            {serviceStatus?.elapsed_pellet !== null && serviceStatus?.elapsed_pellet !== undefined && (
              <div className="wp-service-tooltip-elapsed">
                Pellet took: <strong>{serviceStatus.elapsed_pellet.toFixed(1)}s</strong>
              </div>
            )}
          </div>
        </div>
      </nav>

      {/* ── Body ── */}
      <div className="wp-body">
        {activeNav === 'jobs-positions' ? (
          <JobPositionsView
            isReady={isReady}
            serviceStatus={serviceStatus}
            serviceError={serviceError}
            archivedWorkerIds={archivedWorkerIds}
            onRetry={handleRetry}
            onSelectWorker={(workerId) => {
              const target = workers.find(w => w.id === workerId);
              if (target) {
                setSelectedWorker(target);
              }
              setNavOrigin('jobs-positions');
              setActiveNav('workers');
            }}
            isSidebarOpen={isSidebarOpen}
            onToggleSidebar={() => setIsSidebarOpen(prev => !prev)}
            selectedJobId={selectedJobPositionId}
            onSelectJobId={setSelectedJobPositionId}
          />
        ) : (
          <>
            {/* ── Left Sidebar ── */}
            <aside
              className={`wp-sidebar ${isSidebarOpen ? '' : 'wp-sidebar--closed'}`}
              style={{
                pointerEvents: isReady ? 'auto' : 'none',
                opacity: isReady ? 1 : 0.6,
              }}
            >
              {(isWizardOpen || isEditJobsOpen) && selectedWorker ? (
                <div className="wp-wizard-sidebar">
                  <div className="wp-wizard-sidebar-header">
                    <div className="wp-wizard-sidebar-hero">
                      <span className="wp-wizard-sidebar-tag">
                        {isEditJobsOpen ? 'Editing Job Assignments of' : 'Modifying Health Conditions of'}
                      </span>
                      <h3 className="wp-wizard-sidebar-worker-name">
                        {displayName(selectedWorker)}
                      </h3>
                      <span className="wp-wizard-sidebar-worker-id">ID: {selectedWorker.id}</span>
                    </div>
                    <button className="wp-icon-button" onClick={() => setIsSidebarOpen(false)} aria-label="Close sidebar">
                      <ListIcon />
                    </button>
                  </div>

                  <div className="wp-wizard-sidebar-divider" />

                  <div className="wp-wizard-sidebar-section-title">
                    Quick Tool Tips
                  </div>

                  <div className="wp-wizard-sidebar-tips-list">
                    {isEditJobsOpen ? (
                      <>
                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Selecting Job Positions</div>
                          <div className="wp-wizard-tip-desc">
                            Check the boxes corresponding to the jobs you want to evaluate for this worker against their health conditions.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Removing Job Positions</div>
                          <div className="wp-wizard-tip-desc">
                            Uncheck previously evaluated jobs to exclude them from the worker&apos;s evaluation.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Batch Selection &amp; Search</div>
                          <div className="wp-wizard-tip-desc">
                            Use search to locate specific jobs quickly, or use Select all / Clear all to manage assignments in bulk.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Saving &amp; Reasoning</div>
                          <div className="wp-wizard-tip-desc">
                            Click Save Assignment to update the ontology and re-run Pellet reasoning.
                          </div>
                        </div>
                      </>
                    ) : healthWizardStep === 'select' ? (
                      <>
                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Removing Existing Codes</div>
                          <div className="wp-wizard-tip-desc">
                            Mark existing codes for removal by unchecking their box. You will confirm the removal in the next screen.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Adding New Codes</div>
                          <div className="wp-wizard-tip-desc">
                            Browse the available codes and check the box to add them to the worker&apos;s health condition.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Filters &amp; Search</div>
                          <div className="wp-wizard-tip-desc">
                            Use search or filter by Core Set and Category (Body Functions, Activities) to locate relevant ICF codes.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Qualifier Assignment</div>
                          <div className="wp-wizard-tip-desc">
                            You will assign qualifiers in the next screen to new codes and existing codes selected for editing.
                          </div>
                        </div>
                      </>
                    ) : healthWizardStep === 'review' ? (
                      <>
                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Qualifier Assignment</div>
                          <div className="wp-wizard-tip-desc">
                            Select the qualifier number regarding each ICF code (0: No impairment, 1: Mild, 2: Moderate, 3: Severe, 4: Complete).
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Reviewing Modifications</div>
                          <div className="wp-wizard-tip-desc">
                            Verify newly added and removed ICF codes along with their assigned qualifiers.
                          </div>
                        </div>

                        <div className="wp-wizard-tip-item">
                          <div className="wp-wizard-tip-title">Saving &amp; Reasoning</div>
                          <div className="wp-wizard-tip-desc">
                            Click Confirm to save changes into the ontology and re-run Pellet reasoning.
                          </div>
                        </div>
                      </>
                    ) : (
                      <div className="wp-wizard-tip-item">
                        <div className="wp-wizard-tip-title">Updating Ontology</div>
                        <div className="wp-wizard-tip-desc">
                          Saving modifications and executing semantic inferences over worker profile...
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ) : (
                <>
                  <div className="wp-sidebar-header">
                    <span className="wp-sidebar-title">Workers</span>
                    <button className="wp-icon-button" onClick={() => setIsSidebarOpen(false)} aria-label="Close sidebar">
                      <ListIcon />
                    </button>
                  </div>
                  <div className="wp-search-wrapper">
                    <span className="wp-search-icon"><SearchIcon /></span>
                    <input id="worker-search" type="text" className="wp-search-input"
                      placeholder="Search by ID number" value={searchQuery}
                      onChange={e => setSearchQuery(e.target.value)}
                      onFocus={() => setIsSearchFocused(true)}
                      onBlur={() => setIsSearchFocused(false)} />
                    {searchQuery.length > 0 ? (
                      <span className="wp-search-action-icon" onMouseDown={(e) => { e.preventDefault(); setSearchQuery(''); }}>
                        <XIcon />
                      </span>
                    ) : isSearchFocused ? (
                      <span className="wp-search-action-icon">
                        <ArrowRightIcon />
                      </span>
                    ) : null}
                  </div>

                  {activeNav === 'workers' && (
                    <div className="wp-archive-toggle">
                      <button
                        className={`wp-toggle-btn ${activeTab === 'active' ? 'active' : ''}`}
                        onClick={() => setActiveTab('active')}
                      >
                        Active ({activeWorkers.length})
                      </button>
                      <button
                        className={`wp-toggle-btn ${activeTab === 'archived' ? 'active' : ''}`}
                        onClick={() => setActiveTab('archived')}
                      >
                        <ArchiveIcon /> Archived ({archivedWorkersList.length})
                      </button>
                    </div>
                  )}

                  <div className="wp-sidebar-col-label">ID Number</div>

                  <ul className="wp-worker-list" id="worker-list">
                    {loadingWorkers && (
                      <li className="wp-worker-item wp-worker-item--skeleton" aria-label="loading">
                        <span className="wp-skeleton-line" />
                      </li>
                    )}
                    {!loadingWorkers && filteredWorkers.map(w => {
                      const isSwitching = switchingWorkerId === w.id;
                      return (
                        <li key={w.id}
                          className={`wp-worker-item ${selectedWorker?.id === w.id ? 'selected' : ''} ${isSwitching ? 'wp-worker-item--switching' : ''}`}
                          onClick={() => handleSelectWorker(w)}
                          role="button"
                          aria-busy={isSwitching}
                          onKeyDown={e => e.key === 'Enter' && handleSelectWorker(w)}>
                          {isSwitching
                            ? <span className="wp-worker-switching-label">{w.id}<span className="wp-worker-switching-dot" /></span>
                            : (
                              <>
                                <span className="wp-worker-name">{w.id}</span>
                                <button
                                  className="wp-worker-delete-btn"
                                  onClick={(e) => handleDeleteWorker(e, w)}
                                  title="Delete permanently"
                                  aria-label="Delete permanently"
                                >
                                  <TrashIcon />
                                </button>
                              </>
                            )
                          }
                        </li>
                      );
                    })}

                    {!loadingWorkers && isReady && filteredWorkers.length === 0 && (
                      <li className="wp-worker-item wp-worker-item--empty">
                        {activeNav === 'workers' && activeTab === 'archived' && searchQuery.length === 0 ? 'No archived workers' : 'No results'}
                      </li>
                    )}
                  </ul>

                  <button
                    className="wp-add-btn"
                    id="btn-add-worker"
                    onClick={handleAddWorker}
                    disabled={importPhase === 'uploading'}
                  >
                    {importPhase === 'uploading'
                      ? <><span className="wp-spinner" style={{ width: 14, height: 14, borderWidth: 2 }} /> Importing…</>
                      : <><PlusIcon /> Add Worker</>
                    }
                  </button>
                </>
              )}
            </aside>

        {/* ── Main Panel ── */}
        <main className="wp-main">
          <div className="wp-panel">

            {/* ── Loading / Error screen ── */}
            {!isReady ? (
              <LoadingScreen
                status={serviceStatus}
                error={serviceError}
                onRetry={handleRetry}
              />
            ) : selectedWorker ? (
              /* ── Selected worker view ── */
              <div key={activeNav} className="wp-content-fade">
                {/* ── Jobs Analysis nav: show JobAnalysisView (no tab bar) ── */}
                {activeNav === 'jobs-analysis' ? (
                  <div className="wp-section wp-section--wizard">
                    <JobAnalysisView
                      ref={jobAnalysisRef}
                      workerId={selectedWorker.id}
                      workerDisplayName={
                        [selectedWorker.first_name, selectedWorker.surname].filter(Boolean).join(' ')
                        || selectedWorker.id
                      }
                      isEditJobsOpen={isEditJobsOpen}
                      onEditJobsOpenChange={setIsEditJobsOpen}
                    />
                  </div>
                ) : (
                  /* ── Workers nav: Health Conditions only ── */
                  <>
                    {/* Worker header — hidden when Wizard is active */}
                    {!isWizardOpen && (
                      <div className="wp-worker-header">
                        <div style={{ display: 'flex', alignItems: 'baseline', gap: 24, flex: 1, flexWrap: 'wrap' }}>
                          <div className="wp-worker-id">
                            <span className="wp-worker-id-label">ID Number:</span>
                            <span className="wp-worker-id-value">{selectedWorker.id}</span>
                          </div>
                          <div className="wp-worker-meta">
                            {(selectedWorker.first_name || selectedWorker.surname) && (
                              <span>
                                Name: <strong>
                                  {[selectedWorker.first_name, selectedWorker.surname].filter(Boolean).join(' ')}
                                </strong>
                              </span>
                            )}
                            <span>Jobs evaluated: <strong>{selectedWorker.evaluated_for_jobs.length}</strong></span>
                          </div>
                        </div>
                        {archivedWorkerIds.has(selectedWorker.id) && (
                          <button
                            className="wp-btn-secondary"
                            onClick={() => toggleArchiveStatus(selectedWorker.id)}
                            style={{ alignSelf: 'center', display: 'flex', alignItems: 'center', gap: '6px' }}
                          >
                            <ArchiveIcon />
                            Unarchive Worker
                          </button>
                        )}
                      </div>
                    )}

                    {/* Health Conditions */}
                    {isWizardOpen ? (
                      <div className="wp-section wp-section--wizard">
                        <HealthConditionWizard
                          ref={wizardRef}
                          workerId={selectedWorker.id}
                          currentConditions={conditions}
                          allCoreSets={availableCoreSets}
                          onClose={() => {
                            setIsWizardOpen(false);
                            setHealthWizardStep('select');
                          }}
                          onSaved={() => {
                            setLoadingConditions(true);
                            fetchHealthConditions(selectedWorker.id)
                              .then(r => setConditions(r.conditions))
                              .catch(e => console.error('fetchHealthConditions:', e))
                              .finally(() => setLoadingConditions(false));
                          }}
                          onStepChange={setHealthWizardStep}
                        />
                      </div>
                    ) : (
                      <div className="wp-section">
                        <div className="wp-section-header">
                          <h2 className="wp-section-title">Current Health Conditions</h2>

                          <div className="wp-search-wrapper" style={{ flex: 1, maxWidth: 300, marginBottom: 0 }}>
                            <span className="wp-search-icon"><SearchIcon /></span>
                            <input type="text" className="wp-search-input"
                              placeholder="Search conditions..." value={conditionSearchQuery}
                              onChange={e => setConditionSearchQuery(e.target.value)}
                              onFocus={() => setIsConditionSearchFocused(true)}
                              onBlur={() => setIsConditionSearchFocused(false)} />
                            {conditionSearchQuery.length > 0 ? (
                              <span className="wp-search-action-icon" onMouseDown={(e) => { e.preventDefault(); setConditionSearchQuery(''); }}>
                                <XIcon />
                              </span>
                            ) : isConditionSearchFocused ? (
                              <span className="wp-search-action-icon">
                                <ArrowRightIcon />
                              </span>
                            ) : null}
                          </div>

                          {/* Core Set filter dropdown */}
                          <div className="wp-dots-wrapper" style={{ position: 'relative' }} ref={coreSetDropdownRef}>
                            <button
                              className={`wp-btn-dots ${coreSetFilterOpen || selectedCoreSets.length > 0 ? 'active' : ''}`}
                              id="btn-coreset-filter"
                              onClick={() => setCoreSetFilterOpen(v => !v)}
                              aria-label="Filter by Core Set"
                              title="Filter by Core Set"
                              style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '6px 12px', width: 'auto' }}
                            >
                              <FilterIcon />
                              <span style={{ fontSize: '0.8rem', fontWeight: 500 }}>Core Set</span>
                              {selectedCoreSets.length > 0 && (
                                <span style={{
                                  background: '#ffffff', color: '#0f2233', borderRadius: '99px',
                                  fontSize: '0.7rem', fontWeight: 700, padding: '1px 7px', marginLeft: 2
                                }}>{selectedCoreSets.length}</span>
                              )}
                            </button>
                            {coreSetFilterOpen && (
                              <div className="wp-dropdown" id="coreset-filter-dropdown" style={{ minWidth: 260, maxHeight: 340, overflowY: 'auto' }}>
                                <div style={{ padding: '6px 12px 4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'rgba(255,255,255,0.5)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Filter by Core Set</span>
                                  {selectedCoreSets.length > 0 && (
                                    <button
                                      onClick={() => setSelectedCoreSets([])}
                                      style={{ background: 'none', border: 'none', color: '#ffffff', cursor: 'pointer', fontSize: '0.75rem', padding: 0 }}
                                    >Clear all</button>
                                  )}
                                </div>
                                <div style={{ height: 1, background: 'rgba(255,255,255,0.08)', margin: '4px 0' }} />
                                {availableCoreSets.length === 0 ? (
                                  <div style={{ padding: '10px 12px', color: 'rgba(255,255,255,0.4)', fontSize: '0.82rem' }}>No core sets available</div>
                                ) : (
                                  availableCoreSets.map(cs => {
                                    const checked = selectedCoreSets.includes(cs);
                                    return (
                                      <button
                                        key={cs}
                                        className="wp-dropdown-item"
                                        onClick={(e) => {
                                          e.stopPropagation();
                                          setSelectedCoreSets(prev =>
                                            checked ? prev.filter(x => x !== cs) : [...prev, cs]
                                          );
                                        }}
                                        style={{ display: 'flex', alignItems: 'center', gap: 10 }}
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
                                        <span style={{ fontSize: '0.82rem' }}>{cs}</span>
                                      </button>
                                    );
                                  })
                                )}
                              </div>
                            )}
                          </div>

                          <div className="wp-section-actions">
                            <button className="wp-btn-primary" id="btn-modify-health" onClick={() => {
                              setHealthWizardStep('select');
                              setIsWizardOpen(true);
                            }}>
                              <EditIcon /> Modify Health Conditions
                            </button>
                            <div className="wp-dots-wrapper" ref={dotsMenuRef}>
                              <button className={`wp-btn-dots ${dotsMenuOpen ? 'active' : ''}`}
                                id="btn-overflow-menu"
                                onClick={() => setDotsMenuOpen(v => !v)}
                                aria-label="More options">
                                <DotsIcon />
                              </button>
                              {dotsMenuOpen && (
                                <div className="wp-dropdown" id="overflow-dropdown">
                                  <button
                                    className="wp-dropdown-item"
                                    id="btn-save-pdf"
                                    disabled={isExportingPdf}
                                    onClick={handleSavePdf}
                                  >
                                    {isExportingPdf ? (
                                      <>
                                        <div className="wp-spinner wp-spinner-small" /> Generating PDF…
                                      </>
                                    ) : (
                                      <>
                                        <PdfIcon /> Save PDF
                                      </>
                                    )}
                                  </button>
                                  {!archivedWorkerIds.has(selectedWorker.id) && (
                                    <button
                                      className="wp-dropdown-item"
                                      id="btn-archive-worker"
                                      onClick={() => {
                                        setDotsMenuOpen(false);
                                        toggleArchiveStatus(selectedWorker.id);
                                      }}
                                    >
                                      <ArchiveIcon /> Archive Worker
                                    </button>
                                  )}
                                </div>
                              )}
                            </div>
                          </div>
                        </div>

                        <div className="wp-table-wrapper" style={{ position: 'relative' }}>
                          {loadingConditions && conditions.length > 0 && (
                            <div className="wp-table-loading" style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, backgroundColor: 'rgba(26, 42, 74, 0.4)', zIndex: 10 }}>
                              <div className="wp-spinner" />
                            </div>
                          )}
                          {loadingConditions && conditions.length === 0 ? (
                            <div className="wp-table-loading">
                              <div className="wp-spinner" />
                              <span>Loading health conditions…</span>
                            </div>
                          ) : (
                            <table className="wp-table" id="health-conditions-table" style={{ opacity: loadingConditions ? 0.6 : 1, transition: 'opacity 0.2s' }}>
                              <colgroup>
                                <col style={{ width: '15%' }} />
                                <col style={{ width: '40%' }} />
                                <col style={{ width: '30%' }} />
                                <col style={{ width: '15%' }} />
                              </colgroup>
                              <thead>
                                <tr>
                                  <th
                                    className={`wp-th-sortable${sortRules.some(rule => rule.col === 'icf_code') ? ' wp-th-sorted' : ''}`}
                                    onClick={() => handleSort('icf_code')}
                                   >
                                     ICF Code{' '}
                                     <QualifierTooltip content={<IcfCodeGuide />} align="left">
                                       <img src="./question.png" alt="Help" className="wp-help-icon-img" onClick={(e) => e.stopPropagation()} />
                                     </QualifierTooltip>{' '}
                                     {sortIcon('icf_code')}
                                  </th>
                                  <th
                                    className={`wp-th-sortable${sortRules.some(rule => rule.col === 'name') ? ' wp-th-sorted' : ''}`}
                                    onClick={() => handleSort('name')}
                                    title="Sort by Code Name"
                                  >
                                    Code Name {sortIcon('name')}
                                  </th>
                                  <th>Core Set</th>
                                  <th
                                    className={`wp-th-sortable${sortRules.some(rule => rule.col === 'eff_qualifier') ? ' wp-th-sorted' : ''}`}
                                    onClick={() => handleSort('eff_qualifier')}
                                  >
                                    Qualifier{' '}
                                    <QualifierTooltip content={<QualifierHeaderGuide />} align="right">
                                       <img src="./question.png" alt="Help" className="wp-help-icon-img" onClick={(e) => e.stopPropagation()} />
                                    </QualifierTooltip>{' '}
                                    {sortIcon('eff_qualifier')}
                                  </th>
                                </tr>
                              </thead>
                              <tbody>
                                {filteredConditions.map((c, i) => {
                                  const eff = Math.max(c.bf_qualifier ?? 0, c.ap1_qualifier ?? 0);
                                  const isExpanded = expandedConditionCode === c.icf_code;
                                  const parsedDescription = parseConditionDescription(c.description || '');
                                  return [
                                    <tr
                                      key={`${c.icf_code}-${i}`}
                                      className={`wp-condition-row${isExpanded ? ' is-expanded' : ''}`}
                                      onClick={() => setExpandedConditionCode(prev => prev === c.icf_code ? null : c.icf_code)}
                                    >
                                      <td>
                                        <div className="wp-icf-code-cell">
                                          <span className={`wp-row-expander-arrow${isExpanded ? ' is-expanded' : ''}`} aria-hidden="true">
                                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                              <polyline points="6 9 12 15 18 9"></polyline>
                                            </svg>
                                          </span>
                                          <span className="wp-icf-code">{c.icf_code}</span>
                                        </div>
                                      </td>
                                      <td>
                                        <div className="wp-icf-name-cell">
                                          <span className="wp-icf-name">{c.icf_name || '—'}</span>
                                        </div>
                                      </td>
                                      <td><span className="wp-icf-category" style={{ fontSize: '0.75rem', opacity: 0.8 }}>{(c.core_sets || []).join(', ') || '—'}</span></td>
                                      <td>
                                          <QualifierTooltip content={<QualifierBadgeGuide q={eff} />} align="right" width={230}>
                                           <span className={`wp-qualifier-badge wp-qualifier-badge--eff wp-eff-${eff}`}>
                                             {eff}
                                           </span>
                                         </QualifierTooltip>
                                      </td>
                                    </tr>,
                                    isExpanded ? (
                                      <tr key={`${c.icf_code}-${i}-detail`} className="wp-condition-detail-row">
                                        <td />
                                        <td colSpan={1}>
                                          <div className="wp-condition-description">
                                            {c.description ? (
                                              <>
                                                {parsedDescription.main && (
                                                  <p className="wp-condition-description-main">{parsedDescription.main}</p>
                                                )}
                                                {parsedDescription.inclusion && (
                                                  <div className="wp-condition-description-section">
                                                    <div className="wp-condition-description-label">Inclusion</div>
                                                    <p className="wp-condition-description-text">{parsedDescription.inclusion}</p>
                                                  </div>
                                                )}
                                                {parsedDescription.exclusion && (
                                                  <div className="wp-condition-description-section">
                                                    <div className="wp-condition-description-label">Exclusion</div>
                                                    <p className="wp-condition-description-text">{parsedDescription.exclusion}</p>
                                                  </div>
                                                )}
                                              </>
                                            ) : (
                                              'No ontology description available for this ICF code.'
                                            )}
                                          </div>
                                        </td>
                                        <td />
                                        <td />
                                      </tr>
                                    ) : null,
                                  ];
                                })}
                              </tbody>
                            </table>
                          )}

                          {!loadingConditions && conditions.length === 0 && (
                            <div className="wp-table-empty visible">
                              <p>No health conditions recorded for this worker.</p>
                              <p className="wp-table-empty-hint">
                                Data is loaded from the ontology — ensure this worker has
                                <code> isInHealthCondition</code> triples.
                              </p>
                            </div>
                          )}
                        </div>
                      </div>
                    )}
                  </>
                )}
              </div>

            ) : (
              /* ── No worker selected ── */
              <div className="wp-empty-state">
                {activeTab === 'archived' && archivedWorkersList.length === 0 ? (
                  <>
                    <div className="wp-empty-icon" style={{ opacity: 0.9 }}>
                      <div style={{
                        width: 64, height: 64,
                        backgroundColor: '#ffffff',
                        maskImage: 'url(./Vector.png)',
                        maskSize: 'contain',
                        maskRepeat: 'no-repeat',
                        maskPosition: 'center',
                        WebkitMaskImage: 'url(./Vector.png)',
                        WebkitMaskSize: 'contain',
                        WebkitMaskRepeat: 'no-repeat',
                        WebkitMaskPosition: 'center'
                      }} />
                    </div>
                    <h3 className="wp-empty-title">
                      No workers are archived yet!
                    </h3>
                    <p className="wp-empty-subtitle">
                      To archive a worker, open their information screen, click the Archive button.
                    </p>
                  </>
                ) : (
                  <>
                    <div className="wp-empty-icon" style={{ opacity: 0.9 }}>
                      <div style={{
                        width: 64, height: 64,
                        backgroundColor: '#ffffff',
                        maskImage: 'url(./User_scan_fill.png)',
                        maskSize: 'contain',
                        maskRepeat: 'no-repeat',
                        maskPosition: 'center',
                        WebkitMaskImage: 'url(./User_scan_fill.png)',
                        WebkitMaskSize: 'contain',
                        WebkitMaskRepeat: 'no-repeat',
                        WebkitMaskPosition: 'center'
                      }} />
                    </div>
                    <h3 className="wp-empty-title">
                      {workers.length === 0 ? 'No workers in ontology' : 'No worker selected'}
                    </h3>
                    <p className="wp-empty-subtitle">
                      {workers.length === 0
                        ? 'The ontology does not contain any Person individuals with job evaluations.'
                        : 'Select a worker from the list on the left to view their health conditions.'}
                    </p>
                  </>
                )}
              </div>
            )}
          </div>
        </main>
          </>
        )}
      </div>

      {/* ── Import Workers Modal ── */}
      {importModalOpen && (
        <div
          className="wp-modal-backdrop"
          onClick={() => {
            if (importPhase === 'done' || importPhase === 'error' || importPhase === 'instructions') {
              setImportModalOpen(false);
              setImportPhase('idle');
            }
          }}
        >
          <div className="wp-modal" onClick={e => e.stopPropagation()}>
            {/* Instructions */}
            {importPhase === 'instructions' && (
              <>
                <div className="uom-icon-wrapper" style={{ borderColor: 'rgba(77, 217, 192, 0.3)', margin: '0 auto 12px' }}>
                  <svg className="uom-icon" style={{ color: '#4DD9C0' }} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                  </svg>
                </div>
                <h3 className="wp-modal-title" style={{ marginBottom: 6 }}>Import Workers Dataset</h3>
                <p className="wp-modal-sub" style={{ fontSize: '0.8rem', color: 'rgba(255,255,255,0.7)', lineHeight: 1.4, marginBottom: 12 }}>
                  To import new workers or update existing ones, upload a local SQL file. If a worker already exists with updated parameters, it will be updated; if identical, it will be skipped.
                </p>

                <div style={{ alignSelf: 'stretch', textAlign: 'left', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)', borderRadius: 10, padding: '12px 16px', marginBottom: 16 }}>
                  <h4 style={{ fontSize: '0.8rem', fontWeight: 600, color: '#ffffff', marginBottom: 6 }}>Requirements & Schema:</h4>
                  <ul style={{ fontSize: '0.74rem', color: 'rgba(255,255,255,0.65)', paddingLeft: 14, margin: '0 0 10px 0', lineHeight: 1.5 }}>
                    <li>
                      <strong style={{ color: '#ffffff' }}>person</strong>: <code>person_id</code> (PRIMARY KEY, unique, alphanumeric), <code>first_name</code>, <code>surname</code> (optional: <code>TIN</code>, <code>city</code>, <code>country</code>, <code>zip_code</code>, <code>birthday</code>)
                    </li>
                    <li>
                      <strong style={{ color: '#ffffff' }}>hc_descriptor</strong>: <code>person_id</code>, <code>icf_code</code> (ontology ICF codes with prefix b, d, or s), <code>qualifier</code> (integer strictly from 0 to 4)
                    </li>
                    <li>
                      <strong style={{ color: '#ffffff' }}>job_evaluation</strong> (optional): <code>person_id</code>, <code>job_id</code> (existing job roles in ontology, e.g. Job_AssemblyWorker)
                    </li>
                  </ul>

                  <h4 style={{ fontSize: '0.8rem', fontWeight: 600, color: '#ffffff', marginBottom: 6 }}>SQL Schema Example:</h4>
                  <pre style={{ margin: 0, padding: '8px 10px', background: 'rgba(0,0,0,0.25)', border: '1px solid rgba(255,255,255,0.06)', borderRadius: 6, fontSize: '0.7rem', color: '#e2e8f0', fontFamily: 'monospace', whiteSpace: 'pre-wrap', wordBreak: 'break-word', lineHeight: 1.4 }}>{`CREATE TABLE person (
  person_id TEXT PRIMARY KEY, first_name TEXT, surname TEXT
);
CREATE TABLE hc_descriptor (
  person_id TEXT, icf_code TEXT, qualifier INT
);
CREATE TABLE job_evaluation (
  person_id TEXT, job_id TEXT
);`}</pre>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, alignSelf: 'stretch' }}>
                  <button className="uom-btn-primary" onClick={triggerFileSelection}>
                    Select SQL File
                  </button>
                  <button className="uom-btn-secondary" onClick={() => { setImportModalOpen(false); setImportPhase('idle'); }}>
                    Cancel
                  </button>
                </div>
              </>
            )}

            {/* Uploading */}
            {importPhase === 'uploading' && (
              <>
                <div className="wp-modal-icon">
                  <div className="wp-spinner" style={{ width: 40, height: 40, borderWidth: 3 }} />
                </div>
                <h3 className="wp-modal-title">Validation & Import in progress…</h3>
                <p className="wp-modal-sub">
                  Checking ontology criteria and executing R2RML pipeline…
                </p>
              </>
            )}

            {/* Picking file */}
            {importPhase === 'picking' && (
              <>
                <div className="uom-icon-wrapper" style={{ borderColor: 'rgba(77, 217, 192, 0.3)', margin: '0 auto 12px' }}>
                  <svg className="uom-icon" style={{ color: '#4DD9C0' }} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 19a2 2 0 01-2-2V7a2 2 0 012-2h4l2 2h4a2 2 0 012 2v1M5 19h14a2 2 0 002-2v-5a2 2 0 00-2-2H9a2 2 0 00-2 2v5a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <h3 className="wp-modal-title">Opening file dialog…</h3>
              </>
            )}

            {/* Success */}
            {importPhase === 'done' && importResult && (
              <>
                <div
                  className="uom-icon-wrapper"
                  style={{
                    borderColor: (importResult.persons_added > 0 || (importResult.persons_updated || 0) > 0)
                      ? 'rgba(34, 197, 94, 0.35)'
                      : 'rgba(251, 191, 36, 0.35)',
                    background: (importResult.persons_added > 0 || (importResult.persons_updated || 0) > 0)
                      ? 'rgba(34, 197, 94, 0.08)'
                      : 'rgba(251, 191, 36, 0.08)',
                    margin: '0 auto 12px',
                  }}
                >
                  {(importResult.persons_added > 0 || (importResult.persons_updated || 0) > 0) ? (
                    <svg
                      className="uom-icon"
                      style={{ color: '#22c55e' }}
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                      strokeWidth={2.8}
                    >
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  ) : (
                    <svg
                      className="uom-icon"
                      style={{ color: '#fbbf24' }}
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                      strokeWidth={2}
                    >
                      <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                  )}
                </div>

                <h3 className="wp-modal-title">
                  {importResult.persons_added > 0 && (importResult.persons_updated || 0) > 0
                    ? `${importResult.persons_added} added, ${importResult.persons_updated} updated`
                    : importResult.persons_added > 0
                      ? `${importResult.persons_added} worker${importResult.persons_added > 1 ? 's' : ''} imported`
                      : (importResult.persons_updated || 0) > 0
                        ? `${importResult.persons_updated} worker${importResult.persons_updated! > 1 ? 's' : ''} updated`
                        : 'No changes required'}
                </h3>

                {(importResult.persons_added > 0 || (importResult.persons_updated || 0) > 0) && (
                  <div className="wp-import-summary-row">
                    <div className="wp-import-summary-item">
                      <span className="wp-import-summary-val">{importResult.persons_added}</span>
                      <span className="wp-import-summary-lbl">New</span>
                    </div>
                    <div className="wp-import-summary-item">
                      <span className="wp-import-summary-val">{importResult.persons_updated || 0}</span>
                      <span className="wp-import-summary-lbl">Updated</span>
                    </div>
                    <div className="wp-import-summary-item">
                      <span className="wp-import-summary-val">{importResult.icf_valid}</span>
                      <span className="wp-import-summary-lbl">ICF Descriptors</span>
                    </div>
                  </div>
                )}

                {importResult.skipped_ids && importResult.skipped_ids.length > 0 && (
                  <div className="wp-import-skipped-alert">
                    <strong>Identical skipped:</strong> {importResult.skipped_ids.length} worker{importResult.skipped_ids.length > 1 ? 's' : ''} already present with identical data ({importResult.skipped_ids.join(', ')}).
                  </div>
                )}

                {importResult.details && importResult.details.length > 0 && (
                  <div className="wp-imported-details-section">
                    <h4 className="wp-imported-details-title">Processed Workers Details</h4>
                    <div className="wp-imported-details-list">
                      {importResult.details.map(person => {
                        const icfsText = person.icfs.length > 0
                          ? (person.icfs.length <= 6
                            ? person.icfs.join(', ')
                            : person.icfs.slice(0, 5).join(', ') + ` and ${person.icfs.length - 5} more`)
                          : 'None';
                        const jobsText = person.jobs.length > 0
                          ? person.jobs.map(j => j.replace(/_/g, ' ')).join(', ')
                          : 'None';

                        return (
                          <div key={person.person_id} className="wp-imported-person-card">
                            <div className="wp-imported-person-header">
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                <span className="wp-imported-person-name">{person.fullname}</span>
                                <span className={`wp-val-badge ${person.is_updated ? 'wp-val-badge-ontology_conflict' : 'wp-val-badge-health_condition'}`}>
                                  {person.is_updated ? 'Updated' : 'New'}
                                </span>
                              </div>
                              <span className="wp-imported-person-id">{person.person_id}</span>
                            </div>
                            <div className="wp-imported-person-body">
                              <div className="wp-imported-person-sublist">
                                <span className="wp-imported-sublist-lbl">ICF Descriptors:</span>{' '}
                                <span className="wp-imported-person-items">{icfsText}</span>
                              </div>
                              <div className="wp-imported-person-sublist">
                                <span className="wp-imported-sublist-lbl">Evaluated Jobs:</span>{' '}
                                <span className="wp-imported-person-items">{jobsText}</span>
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                <button
                  className="uom-btn-secondary"
                  style={{ marginTop: 22 }}
                  onClick={() => { setImportModalOpen(false); setImportPhase('idle'); }}
                >
                  Close
                </button>
              </>
            )}

            {/* Error / Validation Failure */}
            {importPhase === 'error' && (
              <>
                <div className="uom-icon-wrapper" style={{ borderColor: 'rgba(239, 68, 68, 0.3)', margin: '0 auto 12px' }}>
                  <svg className="uom-icon uom-icon-warning" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                  </svg>
                </div>
                <h3 className="wp-modal-title" style={{ marginBottom: 4 }}>
                  {importResult?.validation_errors && importResult.validation_errors.length > 0
                    ? 'Import Blocked'
                    : 'Import Failed'}
                </h3>
                <p className="wp-modal-sub" style={{ fontSize: '0.8rem', color: 'rgba(255,255,255,0.7)', marginBottom: 10, lineHeight: 1.4 }}>
                  {importResult?.validation_errors && importResult.validation_errors.length > 0
                    ? "The SQL file does not meet the required integrity criteria. The import was stopped to prevent conflicts or anomalies in the ontology."
                    : (importError || 'An error occurred while processing the file.')}
                </p>

                {importResult?.validation_errors && importResult.validation_errors.length > 0 && (
                  <>
                    <div className="wp-val-count-badge">
                      ⚠️ {importResult.validation_errors.length} {importResult.validation_errors.length === 1 ? 'issue to resolve' : 'issues to resolve'}
                    </div>

                    <div className="wp-val-errors-container">
                      {importResult.validation_errors.map((err, idx) => {
                        let badgeLabel = 'General';
                        let badgeClass = 'wp-val-badge-schema';

                        if (err.category === 'schema') {
                          badgeLabel = 'Structure / Schema';
                          badgeClass = 'wp-val-badge-schema';
                        } else if (err.category === 'person') {
                          badgeLabel = 'Person Details';
                          badgeClass = 'wp-val-badge-person';
                        } else if (err.category === 'health_condition') {
                          badgeLabel = 'ICF Condition / Qualifier';
                          badgeClass = 'wp-val-badge-health_condition';
                        } else if (err.category === 'job') {
                          badgeLabel = 'Job Role';
                          badgeClass = 'wp-val-badge-job';
                        } else if (err.category === 'ontology_conflict') {
                          badgeLabel = 'Ontology Conflict';
                          badgeClass = 'wp-val-badge-ontology_conflict';
                        }

                        return (
                          <div key={idx} className="wp-val-error-card">
                            <div className="wp-val-card-header">
                              <span className={`wp-val-badge ${badgeClass}`}>{badgeLabel}</span>
                              {err.person_id && (
                                <span className="wp-val-pill">Worker: {err.person_id}</span>
                              )}
                              {err.field && (
                                <span className="wp-val-pill">Field: {err.field}</span>
                              )}
                            </div>
                            <p className="wp-val-msg">{err.message}</p>
                            {err.fix_hint && (
                              <div className="wp-val-hint">
                                <span>💡</span>
                                <span><strong>Hint:</strong> {err.fix_hint}</span>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </>
                )}

                <div style={{ display: 'flex', flexDirection: 'column', gap: 8, alignSelf: 'stretch', marginTop: 10 }}>
                  <button className="uom-btn-primary" onClick={triggerFileSelection}>
                    Select another SQL file
                  </button>
                  <button
                    className="uom-btn-secondary"
                    onClick={() => { setImportModalOpen(false); setImportPhase('idle'); }}
                  >
                    Close
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* ── PDF Export Notification Toast ── */}
      {pdfToast && (
        <div className={`wp-pdf-toast ${pdfToast.type}`}>
          <div className="wp-pdf-toast-icon">
            {pdfToast.type === 'success' ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="20 6 9 17 4 12" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="12" r="10" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            )}
          </div>
          <div className="wp-pdf-toast-body">
            <span className="wp-pdf-toast-msg">{pdfToast.message}</span>
            {pdfToast.filePath && (
              <div className="wp-pdf-toast-actions">
                <button
                  className="wp-pdf-toast-action-btn"
                  onClick={() => {
                    const electronAPI = (window as any).electronAPI;
                    if (electronAPI?.showItemInFolder && pdfToast.filePath) {
                      electronAPI.showItemInFolder(pdfToast.filePath);
                    }
                  }}
                >
                  Show in folder
                </button>
              </div>
            )}
          </div>
          <button
            className="wp-pdf-toast-close"
            onClick={() => setPdfToast(null)}
            aria-label="Close"
          >
            <XIcon />
          </button>
        </div>
      )}
    </div>
  );
}
