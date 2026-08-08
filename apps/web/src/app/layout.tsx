import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'DoneAI — Turn goals into action',
  description:
    'An anonymous, AI-powered tool that turns your goals into structured plans, evaluates your work, and adapts as you progress.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-canvas text-white antialiased">
        {children}
      </body>
    </html>
  );
}
