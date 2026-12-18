import { useEffect, useRef, useState } from "react";

export type SaveStatus = "idle" | "saving" | "saved" | "error";

/** Saves `value` 5 seconds after it last changed, and immediately when the
 * page is hidden. Call `flush` before any action that depends on everything
 * being saved (for example, ending the interview). */
export function useAutosave<T>(value: T, save: (value: T) => Promise<void>) {
  const [status, setStatus] = useState<SaveStatus>("idle");
  const latest = useRef(value);
  const dirty = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  async function flush() {
    if (!dirty.current) return;
    setStatus("saving");
    try {
      await save(latest.current);
      dirty.current = false;
      setStatus("saved");
    } catch {
      setStatus("error");
    }
  }

  useEffect(() => {
    latest.current = value;
    dirty.current = true;
    setStatus("idle");
    clearTimeout(timer.current);
    timer.current = setTimeout(flush, 5000);
    return () => clearTimeout(timer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  useEffect(() => {
    function onHide() {
      if (dirty.current) flush();
    }
    document.addEventListener("visibilitychange", onHide);
    window.addEventListener("pagehide", onHide);
    return () => {
      document.removeEventListener("visibilitychange", onHide);
      window.removeEventListener("pagehide", onHide);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { status, flush, isDirty: () => dirty.current };
}
