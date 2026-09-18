import { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import { createPortal } from 'react-dom';
import './JobPositionsView.css';
import './UploadOntologyModal.css';
import {
  QualifierTooltip,
  SkillCategoryGuide,
  OnetScoreGuide,
} from './QualifierTooltip';
import {
  fetchAllJobs,
  fetchJobImportance,
  fetchJobProfile,
  fetchWorkers,
  type JobEntry,
  type ImportanceEntry,
  type JobSkillEntry,
  type Worker,
} from '../api/semanticService';

/* ─────────────────────────────────────────────
   Icons
   ───────────────────────────────────────────── */
const SearchIcon = () => (
  <img src="./Search.png" alt="Search" className="wp-search-icon-img" />
);

const FilterIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
  </svg>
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

const XIcon = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
  </svg>
);

const ArrowRightIcon = () => (
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="5" y1="12" x2="19" y2="12"></line>
    <polyline points="12 5 19 12 12 19"></polyline>
  </svg>
);


const RefreshIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="23 4 23 10 17 10" /><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" />
  </svg>
);

const LayersIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <polygon points="12 2 2 7 12 12 22 7 12 2" />
    <polyline points="2 17 12 22 22 17" />
    <polyline points="2 12 12 17 22 12" />
  </svg>
);

const UsersIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
    <circle cx="9" cy="7" r="4" />
    <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
    <path d="M16 3.13a4 4 0 0 1 0 7.75" />
  </svg>
);

const TableIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <rect x="3" y="3" width="18" height="18" rx="2" />
    <line x1="3" y1="9" x2="21" y2="9" />
    <line x1="3" y1="15" x2="21" y2="15" />
    <line x1="9" y1="3" x2="9" y2="21" />
  </svg>
);

/* ─────────────────────────────────────────────
   Loading Screen Component
   ───────────────────────────────────────────── */
interface LoadingScreenProps {
  status: any;
  error?: string | null;
  onRetry?: () => void;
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
        {onRetry && (
          <button className="wp-btn-primary" onClick={onRetry} style={{ marginTop: 24 }}>
            <RefreshIcon /> Retry
          </button>
        )}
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
      <div className="wp-loading-orb">
        <div className="wp-orb-logo-container">
          <img src="./logo-rientra.png" alt="Loading" className="wp-orb-logo-img" />
        </div>
      </div>
      <h3 className="wp-loading-title">
        {phase}
        <span className="wp-loading-dots">{dots}</span>
      </h3>
      <p className="wp-loading-sub">
        {status?.message || 'Initialising Pellet OWL-DL reasoner and dataset snapshot cache…'}
      </p>
    </div>
  );
}

/* ─────────────────────────────────────────────
   Helpers
   ───────────────────────────────────────────── */
