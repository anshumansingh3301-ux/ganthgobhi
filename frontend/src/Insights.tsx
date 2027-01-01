import { useState } from "react";
import { useLocation } from "react-router-dom";
import { Download, RefreshCw } from "lucide-react";
import {
  api,
  download,
  fail,
  invalidate,
  notice,
  store,
  useData,
  vid,
} from "./api";
import { Bench, models } from "./Lab";
import { Chart } from "./charts";
import { Title, Chips, Load, Empty } from "./ui";
function Stats({ data }: { data: Record<string, any> }) {
  return (
    <div className="stats">
      {Object.entries(data).map(([k, v]) => (
        <div className="box" key={k}>
          <p>{k.replaceAll("_", " ")}</p>
          <div className="number">{String(v)}</div>
        </div>
      ))}
    </div>
  );
}
function Admin() {
  const stats = useData("/admin/statistics"),
    system = useData("/admin/hardware"),
    status = useData("/admin/model-status", true, 10000),
    performance = useData("/models/performance");
  const [model, select] = useState("optimized"),
    [time, record] = useState(""),
    [state, change] = useState("");
  async function call(op: string) {
    if (
      !confirm(
        op === "activate"
          ? "Activate " + model + " for all connected accounts until restart?"
          : "Start expensive CPU retraining on synthetic history?",
      )
    )
      return;
    try {
      await api(
        "/admin/models/" + op,
        "POST",
        op === "activate" ? { model } : undefined,
      );
      invalidate("/admin/model-status");
      notice("Request accepted");
    } catch (e) {
      fail(e);
    }
  }
  return (
    <>
      <Title name="Administration" sub="System aggregates only">
        <button
          onClick={async () => {
            const t = Date.now();
            try {
              const d = await api("/health/ready");
              record(Date.now() - t + " ms");
              change(d.status + " · " + d.database);
              stats.refetch();
              status.refetch();
            } catch (e) {
              fail(e);
            }
          }}
        >
          <RefreshCw />
          Check API
        </button>
      </Title>
      <Load q={stats} />
      <div className="stack">
        <Stats
          data={{
            ...stats.data,
            ...status.data,
            ...system.data,
            API: state || "Unchecked",
            response: time || "—",
          }}
        />
        <div className="row wrap">
          <select value={model} onChange={(e) => select(e.target.value)}>
            {Object.entries(models)
              .filter(([k]) => !["custom", "user", "item", "als"].includes(k))
              .map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
          </select>
          <button onClick={() => call("activate")}>Activate</button>
          <button onClick={() => call("retrain")}>Retrain candidate</button>
        </div>
        <h2>Synthetic benchmarks</h2>
        {performance.data && <Bench rows={performance.data.rows} />}
      </div>
    </>
  );
}
function Analytics() {
  const [mode, pick] = useState("Local playback"),
    [days, range] = useState(30);
  const local = mode === "Local playback",
    log = useData("/media/history"),
    videos = useData("/media"),
    exported = useData("/users/me/export", !local),
    lib = useData("/browser/library", !local),
    interest = useData("/users/me/interests", !local),
    a = useData("/analytics/me", !local);
  const raw = (local ? log.data : exported.data?.events) || [];
  const since = Date.now() - days * 86400000;
  const date = (s: string) =>
    new Date(s.endsWith("Z") || s.includes("+") ? s : s + "Z");
  const rows = raw
    .filter((e: any) => date(e.created).getTime() >= since)
    .sort(
      (a: any, b: any) => date(a.created).getTime() - date(b.created).getTime(),
    );
  const series: Record<string, number> = {},
    cats: Record<string, number> = {},
    creators: Record<string, number> = {},
    progress: Record<string, number> = {};
  const watched = new Set(),
    complete = new Set();
  const intervals: Record<string, [number, number][]> = {};
  let seconds = 0,
    likes = 0,
    dislikes = 0,
    skips = new Set<string>();
  for (let i = days - 1; i >= 0; i--)
    series[new Date(Date.now() - i * 86400000).toISOString().slice(0, 10)] = 0;
  for (const e of rows) {
    const item = local
      ? videos.data?.find((v: any) => vid(v) === e.media_id)
      : lib.data?.videos.find((v: any) => v.id === e.video_id);
    const k = local ? e.data.kind : e.kind,
      id = local ? e.media_id : e.sid + e.video_id,
      day = date(e.created).toISOString().slice(0, 10);
    series[day] = (series[day] || 0) + 1;
    if (k === "like") likes++;
    if (k === "dislike") dislikes++;
    if (k === "skip") skips.add(id);
    if (
      !["progress", "pause", "ended", "skip", "completion", "play"].includes(k)
    )
      continue;
    if (!watched.has(id) && item) {
      cats[item.category] = (cats[item.category] || 0) + 1;
      creators[item.creator_id] = (creators[item.creator_id] || 0) + 1;
    }
    watched.add(id);
    if (local && e.data.span) (intervals[id] ??= []).push(e.data.span);
    if (["ended", "completion"].includes(k) && (!local || !e.data.rate))
      complete.add(id);
    if (local) seconds += e.data.seconds || 0;
    else progress[id] = Math.max(progress[id] || 0, e.data.seconds || 0);
  }
  for (const [id, spans] of Object.entries(intervals)) {
    let end = 0,
      total = 0;
    for (const [a, b] of spans.sort((x, y) => x[0] - y[0])) {
      total += Math.max(0, b - Math.max(a, end));
      end = Math.max(end, b);
    }
    const duration = videos.data?.find((v: any) => vid(v) === id)?.duration;
    complete.delete(id);
    if (duration && total >= duration * 0.9) complete.add(id);
  }
  const daily = Object.entries(series)
      .sort()
      .map(([date, events]) => ({ day: date.slice(5), events })),
    grouped = Object.entries(cats).map(([category, views]) => ({
      category,
      views,
    }));
  const preferences = Object.keys({
    ...interest.data?.short,
    ...interest.data?.long,
  }).map((category) => ({
    category,
    short: interest.data.short[category] || 0,
    long: interest.data.long[category] || 0,
  }));
  const ratio = (n: number) =>
    watched.size ? ((100 * n) / watched.size).toFixed(1) + "%" : "—";
  return (
    <>
      <Title name="Your analytics" sub="Your activity, kept separate by source">
        <select
          aria-label="Date range"
          value={days}
          onChange={(e) => range(+e.target.value)}
        >
          {[7, 30, 90].map((n) => (
            <option key={n} value={n}>
              Last {n} days
            </option>
          ))}
        </select>
        <button
          onClick={() =>
            download(
              "activity.csv",
              "UTC day,Events\n" +
                Object.entries(series)
                  .map(([d, n]) => d + "," + n)
                  .join("\n"),
            )
          }
        >
          <Download />
          CSV
        </button>
      </Title>
      <Chips
        value={mode}
        values={["Local playback", "Simulator"]}
        select={pick}
      />
      <Load q={local ? log : exported} />
      <div className="stack">
        <Stats
          data={{
            "Watch time":
              Math.round(
                seconds + Object.values(progress).reduce((a, b) => a + b, 0),
              ) + " s",
            "Videos watched": watched.size,
            "Completion rate": ratio(complete.size),
            "Likes / dislikes": likes + " / " + dislikes,
            ...(!local
              ? {
                  "Skip rate": ratio(skips.size),
                  Searches:
                    exported.data?.search_history.filter(
                      (v: any) => date(v.created).getTime() >= since,
                    ).length ?? 0,
                }
              : {}),
          }}
        />
        {!rows.length ? (
          <Empty>
            No activity in this period.{" "}
            {local
              ? "Play a private video to begin."
              : "Try a simulated watch."}
          </Empty>
        ) : (
          <>
            <div className="split">
              <div className="box">
                <h2>Daily activity</h2>
                <Chart rows={daily} keys={["events"]} x="day" />
              </div>
              <div className="box">
                <h2>Categories watched</h2>
                {grouped.length ? (
                  <Chart
                    rows={grouped}
                    kind="pie"
                    keys={["views"]}
                    x="category"
                  />
                ) : (
                  <p>No watches recorded.</p>
                )}
              </div>
            </div>
            <div className="box">
              <h2>Activity by day · UTC</h2>
              <div className="heat">
                {daily.map((v) => (
                  <span
                    key={v.day}
                    tabIndex={0}
                    title={v.day + " · " + v.events + " events"}
                    style={{
                      background: v.events
                        ? "rgba(139,92,246," +
                          Math.min(1, 0.35 + v.events * 0.1) +
                          ")"
                        : "var(--raised)",
                    }}
                  />
                ))}
              </div>
            </div>
            <div className="box">
              <h2>Creator activity</h2>
              {Object.entries(creators)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 6)
                .map(([k, v]) => (
                  <p key={k}>
                    {k} · {v} viewed
                  </p>
                ))}
            </div>
          </>
        )}
        {!local && (
          <div className="box">
            <h2>Current interest profile</h2>
            <p>
              Short vs long term · All history ·{" "}
              {interest.data?.shift?.join(", ") || "No shift detected"}
            </p>
            {!!preferences.length && (
              <Chart
                rows={preferences}
                x="category"
                keys={["short", "long"]}
                kind="bar"
              />
            )}
            <p>Observed simulator session durations</p>
            {Object.entries(a.data?.session_seconds || {})
              .slice(-5)
              .map(([k, v], i) => (
                <small key={k}>
                  Session {i + 1} · {Math.round(Number(v))} s　
                </small>
              ))}
          </div>
        )}
      </div>
    </>
  );
}
export default function Insights() {
  return useLocation().pathname === "/admin" ? <Admin /> : <Analytics />;
}
