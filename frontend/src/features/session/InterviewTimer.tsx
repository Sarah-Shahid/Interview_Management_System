import { useEffect, useState } from "react";

function clock(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = String(totalSeconds % 60).padStart(2, "0");
  return `${minutes}:${seconds}`;
}

export function InterviewTimer({
  startTime,
  lengthMinutes,
}: {
  startTime: string | null;
  lengthMinutes: number;
}) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const elapsed = startTime
    ? Math.max(0, Math.floor((now - new Date(startTime).getTime()) / 1000))
    : 0;
  const remaining = lengthMinutes * 60 - elapsed;

  return (
    <span className={remaining < 0 ? "text-danger font-semibold" : ""}>
      {remaining < 0 ? `Over time by ${clock(-remaining)}` : `Time left ${clock(remaining)}`}
      {` of ${lengthMinutes}:00`}
    </span>
  );
}