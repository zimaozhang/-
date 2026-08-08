import Link from 'next/link';

export default function HomeFooter() {
  return (
    <footer className="mx-auto mt-12 max-w-[1040px] px-6 pb-8 text-center text-[13px] text-[#a6a9bd]">
      <p>No accounts. No tracking. Your projects stay in your browser.</p>
      <Link href="/privacy" className="mt-1 inline-block text-[#aaa2ff] underline underline-offset-4 transition-colors hover:text-[#c1b9ff]">
        Privacy policy
      </Link>
    </footer>
  );
}
