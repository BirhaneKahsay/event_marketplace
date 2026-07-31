import type { EventSearchFilters } from "../../types/event";

interface FilterBarProps {
  filters: EventSearchFilters;
  onChange: (filters: EventSearchFilters) => void;
  categories: string[];
}

export function FilterBar({ filters, onChange, categories }: FilterBarProps) {
  return (
    <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:flex-row sm:items-center">
      <input
        type="text"
        placeholder="Search events..."
        value={filters.q ?? ""}
        onChange={(e) => onChange({ ...filters, q: e.target.value, page: 1 })}
        className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      />

      <select
        value={filters.category ?? ""}
        onChange={(e) => onChange({ ...filters, category: e.target.value || undefined, page: 1 })}
        className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      >
        <option value="">All categories</option>
        {categories.map((c) => (
          <option key={c} value={c}>
            {c}
          </option>
        ))}
      </select>

      <input
        type="date"
        value={filters.dateFrom?.slice(0, 10) ?? ""}
        onChange={(e) => onChange({ ...filters, dateFrom: e.target.value || undefined, page: 1 })}
        className="rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
      />
    </div>
  );
}
