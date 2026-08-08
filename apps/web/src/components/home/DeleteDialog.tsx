'use client';

import { useEffect, useRef } from 'react';

interface Props {
  title: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export default function DeleteDialog({ title, onConfirm, onCancel }: Props) {
  const cancelRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    cancelRef.current?.focus();
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onCancel(); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onCancel]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={onCancel} role="dialog" aria-modal="true" aria-label="Delete project">
      <div className="max-w-[380px] rounded-2xl border border-[rgba(130,120,255,0.2)] bg-[#0e1033] p-6 shadow-[0_16px_48px_rgba(0,0,0,0.5)]" onClick={(e) => e.stopPropagation()}>
        <h4 className="text-[16px] font-semibold text-[#f5f4ff]">Delete project?</h4>
        <p className="mt-2 text-[13px] leading-relaxed text-[#a6a9bd]">
          This will permanently remove <span className="text-[#f5f4ff]">{title}</span> and all its data from your browser. This cannot be undone.
        </p>
        <div className="mt-5 flex gap-3">
          <button ref={cancelRef} onClick={onCancel} className="flex-1 rounded-[10px] border border-[rgba(130,120,255,0.15)] bg-[rgba(18,21,50,0.6)] px-4 py-2.5 text-[14px] text-[#a6a9bd] transition-colors hover:bg-[rgba(25,28,66,0.8)] focus:outline-none focus:ring-2 focus:ring-[#aaa2ff]/30">
            Cancel
          </button>
          <button onClick={onConfirm} className="flex-1 rounded-[10px] bg-[#ff5f70] px-4 py-2.5 text-[14px] font-medium text-white transition-colors hover:bg-[#ff4f60] focus:outline-none focus:ring-2 focus:ring-[#ff5f70]/50">
            Delete
          </button>
        </div>
      </div>
    </div>
  );
}
