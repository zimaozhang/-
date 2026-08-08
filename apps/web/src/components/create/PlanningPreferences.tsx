'use client';

import { useState } from 'react';

interface Props {
  experience: string;
  setExperience: (v: string) => void;
  intensity: string;
  setIntensity: (v: string) => void;
  time: string;
  setTime: (v: string) => void;
  date: string;
  setDate: (v: string) => void;
  budget: string;
  setBudget: (v: string) => void;
  disabled?: boolean;
}

const EXPERIENCE_OPTS = [
  { value: '', label: 'Any' },
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
];

const INTENSITY_OPTS = [
  { value: '', label: 'Any' },
  { value: 'casual', label: 'Relaxed' },
  { value: 'moderate', label: 'Balanced' },
  { value: 'intensive', label: 'Intensive' },
];

const TIME_OPTS = [
  { value: '', label: 'Any' },
  { value: '15', label: '15 min' },
  { value: '30', label: '30 min' },
  { value: '45', label: '45 min' },
  { value: '60', label: '60 min' },
  { value: 'custom', label: 'Custom' },
];

const BUDGET_OPTS = [
  { value: '', label: 'Any' },
  { value: 'minimal', label: 'Free' },
  { value: 'standard', label: 'Low' },
  { value: 'extensive', label: 'Medium' },
];

function SegmentedControl({ options, value, onChange, disabled, label }: { options: Array<{ value: string; label: string }>; value: string; onChange: (v: string) => void; disabled?: boolean; label: string }) {
  return (
    <div>
      <label className="mb-1.5 block text-[11px] font-semibold uppercase tracking-wider text-[#a6a9bd]">{label}</label>
      <div className="flex flex-wrap gap-1.5">
        {options.map((o) => (
          <button
            key={o.value}
            type="button"
            disabled={disabled}
            onClick={() => onChange(o.value)}
            className={`rounded-lg px-3 py-1.5 text-[12px] font-medium transition-all focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/30 ${
              value === o.value
                ? 'bg-[rgba(117,105,255,0.18)] text-[#c1b9ff] ring-1 ring-[rgba(148,128,255,0.4)]'
                : 'bg-[rgba(18,21,50,0.4)] text-[#a6a9bd] hover:bg-[rgba(25,28,66,0.6)]'
            } disabled:opacity-40`}
          >
            {o.label}
          </button>
        ))}
      </div>
    </div>
  );
}

export default function PlanningPreferences({ experience, setExperience, intensity, setIntensity, time, setTime, date, setDate, budget, setBudget, disabled }: Props) {
  const [open, setOpen] = useState(false);

  const summary = [
    experience && EXPERIENCE_OPTS.find((o) => o.value === experience)?.label,
    intensity && INTENSITY_OPTS.find((o) => o.value === intensity)?.label,
    time && TIME_OPTS.find((o) => o.value === time)?.label,
    budget && BUDGET_OPTS.find((o) => o.value === budget)?.label,
  ].filter(Boolean).join(' · ') || 'None set';

  return (
    <div className="mt-6 border-t border-[rgba(130,120,255,0.12)] pt-5">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between text-left focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/30 rounded-lg"
        aria-expanded={open}
        aria-controls="prefs-content"
      >
        <span>
          <span className="text-[14px] font-semibold text-[#f5f4ff]">Planning preferences</span>
          <span className="ml-2 text-[11px] text-[#a6a9bd]">Optional — {open ? 'select below' : summary}</span>
        </span>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#a6a9bd" strokeWidth="2" strokeLinecap="round" className={`transition-transform ${open ? 'rotate-180' : ''}`}><path d="M6 9l6 6 6-6"/></svg>
      </button>

      {open && (
        <div id="prefs-content" className="mt-4 grid gap-4 rounded-xl border border-[rgba(130,120,255,0.12)] bg-[rgba(7,9,31,0.5)] p-4 md:grid-cols-2">
          <SegmentedControl options={EXPERIENCE_OPTS} value={experience} onChange={setExperience} disabled={disabled} label="Experience" />
          <SegmentedControl options={INTENSITY_OPTS} value={intensity} onChange={setIntensity} disabled={disabled} label="Intensity" />
          <SegmentedControl options={TIME_OPTS} value={time} onChange={setTime} disabled={disabled} label="Time per day" />
          <SegmentedControl options={BUDGET_OPTS} value={budget} onChange={setBudget} disabled={disabled} label="Budget" />
          <div className="md:col-span-2">
            <label className="mb-1.5 block text-[11px] font-semibold uppercase tracking-wider text-[#a6a9bd]">Target date</label>
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              disabled={disabled}
              className="w-full rounded-lg border border-[rgba(125,108,224,0.3)] bg-[rgba(7,9,31,0.6)] px-3 py-2 text-[13px] text-[#f5f4ff] focus:border-[#7569ff] focus:outline-none focus:ring-2 focus:ring-[rgba(117,105,255,0.12)] disabled:opacity-40"
            />
          </div>
        </div>
      )}
    </div>
  );
}
