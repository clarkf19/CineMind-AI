"use client";

import { useEffect, useState } from "react";

/** Render while loading: explains long waits caused by a sleeping server. */
export function WakingNotice() {
  const [isSlow, setIsSlow] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setIsSlow(true), 5000);
    return () => clearTimeout(timer);
  }, []);

  if (!isSlow) return null;
  return (
    <p role="status" className="text-center text-sm text-slate-400">
      The server is waking up. The first search can take a minute or two.
    </p>
  );
}
