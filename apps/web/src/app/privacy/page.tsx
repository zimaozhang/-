'use client';

import { useState, useCallback } from 'react';
import Link from 'next/link';
import { indexedDBRepository } from '@/storage/indexeddb';

export default function PrivacyPage() {
  const [cleared, setCleared] = useState(false);

  const handleClearAll = useCallback(async () => {
    if (!confirm('Delete ALL local projects? This cannot be undone.')) return;
    await indexedDBRepository.clear();
    setCleared(true);
  }, []);

  return (
    <main className="mx-auto max-w-2xl px-4 py-16">
      <Link href="/" className="mb-8 inline-flex items-center gap-2 text-sm text-gray-400 hover:text-white">
        ← Back
      </Link>

      <h1 className="mb-8 text-3xl font-bold">Privacy</h1>

      <div className="space-y-6 text-sm leading-relaxed text-gray-300">
        <section>
          <h2 className="mb-2 text-lg font-semibold text-white">No Accounts</h2>
          <p>DoneAI does not require an account. We do not collect your name, email, phone number, or any identifying information.</p>
        </section>

        <section>
          <h2 className="mb-2 text-lg font-semibold text-white">Your Data Stays in Your Browser</h2>
          <p>All your projects, goals, plans, submissions, and evaluations are stored in your browser&apos;s IndexedDB. They never touch a persistent server database. You can delete them at any time.</p>
        </section>

        <section>
          <h2 className="mb-2 text-lg font-semibold text-white">What the Server Processes</h2>
          <p>When you create a plan or submit work for evaluation, the relevant text is sent to our server temporarily for AI processing. The server holds this data in memory only for the duration of the request and never writes it to disk or a database. Planning jobs expire automatically from server memory.</p>
        </section>

        <section>
          <h2 className="mb-2 text-lg font-semibold text-white">AI Provider</h2>
          <p>When configured in compatible mode, your goal and submission text is forwarded to a third-party AI provider. In fake mode (the default), no external AI call is made. We run PII detection and redaction before sending anything to the AI provider. However, this is best-effort — never submit confidential or personally identifying information.</p>
        </section>

        <section>
          <h2 className="mb-2 text-lg font-semibold text-white">No Tracking</h2>
          <p>DoneAI does not use advertising SDKs, behavioral analytics, or tracking cookies.</p>
        </section>

        <section>
          <h2 className="mb-2 text-lg font-semibold text-white">Delete Your Data</h2>
          <p>Use the delete button on any project to remove it. To remove all local data:</p>
          <button
            onClick={handleClearAll}
            className="mt-2 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-300 hover:bg-red-500/20"
          >
            Delete All Local Projects
          </button>
          {cleared && <p className="mt-2 text-green-400">All local projects have been deleted.</p>}
          <p className="mt-4 text-xs text-gray-500">Note: clearing your browser data or using private browsing will also remove your local projects. This does not retroactively erase data already processed transiently by an external AI provider.</p>
        </section>
      </div>
    </main>
  );
}