function formatLabel(id: string): string {
  return id
    .replace(/^Job_/, '')
    .replace(/^([a-z]\d+[-_]?)/i, '')
    .replace(/([A-Z])/g, ' $1')
    .replace(/_/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function normalizeSkillKey(id: string): string {
  return id
    .replace(/^Job_/, '')
    .replace(/^([a-z]\d+[-_]?)/i, '')
    .replace(/[^a-zA-Z0-9]/g, '')
    .toLowerCase();
}

type SkillDomain = 'Physical & Motor' | 'Sensory & Perceptual' | 'Cognitive & Mental' | 'Psychomotor & Control' | 'General Skill';

function categorizeSkill(skillId: string): SkillDomain {
  const s = skillId.toLowerCase();
  if (
    s.includes('strength') || s.includes('stamina') || s.includes('flexibility') ||
    s.includes('equilibrium') || s.includes('body') || s.includes('effort') ||
    s.includes('lift') || s.includes('climb') || s.includes('bend')
  ) {
    return 'Physical & Motor';
  }
  if (
    s.includes('vision') || s.includes('hearing') || s.includes('sound') ||
    s.includes('auditory') || s.includes('depth') || s.includes('glare') ||
    s.includes('speech') || s.includes('color') || s.includes('sens')
  ) {
    return 'Sensory & Perceptual';
  }
  if (
    s.includes('reasoning') || s.includes('attention') || s.includes('memory') ||
    s.includes('ordering') || s.includes('problem') || s.includes('math') ||
    s.includes('comprehension') || s.includes('idea') || s.includes('spatial') ||
    s.includes('originality') || s.includes('perceptualspeed')
  ) {
    return 'Cognitive & Mental';
  }
  if (
    s.includes('dexterity') || s.includes('steadiness') || s.includes('coordination') ||
    s.includes('speed') || s.includes('reaction') || s.includes('precision') ||
    s.includes('finger') || s.includes('wrist') || s.includes('arm') || s.includes('rate')
  ) {
    return 'Psychomotor & Control';
  }
  return 'General Skill';
}

interface FlattenedSkill {
  id: string;
  name: string;
  category: SkillDomain;
  score: number;
  anchor: number; // 0, 1, 2, 4
  importanceLabel: 'High Important' | 'Medium Important' | 'Low Important' | 'Not Important';
}

/* ─────────────────────────────────────────────
   Props & Main Component: JobPositionsView
   ───────────────────────────────────────────── */
interface JobPositionsViewProps {
  isReady?: boolean;
  serviceStatus?: any;
  serviceError?: string | null;
  archivedWorkerIds?: Set<string>;
  onRetry?: () => void;
  onSelectWorker?: (workerId: string) => void;
  isSidebarOpen?: boolean;
  onToggleSidebar?: () => void;
  selectedJobId?: string | null;
  onSelectJobId?: (jobId: string | null) => void;
}

export default function JobPositionsView({
  isReady = true,
  serviceStatus,
  serviceError,
  archivedWorkerIds,
  onRetry,
  onSelectWorker,
  isSidebarOpen = true,
  onToggleSidebar,
  selectedJobId: propSelectedJobId,
  onSelectJobId: propOnSelectJobId,
}: JobPositionsViewProps) {
  const [jobs, setJobs] = useState<JobEntry[]>([]);
  const [internalSelectedJobId, setInternalSelectedJobId] = useState<string | null>(null);
  const selectedJobId = propSelectedJobId !== undefined ? propSelectedJobId : internalSelectedJobId;
  const setSelectedJobId = (id: string | null) => {
    if (propOnSelectJobId) {
      propOnSelectJobId(id);
    } else {
      setInternalSelectedJobId(id);
    }
  };
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [loadingJobs, setLoadingJobs] = useState(true);
  const [jobsError, setJobsError] = useState<string | null>(null);

  // Detail state for selected job
  const [importanceData, setImportanceData] = useState<ImportanceEntry[]>([]);
  const [profileData, setProfileData] = useState<JobSkillEntry[]>([]);
  const [loadingDetail, setLoadingDetail] = useState(false);

  // UI state
  const [searchQuery, setSearchQuery] = useState('');
  const [skillSearchQuery, setSkillSearchQuery] = useState('');
  const [workerSearchQuery, setWorkerSearchQuery] = useState('');
  const [isJobSearchFocused, setIsJobSearchFocused] = useState(false);
  const [isWorkerSearchFocused, setIsWorkerSearchFocused] = useState(false);
  const [isSkillSearchFocused, setIsSkillSearchFocused] = useState(false);
  const [expandedSkillCode, setExpandedSkillCode] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'matrix' | 'workers' | 'table'>('matrix');
  const [selectedTiers, setSelectedTiers] = useState<string[]>([]);
  const [tierFilterOpen, setTierFilterOpen] = useState(false);
  const tierDropdownRef = useRef<HTMLDivElement>(null);

  // Sorting for Table tab
  type SortCol = 'name' | 'category' | 'importance' | 'score';
  const [sortCol, setSortCol] = useState<SortCol | null>(null);
  const [sortDir, setSortDir] = useState<'asc' | 'desc' | null>(null);

  // Import Modal
  const [importModalOpen, setImportModalOpen] = useState(false);

  /* ── Initial Load ── */
  const loadInitialData = useCallback(async () => {
    setLoadingJobs(true);
    setJobsError(null);
    try {
      const [fetchedJobs, fetchedWorkers] = await Promise.all([
        fetchAllJobs(),
        fetchWorkers().catch(() => [] as Worker[]),
      ]);
      setJobs(fetchedJobs);
      setWorkers(fetchedWorkers);
    } catch (err: any) {
      setJobsError(err?.message ?? 'Failed to load job positions.');
    } finally {
      setLoadingJobs(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  /* ── Load Job Details ── */
  useEffect(() => {
    if (!selectedJobId) return;
    let isCancelled = false;

    const loadDetails = async () => {
      setLoadingDetail(true);
      try {
        const [importance, profile] = await Promise.all([
          fetchJobImportance(selectedJobId).catch(() => [] as ImportanceEntry[]),
          fetchJobProfile(selectedJobId).catch(() => [] as JobSkillEntry[]),
        ]);
        if (!isCancelled) {
          setImportanceData(importance);
          setProfileData(profile);
        }
      } catch (e) {
        console.error('Error loading job details:', e);
      } finally {
        if (!isCancelled) setLoadingDetail(false);
      }
    };

    loadDetails();
    return () => {
      isCancelled = true;
    };
  }, [selectedJobId]);

  /* ── Dropdown outside click & ESC ── */
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (tierFilterOpen && tierDropdownRef.current && !tierDropdownRef.current.contains(event.target as Node)) {
        setTierFilterOpen(false);
      }
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (tierFilterOpen && event.key === 'Escape') {
        setTierFilterOpen(false);
      }
    }

    if (tierFilterOpen) {
      document.addEventListener('mousedown', handleClickOutside);
      document.addEventListener('keydown', handleKeyDown);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [tierFilterOpen]);

  /* ── Global ESC Key to Deselect Job ── */
  useEffect(() => {
    function handleGlobalKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        if (importModalOpen) {
          setImportModalOpen(false);
          return;
        }
        if (selectedJobId !== null) {
          setSelectedJobId(null);
        }
      }
    }

    document.addEventListener('keydown', handleGlobalKeyDown);
    return () => {
      document.removeEventListener('keydown', handleGlobalKeyDown);
    };
  }, [selectedJobId, importModalOpen]);

  /* ── Computed Data ── */
  const selectedJob = useMemo(() => {
    return jobs.find(j => j.id === selectedJobId) ?? null;
  }, [jobs, selectedJobId]);

  const filteredJobs = useMemo(() => {
    if (!searchQuery.trim()) return jobs;
    const q = searchQuery.toLowerCase();
    return jobs.filter(
      j => j.id.toLowerCase().includes(q) || formatLabel(j.id).toLowerCase().includes(q)
    );
  }, [jobs, searchQuery]);

  const evaluatedWorkers = useMemo(() => {
    if (!selectedJobId) return [];
    return workers.filter(
      w => (!archivedWorkerIds || !archivedWorkerIds.has(w.id)) &&
           w.evaluated_for_jobs &&
           w.evaluated_for_jobs.includes(selectedJobId)
    );
  }, [workers, selectedJobId, archivedWorkerIds]);

  /* ── Auto-fallback if workers tab is selected on a job with 0 workers ── */
  useEffect(() => {
    if (activeTab === 'workers' && evaluatedWorkers.length === 0) {
      setActiveTab('matrix');
    }
  }, [activeTab, evaluatedWorkers]);

  const filteredEvaluatedWorkers = useMemo(() => {
    if (!workerSearchQuery.trim()) return evaluatedWorkers;
    const q = workerSearchQuery.toLowerCase();
    return evaluatedWorkers.filter(w =>
      w.id.toLowerCase().includes(q) ||
      (w.first_name && w.first_name.toLowerCase().includes(q)) ||
      (w.surname && w.surname.toLowerCase().includes(q))
    );
  }, [evaluatedWorkers, workerSearchQuery]);

  // Combine importance and profile data into flat list
  // Combine importance and profile data into deduplicated flat list
  const allSkills: FlattenedSkill[] = useMemo(() => {
    const map = new Map<string, FlattenedSkill>();

    importanceData.forEach(entry => {
      const level = entry.importance_level;
      let anchor = 1;
      let importanceLabel: FlattenedSkill['importanceLabel'] = 'Low Important';

      if (level === 'isVeryImportantFor') {
        anchor = 4;
        importanceLabel = 'High Important';
      } else if (level === 'isImportantFor') {
        anchor = 2;
        importanceLabel = 'Medium Important';
      } else if (level === 'isSomewhatImportantFor') {
        anchor = 1;
        importanceLabel = 'Low Important';
      } else if (level === 'isLessImportantFor') {
        anchor = 0;
        importanceLabel = 'Not Important';
      }

      entry.skills.forEach(s => {
        const normKey = normalizeSkillKey(s.id);
        const existing = map.get(normKey);
        // Keep the entry with higher score or higher importance anchor
        if (!existing || s.score > existing.score || (s.score === existing.score && anchor > existing.anchor)) {
          map.set(normKey, {
            id: s.id,
            name: formatLabel(s.id),
            category: categorizeSkill(s.id),
            score: s.score,
            anchor,
            importanceLabel,
          });
        }
      });
    });

    profileData.forEach(p => {
      const normKey = normalizeSkillKey(p.id);
      if (!map.has(normKey)) {
        let anchor = 0;
        let importanceLabel: FlattenedSkill['importanceLabel'] = 'Not Important';
        if (p.score >= 75) { anchor = 4; importanceLabel = 'High Important'; }
        else if (p.score >= 50) { anchor = 2; importanceLabel = 'Medium Important'; }
        else if (p.score >= 25) { anchor = 1; importanceLabel = 'Low Important'; }

        map.set(normKey, {
          id: p.id,
          name: formatLabel(p.id),
          category: categorizeSkill(p.id),
          score: p.score,
          anchor,
          importanceLabel,
        });
      }
    });

    return Array.from(map.values());
  }, [importanceData, profileData]);

  // Filter skills based on search & selected tiers
  const filteredSkills = useMemo(() => {
    const filtered = allSkills.filter(s => {
      if (selectedTiers.length > 0 && !selectedTiers.includes(s.importanceLabel)) {
        return false;
      }
      if (skillSearchQuery.trim()) {
        const q = skillSearchQuery.toLowerCase();
        return (
          s.id.toLowerCase().includes(q) ||
          s.name.toLowerCase().includes(q) ||
          s.category.toLowerCase().includes(q) ||
          s.importanceLabel.toLowerCase().includes(q)
        );
      }
      return true;
    });

    if (sortCol && sortDir) {
      return [...filtered].sort((a, b) => {
        const mult = sortDir === 'asc' ? 1 : -1;
        if (sortCol === 'name') return mult * a.name.localeCompare(b.name);
        if (sortCol === 'category') return mult * a.category.localeCompare(b.category);
        if (sortCol === 'importance') {
          if (a.anchor !== b.anchor) return mult * (a.anchor - b.anchor);
          return mult * (a.score - b.score);
        }
        if (sortCol === 'score') return mult * (a.score - b.score);
        return 0;
      });
    }
    return filtered;
  }, [allSkills, selectedTiers, skillSearchQuery, sortCol, sortDir]);

  // Group skills by Tier for the Card Matrix view
  const tierGroups = useMemo(() => {
    const tiers = [
      {
        key: 'High Important',
        label: 'High Important',
        desc: 'High priority core capabilities (Score ≥ 75 / Anchor 3)',
        dotClass: 'very-important',
        barColor: '#ef4444',
        skills: filteredSkills.filter(s => s.importanceLabel === 'High Important'),
      },
      {
        key: 'Medium Important',
        label: 'Medium Important',
        desc: 'Essential operational skills (Score 50–74 / Anchor 2)',
        dotClass: 'important',
        barColor: '#f59e0b',
        skills: filteredSkills.filter(s => s.importanceLabel === 'Medium Important'),
      },
      {
        key: 'Low Important',
        label: 'Low Important',
        desc: 'Secondary support capabilities (Score 25–49 / Anchor 1)',
        dotClass: 'somewhat-important',
        barColor: '#3b82f6',
        skills: filteredSkills.filter(s => s.importanceLabel === 'Low Important'),
      },
      {
        key: 'Not Important',
        label: 'Not Important',
        desc: 'Supplementary skills (Score < 25 / Anchor 0)',
        dotClass: 'less-important',
        barColor: '#94a3b8',
        skills: filteredSkills.filter(s => s.importanceLabel === 'Not Important'),
      },
    ];

    if (selectedTiers.length > 0) {
      return tiers.filter(t => selectedTiers.includes(t.key));
    }
    return tiers;
  }, [filteredSkills, selectedTiers]);

  const handleSort = (col: SortCol) => {
    if (sortCol !== col) {
      setSortCol(col);
      setSortDir(col === 'score' || col === 'importance' ? 'desc' : 'asc');
    } else {
      if (col === 'score' || col === 'importance') {
        if (sortDir === 'desc') {
          setSortDir('asc');
        } else if (sortDir === 'asc') {
          setSortCol(null);
          setSortDir(null);
        } else {
          setSortDir('desc');
        }
      } else {
        if (sortDir === 'asc') {
          setSortDir('desc');
        } else if (sortDir === 'desc') {
          setSortCol(null);
          setSortDir(null);
        } else {
          setSortDir('asc');
        }
      }
    }
  };

  const sortIcon = (col: SortCol) => {
    if (sortCol !== col || !sortDir) return <img src="./up-down.png" alt="Sort" className="jp-sort-icon-img" />;
    if (col === 'score') {
      return <span className="wp-sort-badge">{sortDir === 'asc' ? '0-100' : '100-0'}</span>;
    }
    if (col === 'importance') {
      return <span className="wp-sort-badge">{sortDir === 'asc' ? 'Low-High' : 'High-Low'}</span>;
    }
    return <span className="wp-sort-badge">{sortDir === 'asc' ? 'a-z' : 'z-a'}</span>;
  };

  return (
    <>
      {/* ── Left Sidebar (Coherent with WorkersPage) ── */}
      <aside
        className={`wp-sidebar ${isSidebarOpen ? '' : 'wp-sidebar--closed'}`}
      >
        <div className="wp-sidebar-header">
          <span className="wp-sidebar-title">Job Positions</span>
          <button className="wp-icon-button" onClick={onToggleSidebar} aria-label="Close sidebar">
            <ListIcon />
          </button>
        </div>

        <div className="wp-search-wrapper">
          <span className="wp-search-icon"><SearchIcon /></span>
          <input
            id="job-search"
            type="text"
            className="wp-search-input"
            placeholder="Search by job name"
            value={searchQuery}
            onChange={e => setSearchQuery(e.target.value)}
            onFocus={() => setIsJobSearchFocused(true)}
            onBlur={() => setIsJobSearchFocused(false)}
          />
          {searchQuery.length > 0 ? (
            <span
              className="wp-search-action-icon"
              onMouseDown={(e) => { e.preventDefault(); setSearchQuery(''); }}
            >
              <XIcon />
            </span>
          ) : isJobSearchFocused ? (
            <span className="wp-search-action-icon">
              <ArrowRightIcon />
            </span>
          ) : null}
        </div>

        <div className="wp-sidebar-col-label">Job Title</div>

        <ul className="wp-worker-list" id="job-list">
          {loadingJobs && (
            <li className="wp-worker-item wp-worker-item--skeleton" aria-label="loading">
              <span className="wp-skeleton-line" />
            </li>
          )}

          {!loadingJobs && filteredJobs.map(j => {
            const isSelected = selectedJobId === j.id;
            return (
              <li
                key={j.id}
                className={`wp-worker-item ${isSelected ? 'selected' : ''}`}
                onClick={() => setSelectedJobId(j.id)}
                role="button"
                onKeyDown={e => e.key === 'Enter' && setSelectedJobId(j.id)}
                title={formatLabel(j.id)}
              >
                <span className="wp-worker-name">{formatLabel(j.id)}</span>
              </li>
            );
          })}

          {!loadingJobs && filteredJobs.length === 0 && (
            <li className="wp-worker-item wp-worker-item--empty">
              {jobsError ? 'Error loading jobs' : 'No results'}
            </li>
          )}
        </ul>

        <button
          className="wp-add-btn"
          id="btn-import-jobs"
          onClick={() => setImportModalOpen(true)}
        >
          <PlusIcon /> Import Jobs
        </button>
      </aside>

      {/* ── Main Panel ── */}
      <main className="wp-main">
        <div className="wp-panel">
          {!isReady ? (
            <LoadingScreen
              status={serviceStatus}
              error={serviceError}
              onRetry={onRetry}
            />
          ) : selectedJob ? (
            <div className="wp-content-fade">
              {/* Job Header */}
              <div className="wp-worker-header" style={{ paddingBottom: 12, marginBottom: 8 }}>
                <div className="wp-worker-id">
                  <h1 className="wp-worker-id-value" style={{ margin: 0, lineHeight: 1.2 }}>
                    {formatLabel(selectedJob.id)}
                  </h1>
                </div>
              </div>

              {/* Main Content Section */}
              <div className="wp-section jp-section">
                {/* ── View Switcher Tabs ── */}
                <div className="jp-tab-bar">
                  <button
                    className={`jp-tab-btn ${activeTab === 'matrix' ? 'active' : ''}`}
                    onClick={() => setActiveTab('matrix')}
                  >
                    <LayersIcon />
                    Skill Requirements
                    <span className="jp-tab-badge">{allSkills.length}</span>
                  </button>

                  {evaluatedWorkers.length > 0 && (
                    <button
                      className={`jp-tab-btn ${activeTab === 'workers' ? 'active' : ''}`}
                      onClick={() => setActiveTab('workers')}
                    >
                      <UsersIcon />
                      Evaluated Workers
                      <span className="jp-tab-badge">{evaluatedWorkers.length}</span>
                    </button>
                  )}

                  <button
                    className={`jp-tab-btn ${activeTab === 'table' ? 'active' : ''}`}
                    onClick={() => setActiveTab('table')}
                  >
                    <TableIcon />
                    Table View
                  </button>
                </div>

                {/* Section Controls */}
                <div className="wp-section-header" style={{ marginBottom: 0 }}>
                  {activeTab === 'workers' && evaluatedWorkers.length > 0 ? (
                    <div className="wp-search-wrapper" style={{ flex: 1, maxWidth: 320, marginBottom: 0 }}>
                      <span className="wp-search-icon"><SearchIcon /></span>
                      <input
                        type="text"
                        className="wp-search-input"
                        placeholder="Search workers by name or ID..."
                        value={workerSearchQuery}
                        onChange={e => setWorkerSearchQuery(e.target.value)}
                        onFocus={() => setIsWorkerSearchFocused(true)}
                        onBlur={() => setIsWorkerSearchFocused(false)}
                      />
                      {workerSearchQuery.length > 0 ? (
                        <span
                          className="wp-search-action-icon"
                          onMouseDown={(e) => { e.preventDefault(); setWorkerSearchQuery(''); }}
                        >
                          <XIcon />
                        </span>
                      ) : isWorkerSearchFocused ? (
                        <span className="wp-search-action-icon">
                          <ArrowRightIcon />
                        </span>
                      ) : null}
                    </div>
                  ) : (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, width: '100%', flexWrap: 'wrap' }}>
                      <div className="wp-search-wrapper" style={{ flex: 1, maxWidth: 300, marginBottom: 0 }}>
                        <span className="wp-search-icon"><SearchIcon /></span>
                        <input
                          type="text"
                          className="wp-search-input"
                          placeholder="Search skills or abilities..."
                          value={skillSearchQuery}
                          onChange={e => setSkillSearchQuery(e.target.value)}
                          onFocus={() => setIsSkillSearchFocused(true)}
                          onBlur={() => setIsSkillSearchFocused(false)}
                        />
                        {skillSearchQuery.length > 0 ? (
                          <span
                            className="wp-search-action-icon"
                            onMouseDown={(e) => { e.preventDefault(); setSkillSearchQuery(''); }}
                          >
                            <XIcon />
                          </span>
                        ) : isSkillSearchFocused ? (
                          <span className="wp-search-action-icon">
                            <ArrowRightIcon />
                          </span>
                        ) : null}
                      </div>

                      {/* Importance filter dropdown */}
                      <div className="wp-dots-wrapper" style={{ position: 'relative' }} ref={tierDropdownRef}>
                        <button
                          className={`wp-btn-dots ${tierFilterOpen || selectedTiers.length > 0 ? 'active' : ''}`}
                          id="btn-importance-filter"
                          onClick={() => setTierFilterOpen(v => !v)}
                          aria-label="Filter by Importance"
                          title="Filter by Importance"
                          style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '6px 12px', width: 'auto' }}
                        >
                          <FilterIcon />
                          <span style={{ fontSize: '0.8rem', fontWeight: 500 }}>Importance</span>
                          {selectedTiers.length > 0 && (
                            <span style={{
                              background: '#ffffff', color: '#0f2233', borderRadius: '99px',
                              fontSize: '0.7rem', fontWeight: 700, padding: '1px 7px', marginLeft: 2
                            }}>{selectedTiers.length}</span>
                          )}
                        </button>

                        {tierFilterOpen && (
                          <div className="wp-dropdown" id="importance-filter-dropdown" style={{ left: 0, right: 'auto', minWidth: 260, maxHeight: 340, overflowY: 'auto' }}>
                            <div style={{ padding: '6px 12px 4px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'rgba(255,255,255,0.5)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Filter by Importance</span>
                              {selectedTiers.length > 0 && (
                                <button
                                  onClick={() => setSelectedTiers([])}
                                  style={{ background: 'none', border: 'none', color: '#ffffff', cursor: 'pointer', fontSize: '0.75rem', padding: 0 }}
                                >Clear all</button>
                              )}
                            </div>
                            <div style={{ height: 1, background: 'rgba(255,255,255,0.08)', margin: '4px 0' }} />
                            {[
                              { key: 'High Important', label: 'High Important', color: '#ef4444' },
                              { key: 'Medium Important', label: 'Medium Important', color: '#f59e0b' },
                              { key: 'Low Important', label: 'Low Important', color: '#3b82f6' },
                              { key: 'Not Important', label: 'Not Important', color: '#94a3b8' },
                            ]
                              .map(t => ({
                                ...t,
                                count: allSkills.filter(s => s.importanceLabel === t.key).length,
                              }))
                              .filter(t => t.count > 0)
                              .map(t => {
                                const checked = selectedTiers.includes(t.key);
                                return (
                                  <button
                                    key={t.key}
                                    className="wp-dropdown-item"
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      setSelectedTiers(prev =>
                                        checked ? prev.filter(x => x !== t.key) : [...prev, t.key]
                                      );
                                    }}
                                    style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}
                                  >
                                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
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
                                      <span style={{
                                        width: 8, height: 8, borderRadius: '50%', background: t.color, flexShrink: 0
                                      }} />
                                      <span style={{ fontSize: '0.82rem' }}>{t.label}</span>
                                    </div>
                                    <span style={{ fontSize: '0.75rem', color: 'rgba(255,255,255,0.45)', fontWeight: 600 }}>
                                      {t.count}
                                    </span>
                                  </button>
                                );
                              })}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>

                {/* ── TAB 1: Skill Matrix & Cards ── */}
                {activeTab === 'matrix' && (
                  <div className="jp-tab-content-scroll" style={{ position: 'relative' }}>
                    {loadingDetail && (
                      <div className="wp-table-loading" style={{ position: 'absolute', inset: 0, backgroundColor: 'rgba(26, 42, 74, 0.4)', zIndex: 10 }}>
                        <div className="wp-spinner" />
                      </div>
                    )}

                    <div className="jp-tier-sections">
                      {tierGroups.map(tier => {
                        if (selectedTiers.length === 0 && tier.skills.length === 0) return null;

                        return (
                          <div key={tier.key} className="jp-tier-block">
                            <div className="jp-tier-block-header">
                              <div className="jp-tier-block-title-wrap">
                                <span className={`jp-tier-block-dot ${tier.dotClass}`} />
                                <div>
                                  <span className="jp-tier-block-title">{tier.label}</span>
                                  <span className="jp-tier-block-desc" style={{ marginLeft: 8 }}>{tier.desc}</span>
                                </div>
                              </div>
                              <span className="jp-tier-block-badge">{tier.skills.length} Descriptors</span>
                            </div>

                            {tier.skills.length === 0 ? (
                              <div style={{ padding: '16px', color: 'rgba(255,255,255,0.4)', fontSize: '0.78rem', textAlign: 'center' }}>
                                No skills in this category
                              </div>
                            ) : (
                              <div className="jp-skills-card-grid">
                                {tier.skills.map(s => (
                                  <div
                                    key={s.id}
                                    className="jp-skill-card-item"
                                  >
                                    <div className="jp-skill-card-header">
                                      <span className="jp-skill-card-name">{s.name}</span>
                                      <span className="jp-skill-card-score">{s.score} / 100</span>
                                    </div>

                                    <div className="jp-skill-card-bar-wrap">
                                      <div
                                        className="jp-skill-card-bar-fill"
                                        style={{ width: `${s.score}%`, background: tier.barColor }}
                                      />
                                    </div>

                                    <div className="jp-skill-card-footer">
                                      <span className="jp-skill-card-cat-tag">{s.category}</span>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}

                      {!loadingDetail && filteredSkills.length === 0 && (
                        <div className="wp-table-empty visible">
                          <p>No skills or abilities match the filter criteria.</p>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* ── TAB 2: Evaluated Workers ── */}
                {activeTab === 'workers' && evaluatedWorkers.length > 0 && (
                  <div className="jp-tab-content-scroll">
                    {evaluatedWorkers.length === 0 ? (
                      <div className="wp-empty-state" style={{ padding: '40px 20px' }}>
                        <div className="wp-empty-icon"><UsersIcon /></div>
                        <h3 className="wp-empty-title">No workers evaluated for this position</h3>
                        <p className="wp-empty-subtitle">
                          None of the registered workers have been assigned to <strong>{formatLabel(selectedJob.id)}</strong>.
                        </p>
                      </div>
                    ) : filteredEvaluatedWorkers.length === 0 ? (
                      <div className="wp-table-empty visible" style={{ marginTop: 24 }}>
                        <p>No workers match the search criteria &ldquo;{workerSearchQuery}&rdquo;.</p>
                      </div>
                    ) : (
                      <div className="jp-workers-card-grid">
                        {filteredEvaluatedWorkers.map(w => {
                          const fullName = [w.first_name, w.surname].filter(Boolean).join(' ');
                          return (
                            <div
                              key={w.id}
                              className="jp-worker-item-card"
                              onClick={() => onSelectWorker?.(w.id)}
                              role="button"
                              tabIndex={0}
                              onKeyDown={e => e.key === 'Enter' && onSelectWorker?.(w.id)}
                              style={{ cursor: onSelectWorker ? 'pointer' : 'default' }}
                              title={`Open Worker Information for ${w.id}${fullName ? ` (${fullName})` : ''}`}
                            >
                              <div className="jp-worker-avatar-box">
                                {w.first_name ? w.first_name[0].toUpperCase() : w.id[0]}
                              </div>
                              <div className="jp-worker-info-box" style={{ flex: 1 }}>
                                <span className="jp-worker-name-text">
                                  {w.id}
                                </span>
                                <span className="jp-worker-id-text">
                                  {fullName || 'Worker'}
                                </span>
                              </div>
                              <div style={{ color: 'rgba(255,255,255,0.4)', display: 'flex', alignItems: 'center' }}>
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                  <polyline points="9 18 15 12 9 6"></polyline>
                                </svg>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* ── Table View ── */}
                {activeTab === 'table' && (
                  <div className="wp-table-wrapper" style={{ position: 'relative' }}>
                    {loadingDetail && (
                      <div className="wp-table-loading" style={{ position: 'absolute', inset: 0, backgroundColor: 'rgba(26, 42, 74, 0.4)', zIndex: 10 }}>
                        <div className="wp-spinner" />
                      </div>
                    )}

                    <table className="wp-table" id="job-skills-table" style={{ opacity: loadingDetail ? 0.6 : 1 }}>
                      <colgroup>
                        <col style={{ width: '40%' }} />
                        <col style={{ width: '25%' }} />
                        <col style={{ width: '20%' }} />
                        <col style={{ width: '15%' }} />
                      </colgroup>
                      <thead>
                        <tr>
                          <th className={`wp-th-sortable${sortCol === 'name' ? ' wp-th-sorted' : ''}`} onClick={() => handleSort('name')}>
                            SKILL / ABILITY {sortIcon('name')}
                          </th>
                          <th className={`wp-th-sortable${sortCol === 'category' ? ' wp-th-sorted' : ''}`} onClick={() => handleSort('category')}>
                            CATEGORY{' '}
                            <QualifierTooltip content={<SkillCategoryGuide />}>
                              <img src="./question.png" alt="Help" className="wp-help-icon-img" onClick={(e) => e.stopPropagation()} />
                            </QualifierTooltip>{' '}
                            {sortIcon('category')}
                          </th>
                          <th className={`wp-th-sortable${sortCol === 'importance' ? ' wp-th-sorted' : ''}`} onClick={() => handleSort('importance')}>
                            IMPORTANCE {sortIcon('importance')}
                          </th>
                          <th className={`wp-th-sortable${sortCol === 'score' ? ' wp-th-sorted' : ''}`} onClick={() => handleSort('score')}>
                            O*NET SCORE{' '}
                            <QualifierTooltip content={<OnetScoreGuide />} align="right">
                              <img src="./question.png" alt="Help" className="wp-help-icon-img" onClick={(e) => e.stopPropagation()} />
                            </QualifierTooltip>{' '}
                            {sortIcon('score')}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {filteredSkills.map((s, i) => {
                          const isExpanded = expandedSkillCode === s.id;
                          return [
                            <tr
                              key={`${s.id}-${i}`}
                              className={`wp-condition-row${isExpanded ? ' is-expanded' : ''}`}
                              onClick={() => setExpandedSkillCode(prev => prev === s.id ? null : s.id)}
                            >
                              <td>
                                <div className="wp-icf-code-cell">
                                  <span className={`wp-row-expander-arrow${isExpanded ? ' is-expanded' : ''}`} aria-hidden="true">
                                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                      <polyline points="6 9 12 15 18 9"></polyline>
                                    </svg>
                                  </span>
                                  <span className="wp-icf-code">{s.name}</span>
                                </div>
                              </td>
                              <td>
                                <span className="wp-icf-category" style={{ fontSize: '0.78rem', color: 'rgba(255, 255, 255, 0.75)' }}>
                                  {s.category}
                                </span>
                              </td>
                              <td>
                                <span
                                  style={{
                                    display: 'inline-flex',
                                    alignItems: 'center',
                                    gap: 6,
                                    padding: '2px 8px',
                                    borderRadius: '4px',
                                    fontSize: '0.74rem',
                                    fontWeight: 600,
                                    background:
                                      s.importanceLabel === 'High Important' ? 'rgba(239, 68, 68, 0.15)' :
                                      s.importanceLabel === 'Medium Important' ? 'rgba(245, 158, 11, 0.15)' :
                                      s.importanceLabel === 'Low Important' ? 'rgba(59, 130, 246, 0.15)' :
                                      'rgba(148, 163, 184, 0.15)',
                                    color:
                                      s.importanceLabel === 'High Important' ? '#ef4444' :
                                      s.importanceLabel === 'Medium Important' ? '#f59e0b' :
                                      s.importanceLabel === 'Low Important' ? '#3b82f6' :
                                      '#94a3b8',
                                    border: `1px solid ${
                                      s.importanceLabel === 'High Important' ? 'rgba(239, 68, 68, 0.3)' :
                                      s.importanceLabel === 'Medium Important' ? 'rgba(245, 158, 11, 0.3)' :
                                      s.importanceLabel === 'Low Important' ? 'rgba(59, 130, 246, 0.3)' :
                                      'rgba(148, 163, 184, 0.3)'
                                    }`
                                  }}
                                >
                                  <span
                                    style={{
                                      width: 6,
                                      height: 6,
                                      borderRadius: '50%',
                                      backgroundColor:
                                        s.importanceLabel === 'High Important' ? '#ef4444' :
                                        s.importanceLabel === 'Medium Important' ? '#f59e0b' :
                                        s.importanceLabel === 'Low Important' ? '#3b82f6' :
                                        '#94a3b8'
                                    }}
                                  />
                                  {s.importanceLabel}
                                </span>
                              </td>
                              <td>
                                <span className={`wp-qualifier-badge wp-qualifier-badge--eff wp-eff-${s.anchor}`} title={`${s.importanceLabel} (${s.score}/100)`}>
                                  {s.score}
                                </span>
                              </td>
                            </tr>,
                            isExpanded ? (
                              <tr key={`${s.id}-${i}-detail`} className="wp-condition-detail-row">
                                <td colSpan={4} style={{ paddingLeft: 36, paddingTop: 10, paddingBottom: 14 }}>
                                  <div className="wp-condition-description" style={{ maxWidth: '100%', padding: 0 }}>
                                    <p className="wp-condition-description-main" style={{ marginBottom: 8, fontSize: '0.86rem', color: '#ffffff' }}>
                                      <strong>Capability Demand:</strong> Required operational capability for <strong>{formatLabel(selectedJob.id)}</strong>.
                                    </p>
                                    <div style={{ display: 'flex', gap: 28, fontSize: '0.8rem', color: 'rgba(255,255,255,0.7)', flexWrap: 'wrap', alignItems: 'center' }}>
                                      <div>
                                        <span style={{ opacity: 0.55 }}>Domain: </span>
                                        <strong style={{ color: '#ffffff' }}>{s.category}</strong>
                                      </div>
                                      <div>
                                        <span style={{ opacity: 0.55 }}>Importance: </span>
                                        <strong style={{ color: '#ffffff' }}>{s.importanceLabel}</strong>
                                      </div>
                                      <div>
                                        <span style={{ opacity: 0.55 }}>O*NET Score: </span>
                                        <strong style={{ color: '#ffffff' }}>{s.score} / 100</strong>
                                      </div>
                                      <div>
                                        <span style={{ opacity: 0.55 }}>Anchor: </span>
                                        <strong style={{ color: '#ffffff' }}>{s.anchor}</strong>
                                      </div>
                                    </div>
                                  </div>
                                </td>
                              </tr>
                            ) : null
                          ];
                        })}
                      </tbody>
                    </table>

                    {!loadingDetail && filteredSkills.length === 0 && (
                      <div className="wp-table-empty visible">
                        <p>No skills or abilities match the current search or filter criteria.</p>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="wp-empty-state">
              <div className="wp-empty-icon" style={{ opacity: 0.9 }}>
                <img src="./employee.png" alt="No job selected" style={{ width: 64, height: 64, objectFit: 'contain' }} />
              </div>
              <h3 className="wp-empty-title">No job selected</h3>
              <p className="wp-empty-subtitle">
                Select a job from the list on the left to view its required skills and abilities.
              </p>
            </div>
          )}
        </div>
      </main>

      {/* ── Import Jobs: Not Yet Implemented Modal (Portal to body for full overlay blur) ── */}
      {importModalOpen &&
        createPortal(
          <div className="uom-overlay" onClick={() => setImportModalOpen(false)}>
            <div className="uom-container" onClick={e => e.stopPropagation()}>
              <div className="uom-content">
                <div className="uom-icon-wrapper" style={{ borderColor: 'rgba(77, 217, 192, 0.3)' }}>
                  <svg className="uom-icon" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
                  </svg>
                </div>
                <h2 className="uom-title">Feature Not Yet Implemented</h2>
                <p className="uom-description">
                  The <strong>Import Jobs</strong> feature is currently under development. Support for importing custom O*NET job positions and ontology datasets will be available in an upcoming release.
                </p>
                <div className="uom-info-box">
                  The job position ingestion module and custom taxonomy mapping will be configured automatically once available.
                </div>
                <div className="uom-actions">
                  <button className="uom-btn-primary" onClick={() => setImportModalOpen(false)}>
                    Got it
                  </button>
                  <button className="uom-btn-secondary" onClick={() => setImportModalOpen(false)}>
                    Cancel
                  </button>
                </div>
              </div>
            </div>
          </div>,
          document.body
        )}
    </>
  );
}
