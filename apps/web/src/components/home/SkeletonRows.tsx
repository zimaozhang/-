export default function SkeletonRows() {
  return (
    <div className="space-y-3">
      {[1, 2, 3].map((i) => (
        <div key={i} className="flex animate-pulse items-center gap-4 rounded-[11px] border border-[rgba(130,120,255,0.12)] bg-[rgba(18,21,50,0.4)] px-4 py-3">
          <div className="h-[52px] w-[52px] shrink-0 rounded-full bg-[rgba(130,120,255,0.06)]" />
          <div className="flex-1 space-y-2">
            <div className="h-4 w-3/5 rounded bg-[rgba(130,120,255,0.08)]" />
            <div className="h-3 w-2/5 rounded bg-[rgba(130,120,255,0.05)]" />
          </div>
        </div>
      ))}
    </div>
  );
}
