interface Props {
  viewMode: 'grid' | 'list';
  setViewMode: (m: 'grid' | 'list') => void;
  sortBy: string;
  setSortBy: (s: string) => void;
}

const SORT_OPTIONS = [
  { value: 'updated', label: '最近更新' },
  { value: 'created', label: '创建时间' },
  { value: 'name', label: '项目名称' },
  { value: 'progress', label: '完成度' },
];

export default function ProjectViewControls({ viewMode, setViewMode, sortBy, setSortBy }: Props) {
  return (
    <div className="flex items-center gap-3">
      {/* View toggle */}
      <div className="flex rounded-lg border border-[#e5e9e7] bg-white p-0.5">
        <button
          onClick={() => setViewMode('grid')}
          className={`rounded-md px-3 py-1.5 text-sm transition-colors ${viewMode === 'grid' ? 'bg-emerald-900 text-white' : 'text-[#687076] hover:text-[#161b1f]'}`}
          aria-label="网格视图" aria-pressed={viewMode === 'grid'}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>
        </button>
        <button
          onClick={() => setViewMode('list')}
          className={`rounded-md px-3 py-1.5 text-sm transition-colors ${viewMode === 'list' ? 'bg-emerald-900 text-white' : 'text-[#687076] hover:text-[#161b1f]'}`}
          aria-label="列表视图" aria-pressed={viewMode === 'list'}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
        </button>
      </div>

      {/* Sort selector */}
      <select
        value={sortBy}
        onChange={(e) => setSortBy(e.target.value)}
        className="rounded-lg border border-[#e5e9e7] bg-white px-3 py-2 text-sm text-[#687076] focus:outline-none focus:ring-2 focus:ring-emerald-500/30"
        aria-label="排序方式"
      >
        {SORT_OPTIONS.map((opt) => (
          <option key={opt.value} value={opt.value}>{opt.label}</option>
        ))}
      </select>
    </div>
  );
}
