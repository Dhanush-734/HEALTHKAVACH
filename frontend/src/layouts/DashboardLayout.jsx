import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  ChevronLeft,
  ChevronRight,
  FileBarChart2,
  FileCheck2,
  FlaskConical,
  GitBranch,
  Info,
  LayoutDashboard,
  Lock,
  Menu,
  RefreshCw,
  Search,
  Settings,
  User,
  X,
} from 'lucide-react';
import { BrandLogo } from '../components/brand/BrandLogo';
import { cn, formatUtcTimestamp } from '../utils/cn';

const NAV_GROUPS = [
  {
    title: 'GENERAL',
    items: [
      { to: '/', label: 'Overview', icon: LayoutDashboard },
      { to: '/pipeline', label: 'Data Pipeline', icon: GitBranch },
      { to: '/quality', label: 'Data Quality', icon: Activity },
      { to: '/privacy', label: 'Privacy Shield', icon: Lock },
    ],
  },
  {
    title: 'RESEARCH',
    items: [
      { to: '/research', label: 'Research Explorer', icon: FlaskConical },
      { to: '/query-studio', label: 'Query Studio', icon: Search },
      { to: '/reports', label: 'Research Reports', icon: FileBarChart2 },
    ],
  },
  {
    title: 'MANAGEMENT',
    items: [
      { to: '/audit', label: 'Audit & Trust', icon: FileCheck2 },
      { to: '/about', label: 'About HEALTH KAVACH AI', icon: Info },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

const DATASET_CHIPS = [
  { id: 'patients', label: 'Patients' },
  { id: 'conditions', label: 'Conditions' },
  { id: 'medications', label: 'Medications' },
  { id: 'observations', label: 'Observations' },
];

export function DashboardLayout({
  health,
  privacyReport,
  loading,
  onRefresh,
  selectedDataset = 'patients',
  onSelectDataset,
  searchQuery = '',
  onSearchChange,
  children,
}) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [environment, setEnvironment] = useState('Local DuckDB');
  const [activePopover, setActivePopover] = useState(null); // 'notif' | 'profile' | null
  const navigate = useNavigate();

  const backendHealthy = health?.status === 'ok';

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    navigate('/query-studio');
  };

  return (
    <div className="min-h-screen w-full max-w-full overflow-x-hidden bg-[#F8F6EF] text-[#202124] lg:flex lg:p-4 lg:gap-6">
      {/* Mobile Header */}
      <div className="flex items-center justify-between bg-[#171717] px-4 py-3 text-white lg:hidden">
        <BrandLogo />
        <button
          type="button"
          onClick={() => setMobileNavOpen((prev) => !prev)}
          aria-label="Toggle navigation menu"
          className="rounded-xl bg-white/10 p-2 text-white hover:bg-white/20"
        >
          {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {/* Mobile Backdrop */}
      {mobileNavOpen && (
        <div
          onClick={() => setMobileNavOpen(false)}
          className="fixed inset-0 z-30 bg-black/40 lg:hidden"
        />
      )}

      {/* Fixed Black Vertical Sidebar (252px desktop, collapsible to 76px) */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex flex-col justify-between bg-[#171717] text-white transition-all duration-200 lg:sticky lg:top-4 lg:h-[calc(100vh-2rem)] lg:rounded-[24px] lg:translate-x-0 lg:shrink-0',
          collapsed ? 'lg:w-[76px]' : 'lg:w-[252px]',
          mobileNavOpen ? 'w-[252px] translate-x-0' : '-translate-x-full'
        )}
      >
        <button
          type="button"
          onClick={() => setCollapsed((prev) => !prev)}
          aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="hidden lg:flex absolute -right-3 top-8 z-20 h-6 w-6 items-center justify-center rounded-full bg-[#EDB6D9] text-[#171717] shadow-md transition hover:scale-105"
        >
          {collapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronLeft className="h-3.5 w-3.5" />}
        </button>

        <div className="flex-1 overflow-y-auto px-3.5 py-6">
          <div className={cn('mb-7', collapsed ? 'flex justify-center' : 'px-2')}>
            <BrandLogo compact={collapsed} />
          </div>

          <nav className="space-y-6" aria-label="Main navigation">
            {NAV_GROUPS.map((group) => (
              <div key={group.title}>
                {!collapsed && (
                  <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-neutral-500">
                    {group.title}
                  </p>
                )}
                <div className="space-y-1">
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        end={item.to === '/'}
                        onClick={() => setMobileNavOpen(false)}
                        title={collapsed ? item.label : undefined}
                        className={({ isActive }) =>
                          cn(
                            'group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition-colors duration-150',
                            collapsed && 'justify-center px-2',
                            isActive
                              ? 'bg-white/10 text-[#EDB6D9]'
                              : 'text-neutral-400 hover:bg-white/5 hover:text-white'
                          )
                        }
                      >
                        {({ isActive }) => (
                          <>
                            {isActive && (
                              <span className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-[#EDB6D9]" />
                            )}
                            <Icon
                              className={cn(
                                'h-4 w-4 shrink-0',
                                isActive ? 'text-[#EDB6D9]' : 'text-neutral-400 group-hover:text-white'
                              )}
                            />
                            {!collapsed && <span className="truncate">{item.label}</span>}
                            {collapsed && (
                              <span className="pointer-events-none fixed left-24 z-50 hidden whitespace-nowrap rounded-lg bg-[#171717] px-2.5 py-1 text-xs font-medium text-white shadow-lg group-hover:lg:block">
                                {item.label}
                              </span>
                            )}
                          </>
                        )}
                      </NavLink>
                    );
                  })}
                </div>
              </div>
            ))}
          </nav>
        </div>

        {!collapsed && (
          <div className="border-t border-white/10 p-4">
            <div className="rounded-2xl bg-white/[0.06] px-3.5 py-3">
              <div className="flex items-center justify-between text-[11px]">
                <span className="font-medium text-white">Disclosure Guard</span>
                <span className="rounded-full bg-[#299B68]/20 px-2 py-0.5 text-[10px] font-semibold text-[#6ee7b7]">
                  n &ge; 10
                </span>
              </div>
              <p className="mt-1 text-[10px] text-neutral-400">
                Aggregate-only research API
              </p>
            </div>
          </div>
        )}
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Aligned Top Header */}
        <header className="flex flex-wrap items-center justify-between gap-3 px-4 pt-4 pb-2 lg:px-2 lg:pt-1 lg:pb-5">
          {/* Left: Global Search + Category Shortcuts */}
          <form
            onSubmit={handleSearchSubmit}
            className="flex w-full min-w-0 sm:w-auto sm:flex-1 max-w-2xl items-center gap-2 rounded-full bg-white border border-[#E9E4D8] px-2 py-1.5 shadow-soft"
          >
            <button
              type="submit"
              aria-label="Search"
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#EDB6D9] text-[#202124] transition hover:opacity-90"
            >
              <Search className="h-4 w-4" />
            </button>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchChange?.(e.target.value)}
              placeholder="Search SNOMED, LOINC, medications..."
              className="min-w-0 flex-1 bg-transparent px-1.5 text-[13px] text-[#202124] placeholder:text-[#737373] focus:outline-none"
            />
            <div className="hidden lg:flex items-center gap-1 pr-1 shrink-0">
              {DATASET_CHIPS.map((chip) => {
                const active = selectedDataset === chip.id;
                return (
                  <button
                    key={chip.id}
                    type="button"
                    onClick={() => onSelectDataset?.(chip.id)}
                    className={cn(
                      'rounded-full px-2.5 py-1 text-[11px] font-medium transition',
                      active
                        ? 'bg-[#171717] text-white'
                        : 'bg-[#F8F6EF] text-[#737373] hover:text-[#202124]'
                    )}
                  >
                    {chip.label}
                  </button>
                );
              })}
            </div>
          </form>

          {/* Right: Environment Selector, Pipeline Status, Notifications, Profile */}
          <div className="relative flex items-center gap-2 shrink-0">
            <select
              aria-label="Environment selector"
              value={environment}
              onChange={(e) => setEnvironment(e.target.value)}
              className="hidden sm:block rounded-full border border-[#E9E4D8] bg-white px-3 py-1.5 text-xs font-medium text-[#202124] shadow-soft focus:outline-none"
            >
              <option value="Local DuckDB">Env: Local DuckDB</option>
              <option value={health?.environment || 'development'}>
                API: {health?.environment || 'development'}
              </option>
            </select>

            <button
              type="button"
              onClick={onRefresh}
              disabled={loading}
              title={`Last synced: ${health ? formatUtcTimestamp(health.timestamp_utc) : 'Checking...'}`}
              className="inline-flex items-center gap-1.5 rounded-full bg-white border border-[#E9E4D8] px-3 py-1.5 text-xs font-medium text-[#202124] shadow-soft hover:bg-[#FAF8F3]"
            >
              <span
                className={cn(
                  'h-2 w-2 rounded-full',
                  loading
                    ? 'bg-[#D69B35] animate-pulse'
                    : backendHealthy
                    ? 'bg-[#299B68]'
                    : 'bg-[#D75C5C]'
                )}
              />
              <span>{backendHealthy ? 'Online' : 'Offline'}</span>
              <RefreshCw className={cn('h-3 w-3 text-[#737373]', loading && 'animate-spin')} />
            </button>

            <button
              type="button"
              onClick={() => setActivePopover((p) => (p === 'notif' ? null : 'notif'))}
              aria-label="Notifications"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-[#171717] text-white transition hover:bg-[#2b2b2b]"
            >
              <Bell className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={() => setActivePopover((p) => (p === 'profile' ? null : 'profile'))}
              aria-label="User Profile"
              className="flex h-9 w-9 items-center justify-center rounded-full bg-[#171717] text-white transition hover:bg-[#2b2b2b]"
            >
              <User className="h-4 w-4" />
            </button>

            {activePopover === 'notif' && (
              <div className="absolute right-0 top-11 z-30 w-72 rounded-[18px] border border-[#E9E4D8] bg-white p-4 shadow-card">
                <p className="text-xs font-semibold text-[#202124]">System Notifications</p>
                <div className="mt-2 space-y-2 text-xs text-[#737373]">
                  <p>
                    FastAPI Engine:{' '}
                    <span className="font-medium text-[#202124]">
                      {backendHealthy ? 'Healthy (DuckDB connected)' : 'Unavailable'}
                    </span>
                  </p>
                  <p>
                    Privacy Leak Scan:{' '}
                    <span className="font-medium text-[#299B68]">
                      {privacyReport?.leak_scan?.passed ? 'Passed (0 findings)' : 'Pending'}
                    </span>
                  </p>
                </div>
              </div>
            )}

            {activePopover === 'profile' && (
              <div className="absolute right-0 top-11 z-30 w-64 rounded-[18px] border border-[#E9E4D8] bg-white p-4 shadow-card">
                <p className="text-xs font-semibold text-[#202124]">Clinical Research Workspace</p>
                <p className="mt-1 text-[11px] text-[#737373]">
                  Dumroo Hackathon 2026 · Aggregate Query Role (No PII Access)
                </p>
                <button
                  type="button"
                  onClick={() => {
                    setActivePopover(null);
                    navigate('/settings');
                  }}
                  className="mt-3 w-full rounded-full bg-[#171717] py-1.5 text-xs font-medium text-white hover:bg-[#2b2b2b]"
                >
                  View Configuration
                </button>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 min-w-0 overflow-x-hidden px-4 pb-8 pt-2 lg:px-2 lg:pb-8">{children}</main>
      </div>
    </div>
  );
}
