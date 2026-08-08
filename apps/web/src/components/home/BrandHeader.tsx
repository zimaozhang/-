export default function BrandHeader() {
  return (
    <div className="flex flex-col items-center gap-4 pt-8">
      <div className="flex h-16 w-16 items-center justify-center rounded-[16px] bg-[rgba(20,23,55,0.88)] ring-1 ring-[rgba(130,120,255,0.28)] shadow-[0_0_32px_rgba(117,105,255,0.15)]">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#aaa2ff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 2L2 7l10 5 10-5-10-5z" /><path d="M2 17l10 5 10-5" /><path d="M2 12l10 5 10-5" />
        </svg>
      </div>
      <h1 className="font-serif text-[44px] font-medium leading-none tracking-[-0.03em] text-[#f5f4ff] md:text-[52px]">
        DoneAI
      </h1>
    </div>
  );
}
