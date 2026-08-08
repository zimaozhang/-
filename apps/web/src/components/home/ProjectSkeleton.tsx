export default function ProjectSkeleton() {
  return (
    <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
      {[1, 2, 3].map((i) => (
        <div key={i} className="animate-pulse rounded-2xl border border-[#e5e9e7] bg-white p-5 shadow-[0_2px_16px_rgba(0,0,0,0.03)]">
          <div className="flex items-start gap-3">
            <div className="h-9 w-9 rounded-xl bg-gray-100" />
            <div className="flex-1 space-y-2">
              <div className="h-4 w-3/4 rounded bg-gray-100" />
              <div className="h-3 w-1/3 rounded bg-gray-50" />
            </div>
          </div>
          <div className="mt-4 flex items-center gap-3">
            <div className="h-3 w-8 rounded bg-gray-100" />
            <div className="h-1.5 flex-1 rounded-full bg-gray-50" />
            <div className="h-3 w-14 rounded bg-gray-100" />
          </div>
          <div className="mt-3 flex gap-2">
            <div className="h-5 w-10 rounded-full bg-gray-50" />
            <div className="h-5 w-10 rounded-full bg-gray-50" />
            <div className="h-5 w-10 rounded-full bg-gray-50" />
          </div>
        </div>
      ))}
    </div>
  );
}
