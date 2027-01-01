import { useState as state, useEffect, useRef, type ReactNode } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";
import {
  UploadCloud,
  ChartSpline,
  ArrowUpRight,
  Film,
  CalendarDays,
  Eye,
  Clock3,
  MousePointerClick,
  Heart,
  Music2,
  Camera as Instagram,
  PlayCircle as Youtube,
  Plus,
  Download,
} from "lucide-react";
import { api, useData, store, notice, fail } from "./api";
import "./studio.css";
type D = Record<string, any>;
const paths = [
    "",
    "import",
    "youtube",
    "instagram",
    "shorts",
    "performance",
    "retention",
    "topics",
    "experiments",
    "planner",
    "reports",
  ],
  labels = [
    "Overview",
    "Import",
    "YouTube",
    "Instagram",
    "Shorts",
    "Performance",
    "Retention",
    "Topics",
    "Experiments",
    "Planner",
    "Reports",
  ];
const statuses = [
  "Idea",
  "Research",
  "Script",
  "Recording",
  "Editing",
  "Ready",
  "Published",
];
const fm = (n: any) =>
  n == null
    ? "—"
    : typeof n === "number"
      ? n.toLocaleString("en-US", { maximumFractionDigits: 2 })
      : String(n);
const titles: D = {
  items: "Content items",
  views: "Views",
  watchHours: "Watch hours",
  avg: "Avg. view · s",
  apv: "Avg. viewed %",
  ctr: "CTR %",
  net: "Net subscribers",
  reachSum: "Reach sum",
  sharesPerReach: "Shares / reach %",
  savesPerReach: "Saves / reach %",
  conversion: "Subscriber conversion %",
  engagement: "Engagement %",
  completion: "Completion %",
  followerChange: "Net follows",
  n: "Rows",
  watch: "Watch · s",
  duration: "Duration · s",
};
const label = (k: string) => titles[k] || k[0].toUpperCase() + k.slice(1);
const defs: D = {
  items: "Distinct content IDs",
  channelReach:
    "Unique reach reported by a single channel total for its own window",
  views: "Reported views, including repeats where counted",
  watchHours: "Reported watch seconds ÷ 3,600",
  ctr: "Impression click rate weighted by impressions",
  avg: "Average seconds watched, weighted by views",
  apv: "Average percent viewed, weighted by views",
  completion: "Reported completion percentage, weighted by views",
  net: "Reported net or gained minus lost",
  reachSum: "Sum of row reach. People can repeat across rows.",
  sharesPerReach: "Shares per 100 reached across rows",
  savesPerReach: "Saves per 100 reached across rows",
  engagement:
    "Likes + comments + shares (+ Instagram saves) per 100 views on YouTube or 100 reached on Instagram",
  conversion: "Subscribers gained per 100 views",
  followerChange: "Follows minus unfollows",
  clicks: "Views from impressions",
};
function download(name: string, v: any, encoded = false) {
  const link = document.createElement("a");
  link.download = name;
  link.href = URL.createObjectURL(
    new Blob([
      encoded
        ? Uint8Array.from(atob(v.encoded), (c) => c.charCodeAt(0))
        : JSON.stringify(v, null, 2),
    ]),
  );
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 3000);
}
function read(f: File) {
  return new Promise<string>((ok, bad) => {
    if (f.size > 5242880) return bad(Error("5 MiB maximum"));
    const r = new FileReader();
    r.onload = () => ok(String(r.result));
    r.onerror = bad;
    r.readAsDataURL(f);
  });
}
function Panel({ title, children, extra }: any) {
  return (
    <section className="csPanel">
      <div className="csRow">
        <h2>{title}</h2>
        {extra}
      </div>
      {children}
    </section>
  );
}
function Table({ rows, keys, choose }: any) {
  const [sort, S] = state(""),
    [desc, B] = state(true),
    [page, P] = state(0);
  if (!rows?.length) return <p>No matching observations.</p>;
  const cols: string[] =
    keys || Array.from(new Set(rows.flatMap((r: D) => Object.keys(r))));
  const a = sort
    ? [...rows].sort((a, b) =>
        a[sort] == null
          ? 1
          : b[sort] == null
            ? -1
            : String(a[sort]).localeCompare(String(b[sort]), "en", {
                numeric: true,
              }) * (desc ? -1 : 1),
      )
    : rows;
  const start = page * 12 >= a.length ? 0 : page * 12;
  return (
    <>
      <div className="csTable">
        <table>
          <thead>
            <tr>
              {cols.map((k) => (
                <th key={k}>
                  <button
                    onClick={() => {
                      S(k);
                      B(k === sort ? !desc : true);
                      P(0);
                    }}
                  >
                    {label(k)} {k === sort ? (desc ? "↓" : "↑") : "↕"}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {a.slice(start, start + 12).map((r: D, i: number) => (
              <tr key={i}>
                {cols.map((k, j) => (
                  <td key={k}>
                    {choose && !j ? (
                      <button onClick={() => choose(r)}>
                        {r[k] || r.id} ↗
                      </button>
                    ) : (
                      fm(r[k])
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {a.length > 12 && (
        <div className="csRow">
          <button disabled={!start} onClick={() => P(page - 1)}>
            Previous
          </button>
          {start + 1}–{Math.min(a.length, start + 12)} of {a.length}
          <button
            disabled={start + 12 >= a.length}
            onClick={() => P(start / 12 + 1)}
          >
            Next
          </button>
        </div>
      )}
    </>
  );
}
function Plot({ rows, x, y, choose }: any) {
  if (!rows.length) return <p>No chart data available.</p>;
  return (
    <div className="csChart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart
          data={rows}
          margin={{ top: 14, left: 0, right: 18 }}
          onClick={(e: any) => {
            if (choose && e.activeIndex != null) choose(rows[e.activeIndex]);
          }}
        >
          <defs>
            <linearGradient id="studioFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#9469ff" stopOpacity=".46" />
              <stop offset="100%" stopColor="#9469ff" stopOpacity="0" />
            </linearGradient>
          </defs>
          <CartesianGrid
            vertical={false}
            stroke="var(--line)"
            strokeDasharray="4 5"
          />
          <XAxis
            dataKey={x}
            minTickGap={42}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => String(v).slice(0, 11)}
          />
          <YAxis
            width={50}
            axisLine={false}
            tickLine={false}
            tickFormatter={(v) =>
              Intl.NumberFormat("en", { notation: "compact" }).format(v)
            }
          />
          <Tooltip
            contentStyle={{
              background: "var(--raised)",
              border: "none",
              borderRadius: 10,
            }}
            formatter={(v: any) => fm(v)}
          />
          <Area
            dataKey={y}
            name={label(y)}
            stroke="#9c79ff"
            strokeWidth={2.6}
            fill="url(#studioFill)"
            isAnimationActive={false}
            dot={rows.length < 15}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
function input(b: D, set: any, k: string, type: any = "text", name = label(k)) {
  const props = {
    "aria-label": name,
    value: b[k] ?? "",
    onChange: (e: any) => set({ ...b, [k]: e.target.value }),
  };
  return (
    <label key={k}>
      {name}
      {Array.isArray(type) ? (
        <select {...props}>
          <option value="">Select…</option>
          {type.map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      ) : type === "long" ? (
        <textarea {...props} />
      ) : (
        <input type={type} step="any" {...props} />
      )}
    </label>
  );
}
const dates = (n: number, tz: string) => {
  const now = new Date(
    new Date().toLocaleDateString("sv-SE", { timeZone: tz }) + "T00:00:00Z",
  );
  return {
    end: now.toISOString().slice(0, 10),
    start: new Date(+now - (n - 1) * 86400000).toISOString().slice(0, 10),
  };
};
const call = (s: string, b: D = {}) => api("/studio" + s, "POST", b);
export default function Studio() {
  const path = useLocation().pathname.split("/")[2] || "",
    nav = useNavigate(),
    index = useData("/studio"),
    info = index.data;
  const [pid, P] = state(sessionStorage.studio || ""),
    [newP, N] = state(false),
    [form, F] = state<D>({ platform: "YouTube", timezone: "Asia/Kolkata" }),
    [busy, B] = state(false);
  const showcase = useData("/mode").data?.showcase;
  const list: D[] = info?.profiles || [],
    target =
      path === "instagram"
        ? "Instagram"
        : ["youtube", "shorts"].includes(path)
          ? "YouTube"
          : "";
  const p =
    list.find((a) => a.key === pid && (!target || a.platform === target)) ||
    list.find((a) => !target || a.platform === target);
  useEffect(() => {
    if (p && target && p.key !== pid) select(p.key);
    const el = document.querySelector<HTMLElement>(".csTabs .active");
    if (el?.parentElement)
      el.parentElement.scrollLeft = Math.max(
        0,
        el.offsetLeft - el.parentElement.offsetLeft - 70,
      );
  }, [p?.key, path]);
  function select(k: string) {
    P(k);
    sessionStorage.studio = k;
  }
  async function create(d: D) {
    B(true);
    try {
      const r = await call("", d);
      await index.refetch();
      select(r.ids[0] || pid);
      N(false);
      nav("/creator");
    } catch (e) {
      fail(e);
    } finally {
      B(false);
    }
  }
  if (!info)
    return (
      <p>
        {index.error
          ? "Unable to load Creator Studio"
          : "Opening Creator Studio…"}
      </p>
    );
  return (
    <div className="cs">
      <div className="csRow csHead">
        <h1>Creator Studio</h1>
        <div className="csLine">
          {p?.demo && <b className="csPill">Demo Data</b>}
          {list.length > 0 && (
            <select
              aria-label="Channel"
              value={p?.key || ""}
              onChange={(e) => {
                select(e.target.value);
                nav("/creator");
              }}
            >
              {!p && <option value="">Select channel</option>}
              {list.map((a) => (
                <option value={a.key} key={a.key}>
                  {a.name}
                </option>
              ))}
            </select>
          )}
          {!showcase && (
            <button className="btn" onClick={() => N(!newP)}>
              <Plus />
              Profile
            </button>
          )}
          <Link className="btn primary" to="/creator/import">
            <UploadCloud />
            Import data
          </Link>
        </div>
      </div>
      <div className="csTabs">
        {paths.map((a, i) => (
          <NavLink key={a} end to={"/creator" + (a ? "/" + a : "")}>
            {labels[i]}
          </NavLink>
        ))}
      </div>
      {!showcase && (!p || newP) && (
        <Panel title="Start a creator workspace">
          <p>
            Temporary demo sessions expire. Register to retain your workspace.
            Keep one profile per channel. Your analytics stay on this computer.
          </p>
          <div className="csForm">
            {input(form, F, "name", "text", "Channel name")}
            {input(form, F, "platform", ["YouTube", "Instagram"])}
            {input(form, F, "timezone")}
          </div>
          <div className="csLine">
            <button
              className="btn primary"
              disabled={busy || !form.name}
              onClick={() => create(form)}
            >
              Create profile
            </button>
            {list.filter((a) => a.demo).length < 4 && (
              <button
                disabled={busy}
                className="btn"
                onClick={() => create({ demo: true })}
              >
                Load four demo channels
              </button>
            )}
          </div>
        </Panel>
      )}
      {p && (
        <Workspace
          key={p.key + path}
          {...{ p, path, info, select, refresh: index.refetch }}
        />
      )}
    </div>
  );
}
function Workspace({ p, path, info, refresh, select }: any) {
  const showcase = useData("/mode").data?.showcase;
  const id = "/" + p.key,
    yt = p.platform === "YouTube",
    hi = store((s) => s.settings.lang === "hi"),
    [opts, O] = state<D>({
      format: path === "shorts" ? "Short" : yt ? "" : "Reel",
      hi,
    }),
    [busy, B] = state(false);

  const [d, Dd] = state<D>(),
    [err, E] = state("");
  const seq = useRef(0);
  async function load(o = opts) {
    try {
      E("");
      const ticket = ++seq.current;
      const data = await call(id + "/dashboard", {
        ...o,
        view: path || "overview",
      });
      if (ticket !== seq.current) return;
      Dd(data);
      O(o);
    } catch (e: any) {
      E(e.message);
    }
  }
  useEffect(() => {
    load();
  }, []);
  async function run(action: string, b: D = {}, reload = true) {
    B(true);
    try {
      const result = await call(id + "/" + action, b);
      if (reload) await load();
      return result;
    } catch (e) {
      fail(e);
    } finally {
      B(false);
    }
  }
  async function remove(k: string, key: string) {
    if (!confirm("Delete this " + k + " record and its associated data?"))
      return;
    try {
      await api("/studio" + id + "/" + k + "/" + key, "DELETE");
      await load({ ...opts, age: "", start: "", end: "" });
    } catch (e) {
      fail(e);
    }
  }
  if (!d) return <p>{err || "Reading channel data…"}</p>;
  const ctx = { p, d, run, remove, busy, opts, load, yt, info };
  return (
    <>
      {err && <p role="alert">{err}</p>}
      {d.batches.some((b: D) => b.source === "Synthetic template") && (
        <b className="csPill">
          Demo Data · synthetic template · roll back before importing real data
        </b>
      )}
      {path === "import" ? (
        <Imports {...ctx} />
      ) : path === "experiments" ? (
        <Experiments {...ctx} />
      ) : path === "planner" ? (
        <Planner {...ctx} />
      ) : path === "reports" ? (
        <Reports {...ctx} />
      ) : (
        <Analysis {...ctx} path={path} />
      )}
      {!showcase && (
        <details className="csPanel">
          <summary>
            Profile & privacy · {p.name} · {p.timezone}
          </summary>
          <p>
            Includes all analytics, ideas, reports history and images for this
            channel. Credentials stay excluded.
          </p>
          <div className="csLine">
            <button
              className="btn"
              onClick={async () => {
                const v = await run("export", {}, false);
                if (v) download("creator.json", v);
              }}
            >
              Export profile
            </button>
            <button
              className="btn"
              onClick={async () => {
                if (
                  confirm(
                    "Permanently delete " +
                      p.name +
                      " and all its Studio records?",
                  )
                ) {
                  try {
                    await api("/studio" + id, "DELETE");
                    select("");
                    await refresh();
                  } catch (e) {
                    fail(e);
                  }
                }
              }}
            >
              Delete profile
            </button>
          </div>
        </details>
      )}
    </>
  );
}
function Analysis(ctx: any) {
  const { p, path, d, opts, load, yt } = ctx,
    [custom, C] = state<D>({}),
    [metric, M] = state("views"),
    [item, I] = state<D>(),
    [group, G] = state("bucket"),
    [bounds, B] = state("30,60,180,600");
  const s = d.summary,
    vs: D[] = d.videos,
    ks = Object.keys(s).filter((k) => k !== "watch"),
    series = [...vs].sort((a, b) => a.end.localeCompare(b.end)),
    rank = vs.filter((v) => v.views != null).sort((a, b) => b.views - a.views),
    y = ks.includes(metric) ? metric : ks[0];
  const fields = yt
    ? [
        "views",
        "watchHours",
        "impressions",
        "ctr",
        "avg",
        "apv",
        "net",
        "likes",
        "comments",
        "shares",
      ]
    : [
        "views",
        "reachSum",
        "avg",
        "engagement",
        "likes",
        "comments",
        "shares",
        "saves",
        "follows",
        "sharesPerReach",
        "savesPerReach",
      ];
  useEffect(() => {
    I(undefined);
  }, [d]);
  const items = [...new Set([...fields, ...ks])],
    icons = [Eye, Clock3, MousePointerClick, Heart],
    days = [
      ...new Set(vs.map((r) => r.published?.slice(0, 10)).filter(Boolean)),
    ].sort();
  return (
    <>
      <div className="csRow">
        <div className="csLine">
          {yt ? <Youtube /> : <Instagram />}
          <strong>{p.name}</strong>
          <span>{d.window}</span>
        </div>
        <div className="csLine">
          {yt && path !== "shorts" && (
            <select
              aria-label="Content format"
              value={opts.format}
              onChange={(e) =>
                load({
                  ...opts,
                  format: e.target.value,
                  period: "",
                  start: "",
                  end: "",
                  age: "",
                })
              }
            >
              <option value="">All formats</option>
              <option>Video</option>
              <option>Short</option>
              <option>Unclassified</option>
            </select>
          )}
          <select
            aria-label="Reporting period"
            disabled={!d.daily}
            value={opts.period || ""}
            onChange={(e) => {
              const n = e.target.value;
              load({
                ...opts,
                period: n,
                ...(Number(n) ? dates(+n, p.timezone) : { start: "", end: "" }),
              });
            }}
          >
            <option value="">All dates</option>
            {[7, 28, 90, 365].map((n) => (
              <option value={n} key={n}>
                Last {n} days
              </option>
            ))}
            <option value="custom">Custom</option>
          </select>
        </div>
      </div>
      {opts.period === "custom" && (
        <div className="csLine">
          {input(custom, C, "start", "date")}
          {input(custom, C, "end", "date")}
          <button className="btn" onClick={() => load({ ...opts, ...custom })}>
            Apply dates
          </button>
        </div>
      )}
      {!d.daily && (
        <p>Date filters require daily data. Windows are kept intact.</p>
      )}
      {path === "retention" ? (
        <Retention {...ctx} />
      ) : path === "topics" ? (
        <Topics {...ctx} />
      ) : (
        <>
          {!vs.length ? (
            <Panel title="No performance rows for this selection">
              <Link to="/creator/import">Import authorized data ↗</Link> or
              change the format and dates.
            </Panel>
          ) : (
            <>
              <div className="csKpis">
                {items.slice(0, 4).map((k, i) => {
                  const Icon = icons[i];
                  return (
                    <button
                      key={k}
                      title={defs[k] || label(k)}
                      onClick={() => M(k)}
                    >
                      <span>
                        <Icon />
                        {label(k)}
                      </span>
                      <b>
                        {fm(s[k])}
                        {s[k] != null && (k === "ctr" || k === "engagement")
                          ? "%"
                          : ""}
                      </b>
                      {k === "views" && d.growth != null && (
                        <small>{d.growth}% vs previous period</small>
                      )}
                    </button>
                  );
                })}
              </div>
              <div className="csSplit">
                <Panel
                  title="Content performance"
                  extra={
                    <select
                      aria-label="Chart metric"
                      value={y}
                      onChange={(e) => M(e.target.value)}
                    >
                      {ks.map((k) => (
                        <option key={k} value={k}>
                          {label(k)}
                        </option>
                      ))}
                    </select>
                  }
                >
                  <p>One point per item by window end · click to inspect</p>
                  <Plot rows={series} x="end" y={y} choose={I} />
                </Panel>
                <Panel title="Top content" extra={<ArrowUpRight />}>
                  <p>Ranked by reported views</p>
                  {rank.slice(0, 5).map((v, i) => (
                    <button className="csRank" key={v.id} onClick={() => I(v)}>
                      <i>{i + 1}</i>
                      <span>{v.title || v.id}</span>
                      <strong>{fm(v.views)}</strong>
                    </button>
                  ))}
                  {!rank.length && <p>Views unavailable</p>}
                </Panel>
              </div>
              {item && (
                <Panel
                  title={item.title || item.id}
                  extra={
                    <button className="btn" onClick={() => I(undefined)}>
                      Close
                    </button>
                  }
                >
                  <Table rows={[item]} />
                </Panel>
              )}
              <Panel title="Metric breakdown">
                <div className="csMini">
                  {items.slice(4).map((k) => (
                    <div key={k}>
                      {label(k)}
                      <b>{fm(s[k])}</b>
                    </div>
                  ))}
                </div>
                <p>
                  {days.length
                    ? new Set(vs.filter((r) => r.published).map((r) => r.id))
                        .size +
                      " known uploads · " +
                      days[0] +
                      " to " +
                      days.at(-1) +
                      " · " +
                      fm(
                        (7 * vs.filter((r) => r.published).length) /
                          (1 +
                            (Date.parse(days.at(-1)) - Date.parse(days[0])) /
                              86400000),
                      ) +
                      " per observed week"
                    : "Publication dates unavailable"}
                </p>
                <details>
                  <summary>Definitions & coverage</summary>
                  <p>
                    — means missing or incomplete. Rates use matched
                    denominators. Growth requires consecutive complete date
                    coverage.
                  </p>
                  {items.map((k) => (
                    <p key={k}>
                      <b>{label(k)}</b> ·{" "}
                      {defs[k] ||
                        "Sum of reported " + k + " across selected rows"}
                    </p>
                  ))}
                </details>
              </Panel>
              <Panel title="Channel insights">
                {!d.insights.length && (
                  <p>
                    Insufficient matched observations. Import dates, views and
                    comparable metrics.
                  </p>
                )}
                <div className="csCards">
                  {d.insights.slice(0, 6).map((r: D, i: number) => (
                    <article key={i}>
                      <small>{r.title}</small>
                      <h3>{r.observation}</h3>
                      <p>{r.evidence}</p>
                      <p>{r.possible}</p>
                      <b>{r.test}</b>
                      <p>{r.limit}</p>
                    </article>
                  ))}
                </div>
              </Panel>
              <Panel
                title="Publishing patterns"
                extra={
                  <select value={group} onChange={(e) => G(e.target.value)}>
                    {Object.keys(d.panels).map((k) => (
                      <option value={k} key={k}>
                        {k === "bucket" ? "Duration · seconds" : label(k)}
                      </option>
                    ))}
                  </select>
                }
              >
                <p>
                  Historical posts · {p.timezone} · audience activity unknown.
                  Compare matched formats and ages. Duration bands use the first
                  matching upper bound.
                </p>
                <div className="csLine">
                  {d.daily && (
                    <label>
                      Days since upload
                      <input
                        type="number"
                        min="0"
                        placeholder="Any"
                        defaultValue={opts.age}
                        onBlur={(e) => load({ ...opts, age: e.target.value })}
                      />
                    </label>
                  )}
                  {group === "bucket" && (
                    <>
                      <label>
                        Bucket limits
                        <input
                          value={bounds}
                          onChange={(e) => B(e.target.value)}
                        />
                      </label>
                      <button
                        className="btn"
                        onClick={() =>
                          load({ ...opts, cuts: bounds.split(",").map(Number) })
                        }
                      >
                        Apply buckets
                      </button>
                    </>
                  )}
                </div>
                {d.panels[group].length > 1 && (
                  <p>
                    Most views per item in this selection ·{" "}
                    {[...d.panels[group]]
                      .filter((x: D) => x.viewsPerItem != null)
                      .sort((a, b) => b.viewsPerItem - a.viewsPerItem)[0]
                      ?.label || "Insufficient evidence"}{" "}
                    · compare sample sizes before drawing conclusions.
                  </p>
                )}
                <Table rows={d.panels[group]} />
              </Panel>
              <Panel
                title="Compare content"
                extra={
                  <span>
                    Lowest views ·{" "}
                    {rank.at(-1)?.title || rank.at(-1)?.id || "—"}
                  </span>
                }
              >
                <Table
                  rows={rank.concat(vs.filter((r) => r.views == null))}
                  keys={[
                    "title",
                    "category",
                    "format",
                    "duration",
                    "start",
                    "end",
                    ...items.filter((k) => k !== "items"),
                  ]}
                  choose={(v: D) => {
                    I(v);
                    window.scrollTo(0, 380);
                  }}
                />
              </Panel>
            </>
          )}
          {d.totals.length > 0 && (
            <Panel title="Channel totals · separate from item sums">
              <Table rows={d.totals} />
            </Panel>
          )}
          {d.traffic.length > 0 && (
            <Panel title="Traffic breakdown">
              <Table rows={d.traffic} />
            </Panel>
          )}
          {path === "performance" && <Editor {...ctx} kind="variants" />}
        </>
      )}
    </>
  );
}
export function Imports({ p, d, run, busy, remove, info, yt }: any) {
  const [form, F] = state<D>({ format: yt ? "Video" : "Reel" }),
    [v, V] = state<D>(),
    [file, A] = state(""),
    [a, S] = state<D>({}),
    [msg, H] = state("");
  const c = d.connection,
    configured = info.configured[p.platform];
  async function preview(body: D, commit = false) {
    F(body);
    V(undefined);
    const r = await run("import", { ...body, commit }, commit);
    V(commit ? undefined : r);
    if (commit && r) {
      H(r.count + " rows imported");
      A("");
      F({ format: form.format });
    }
  }
  async function add(f?: File) {
    if (!f) return;
    try {
      A(f.name);
      H("");
      await preview({
        ...form,
        ext: f.name.split(".").pop()?.toLowerCase(),
        encoded: (await read(f)).split(",")[1],
        mapping: {},
      });
    } catch (e) {
      fail(e);
    }
  }
  const pending = useRef(false);
  useEffect(() => {
    const q = new URLSearchParams(location.search);
    if (
      !pending.current &&
      q.get("code") &&
      sessionStorage.oauthProfile === p.key
    ) {
      pending.current = true;
      history.replaceState({}, "", location.pathname);
      run("oauth", {
        op: "finish",
        code: q.get("code"),
        state: q.get("state"),
      });
    }
  }, []);
  return (
    <>
      <Panel
        title={p.platform + " import"}
        extra={
          <a href={"/" + p.platform + ".csv"} download>
            CSV template ↓
          </a>
        }
      >
        {p.demo ? (
          <p>
            Demo profiles are isolated. Choose + Profile and create your own
            channel to import.
          </p>
        ) : (
          <>
            <div className="csForm">
              {input(
                form,
                (n: D) => {
                  F(n);
                  V(undefined);
                },
                "format",
                yt ? ["Video", "Short"] : ["Reel"],
                "Fallback format",
              )}
              {["start", "end"].map((k) =>
                input(
                  form,
                  (n: D) => {
                    F(n);
                    V(undefined);
                  },
                  k,
                  "date",
                  "Window " + k,
                ),
              )}
            </div>
            <label
              className="csDrop"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                add(e.dataTransfer.files[0]);
              }}
            >
              <UploadCloud />
              <b>{file || "Drop a file or browse"}</b>Authorized CSV or XLSX ·
              first sheet · 5 MiB · 5,000 rows
              <input
                hidden
                type="file"
                accept=".csv,.xlsx"
                onChange={(e) => {
                  add(e.target.files?.[0]);
                  e.target.value = "";
                }}
              />
            </label>
            <p>
              Use stable IDs, ISO dates and percentage points. Map watch hours,
              minutes or seconds separately. Reporting dates override window
              defaults. Traffic sources stay separate.
            </p>
            <label className="csLine">
              <input
                type="checkbox"
                checked={!!form.totals}
                onChange={(e) => {
                  F({ ...form, totals: e.target.checked });
                  V(undefined);
                }}
              />
              Entire file contains channel totals
            </label>
            {form.encoded && !v && (
              <button
                className="btn"
                disabled={busy}
                onClick={() => preview(form)}
              >
                Preview mapping
              </button>
            )}
            {v && (
              <>
                {v.synthetic && (
                  <b className="csPill">
                    Demo Data · only import in an empty profile
                  </b>
                )}
                <h3>Column mapping</h3>
                <div className="csForm">
                  {v.headers.map((k: string, i: number) => (
                    <label key={k}>
                      {k} · {String(v.sample[0][i] || "").slice(0, 22)}
                      <select
                        aria-label={"Map " + k}
                        value={v.mapping[k]}
                        onChange={(e) =>
                          preview({
                            ...form,
                            mapping: { ...v.mapping, [k]: e.target.value },
                          })
                        }
                      >
                        <option value="">Ignore</option>
                        {v.fields.map((j: string) => (
                          <option key={j} value={j}>
                            {j} {v.units[j] === j ? "" : v.units[j]}
                          </option>
                        ))}
                      </select>
                    </label>
                  ))}
                </div>
                <h3>Preview · {v.count} rows</h3>
                <Table rows={v.preview} />
                {v.errors.map((s: string) => (
                  <p role="alert" key={s}>
                    {s}
                  </p>
                ))}
                <button
                  className="btn primary"
                  disabled={busy || !!v.errors.length}
                  onClick={() => preview(form, true)}
                >
                  Confirm import
                </button>
              </>
            )}
            {msg && <h3>{msg}</h3>}
          </>
        )}
      </Panel>
      <Panel title="Import history">
        {d.batches.map((r: D) => (
          <div className="csRow" key={r.key}>
            {r.source} · {r.count} rows · {r.created.slice(0, 16)} UTC
            <button className="btn" onClick={() => remove("batches", r.key)}>
              Roll back
            </button>
          </div>
        ))}
      </Panel>
      <Panel title="Official API">
        <p>
          {!configured
            ? "Credentials not configured · file imports available"
            : c.connected
              ? c.expired
                ? "Access expired · refresh on sync or reconnect"
                : "Connected"
              : "Disconnected"}{" "}
          · Read-only · manual sync uses platform quota.
        </p>
        {configured && !p.demo && (
          <div className="csLine">
            <button
              className="btn"
              onClick={async () => {
                const r = await run("oauth", { op: "begin" }, false);
                if (r) {
                  sessionStorage.oauthProfile = p.key;
                  location.assign(r.url);
                }
              }}
            >
              Authorize
            </button>
            {c.connected && (
              <>
                <select
                  aria-label="Authorized account"
                  onChange={(e) => S({ ...a, account: e.target.value })}
                >
                  <option value="">Account</option>
                  {c.accounts.map((x: D) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </select>
                {yt && ["start", "end"].map((k) => input(a, S, k, "date"))}
                <button
                  className="btn"
                  onClick={() => run("oauth", { ...a, op: "sync" })}
                >
                  Sync
                </button>
                <button
                  className="btn"
                  onClick={() => run("oauth", { op: "disconnect" })}
                >
                  Disconnect
                </button>
              </>
            )}
          </div>
        )}
      </Panel>
    </>
  );
}
function Retention({ d, run, remove }: any) {
  const key = (r: D) => [r.id, r.start, r.end].join(" · "),
    keys = [...new Set<string>(d.retention.map(key))],
    [v, V] = state(keys[0]),
    [b, F] = state<D>({});
  useEffect(() => {
    if (!keys.includes(v)) V(keys[0]);
  }, [d]);
  const pts: D[] = d.retention
    .filter((r: D) => key(r) === v)
    .sort((a: D, b: D) => a.second - b.second);
  return (
    <>
      <Panel
        title="Audience retention"
        extra={
          <select value={v} onChange={(e) => V(e.target.value)}>
            {keys.map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        }
      >
        {pts.length ? (
          <>
            <p>
              {pts[0].title} · First point at {pts[0].second}s ·{" "}
              {fm(pts[0].retention)}% · values over 100% can reflect repeat
              viewing.
            </p>
            <Plot rows={pts} x="second" y="retention" />
            {pts
              .slice(1)
              .map((r, i) => ({
                delta: r.retention - pts[i].retention,
                start: pts[i].second,
                end: r.second,
              }))
              .sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta))
              .slice(0, 4)
              .map((a) => (
                <p key={a.end}>
                  {a.start}s → {a.end}s · {a.delta > 0 ? "Rise" : "Change"}{" "}
                  {fm(a.delta)} pp · Review pacing or replay context. Cause
                  unknown.
                </p>
              ))}
            <div className="csLine">
              {input(b, F, "second", "number")}
              {input(b, F, "note")}
              <button
                className="btn"
                onClick={() => run("annotations", { ...b, id: v })}
              >
                Annotate
              </button>
            </div>
            {d.annotations
              .filter((a: D) => a.id === v)
              .map((a: D) => (
                <p key={a.key}>
                  {a.second}s · {a.note}{" "}
                  <button onClick={() => remove("annotations", a.key)}>
                    Remove
                  </button>
                </p>
              ))}
          </>
        ) : (
          <p>
            No detailed curve. Map second and retention for each video
            timestamp.
          </p>
        )}
      </Panel>
      <Panel title="Average retention">
        <Table
          rows={d.videos}
          keys={["title", "id", "avg", "apv", "completion"]}
        />
      </Panel>
    </>
  );
}
function Topics({ d, run, opts, p, busy }: any) {
  const [r, R] = state<D>(),
    [ed, F] = state<D>({});
  return (
    <Panel
      title="Topic discovery"
      extra={
        <button
          disabled={busy || !d.videos.length}
          className="btn primary"
          onClick={async () => R(await run("topics", opts, false))}
        >
          {busy ? "Working…" : "Cluster titles"}
        </button>
      }
    >
      <p>
        Local multilingual embeddings · titles, tags, descriptions and manual
        topics · largest matching age group, up to 250 items. Channel patterns
        only.
      </p>
      {r && (
        <>
          <h3>
            {r.clusters.length} topics · {r.n} items · {r.format} · median{" "}
            {fm(r.base)} views
          </h3>
          <p>
            Topic diversity (1 − sum of squared shares) · {r.diversity} · Age
            and span in days ·{" "}
            {r.age?.join(" / ") || "Unknown, interpret cautiously"}
          </p>
          <div className="csCards">
            {r.clusters.map((c: D, i: number) => (
              <article key={i}>
                <small>
                  {c.n} observations · {fm(c.median)} median views
                </small>
                <h3>{c.topic}</h3>
                <p>
                  {c.median > r.base
                    ? "Above channel median"
                    : "At or below median"}{" "}
                  · {c.limit}
                </p>
                <p>Evidence · {c.related.join(", ")}</p>
                <p>Similar · {c.similar.join(", ")}</p>
                <p>{c.test}</p>
                <input
                  aria-label="Series idea"
                  value={ed[i] ?? c.suggestion}
                  onChange={(e) => F({ ...ed, [i]: e.target.value })}
                />
                <button
                  className="btn"
                  onClick={async () => {
                    if (
                      await run("ideas", {
                        title: ed[i] ?? c.suggestion,
                        platform: p.platform,
                        category: c.topic,
                        status: "Idea",
                        notes: c.test,
                      })
                    )
                      notice("Saved to planner");
                  }}
                >
                  Save to planner
                </button>
              </article>
            ))}
          </div>
        </>
      )}
    </Panel>
  );
}
const forms: D = {
  ideas: {
    title: "text",
    description: "long",
    thumbnail: "text",
    platform: ["YouTube", "Instagram"],
    category: "text",
    day: "date",
    audience: "text",
    hook: "text",
    notes: "long",
    status: statuses,
  },
  variants: {
    title: "text",
    video: "text",
    day: "date",
    category: "text",
    source: "text",
    impressions: "number",
    ctr: "number",
    clicks: "number",
    watch: "number",
    notes: "long",
  },
  experiments: {
    hypothesis: "long",
    factor: [
      "Thumbnail",
      "Title",
      "Hook",
      "Duration",
      "Editing",
      "Posting time",
      "Language",
      "Category",
      "Face vs faceless",
    ],
    design: ["Observational", "Randomized"],
    start: "date",
    end: "date",
    control: "text",
    variant: "text",
    metric: "text",
    sample: "number",
    results: "long",
    notes: "long",
    conclusion: "long",
  },
};
function Editor({ kind, p, d, run, remove, busy, day }: any) {
  const init =
    kind === "ideas"
      ? { status: "Idea", platform: p.platform, day: day || "" }
      : kind === "experiments"
        ? { design: "Observational" }
        : {};
  const [b, F] = state<D>(init),
    [mobile, M] = state(false);
  useEffect(() => {
    if (day) F((x) => ({ ...x, day }));
  }, [day]);
  const variant = kind === "variants",
    exp = kind === "experiments";
  return (
    <Panel
      title={
        exp
          ? "Experiment notebook"
          : variant
            ? "Thumbnail comparison"
            : "Content ideas"
      }
    >
      {variant && (
        <p>
          Compare matched traffic sources and sample sizes. Historical CTR
          cannot establish causality.
        </p>
      )}
      <div className="csForm">
        {Object.entries(forms[kind]).map(([k, type]) =>
          input(
            b,
            F,
            k,
            type,
            (
              {
                day: "Publication date",
                sample: "Sample size",
                thumbnail: "Thumbnail concept",
                notes: kind === "ideas" ? "Script notes" : "Notes",
                metric: "Primary metric",
              } as D
            )[k],
          ),
        )}
      </div>
      {variant && (
        <>
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={async (e) => {
              const f = e.target.files?.[0];
              if (f)
                try {
                  F({ ...b, image: await read(f) });
                } catch (e) {
                  fail(e);
                }
            }}
          />
          {b.image && <img width="240" src={b.image} />}
          <button className="btn" onClick={() => M(!mobile)}>
            {mobile ? "Full preview" : "Mobile preview"}
          </button>
        </>
      )}
      {exp && (
        <>
          <label className="csLine">
            <input
              type="checkbox"
              checked={!!b.binary}
              onChange={(e) => F({ ...b, binary: e.target.checked })}
            />
            Independent binary outcomes · 95% Wilson intervals per arm
          </label>
          {b.binary && (
            <div className="csForm">
              {["controlN", "controlWins", "variantN", "variantWins"].map((k) =>
                input(
                  b,
                  F,
                  k,
                  "number",
                  k.replace("Wins", " successes").replace("N", " trials"),
                ),
              )}
            </div>
          )}
        </>
      )}
      <div className="csLine">
        <button
          disabled={busy}
          className="btn primary"
          onClick={async () => {
            if (await run(kind, b)) F(init);
          }}
        >
          {b.key
            ? "Update"
            : exp
              ? "Save experiment"
              : variant
                ? "Save variant"
                : "Save idea"}
        </button>
        {b.key && <button onClick={() => F(init)}>Cancel</button>}
      </div>
      <div className="csCards">
        {d[kind].map((r: D) => (
          <article key={r.key}>
            {r.image && (
              <img src={r.image} style={{ width: mobile ? 150 : "100%" }} />
            )}
            <h3>{r.hypothesis || r.title}</h3>
            {Object.entries(r)
              .filter(
                ([k, v]) =>
                  ![
                    "image",
                    "key",
                    "title",
                    "hypothesis",
                    "created",
                    "binary",
                  ].includes(k) && v !== "",
              )
              .map(([k, v]) => (
                <p key={k}>
                  {label(k)} · {Array.isArray(v) ? v.join("–") + "%" : fm(v)}
                </p>
              ))}
            {exp && (
              <p>
                {!r.sample || !r.results
                  ? "Insufficient evidence"
                  : "No winner inferred"}{" "}
                ·{" "}
                {r.design === "Randomized"
                  ? "Check assignment and power."
                  : "Possible confounding."}
              </p>
            )}
            <div className="csLine">
              <button
                className="btn"
                onClick={() => {
                  const { controlCI, variantCI, ...rest } = r;
                  F(rest);
                  window.scrollTo(0, 0);
                }}
              >
                Edit
              </button>
              <button onClick={() => remove(kind, r.key)}>Delete</button>
            </div>
          </article>
        ))}
      </div>
    </Panel>
  );
}
function Experiments(ctx: any) {
  const [b, F] = state<D>({
      impressions: 10000,
      ctr: 4,
      minutes: 3,
      conversion: 1,
    }),
    [r, R] = state<D>();
  return (
    <>
      <Editor {...ctx} kind="experiments" />
      <Panel title="What if? · hypothetical only">
        <p>
          Assumes one view per click. Clicks = impressions × CTR / 100. Hours =
          clicks × minutes / 60. Subscribers = clicks × conversion / 100. No
          platform prediction.
        </p>
        <div className="csForm">
          {Object.keys(b).map((k) =>
            input(
              b,
              (x: D) => {
                F(x);
                R(undefined);
              },
              k,
              "number",
            ),
          )}
        </div>
        <button
          className="btn"
          onClick={async () => R(await ctx.run("scenario", b, false))}
        >
          Calculate scenario
        </button>
        {r && <Table rows={[r]} />}
      </Panel>
    </>
  );
}
function Planner(ctx: any) {
  const { d, run, p } = ctx,
    [board, T] = state(false),
    [day, S] = state(""),
    [month, M] = state(dates(1, p.timezone).end.slice(0, 7));
  const [y, m] = month.split("-").map(Number),
    lead = new Date(y, m - 1, 1).getDay(),
    n = new Date(y, m, 0).getDate();
  return (
    <>
      <Panel
        title="Publishing calendar"
        extra={
          <div className="csLine">
            <button className="btn" onClick={() => T(!board)}>
              {board ? "Calendar" : "Kanban"}
            </button>
            <button onClick={() => download("ideas.json", d.ideas)}>
              JSON ↓
            </button>
            <button
              onClick={async () => {
                const r = await run("csv", {}, false);
                if (r) download("ideas.csv", r, true);
              }}
            >
              CSV ↓
            </button>
          </div>
        }
      >
        {board ? (
          <div className="csBoard">
            {statuses.map((s) => (
              <article key={s}>
                <h3>{s}</h3>
                {d.ideas
                  .filter((a: D) => a.status === s)
                  .map((a: D) => (
                    <div key={a.key}>
                      <p>{a.title}</p>
                      <select
                        value={s}
                        onChange={(e) =>
                          run("ideas", { ...a, status: e.target.value })
                        }
                      >
                        {statuses.map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    </div>
                  ))}
              </article>
            ))}
          </div>
        ) : (
          <>
            <input
              type="month"
              value={month}
              onChange={(e) => e.target.value && M(e.target.value)}
            />
            <div className="csCalendar">
              {["Su", "Mo", "Tu", "We", "Th", "Fr", "Sa"].map((k) => (
                <b key={k}>{k}</b>
              ))}
              {Array.from({ length: n + lead }, (_, i) => {
                const a = month + "-" + String(i - lead + 1).padStart(2, "0");
                return i < lead ? (
                  <div key={i} />
                ) : (
                  <button
                    key={i}
                    className={a === day ? "primary" : ""}
                    onClick={() => S(a)}
                  >
                    {i - lead + 1}
                    {d.ideas
                      .filter((r: D) => r.day === a)
                      .map((r: D) => (
                        <small key={r.key}>{r.title}</small>
                      ))}
                  </button>
                );
              })}
            </div>
          </>
        )}
      </Panel>
      <Editor {...ctx} day={day} kind="ideas" />
    </>
  );
}
function Reports({ info, d, yt, run, p, opts }: any) {
  const [end, setEnd] = state(dates(1, p.timezone).end);
  async function generate(name: string, i: number, ext: string) {
    const r = await run("report", {
      ...opts,
      format: "",
      name,
      ext,
      ...(i < 2
        ? {
            end,
            start: new Date(Date.parse(end) - (i === 0 ? 6 : 29) * 86400000)
              .toISOString()
              .slice(0, 10),
          }
        : {}),
    });
    if (r) download(name + "." + ext, r, true);
  }
  return (
    <>
      <Panel title="Report library">
        <p>
          All formats · rolling 7 or 30 calendar days for weekly and monthly
          reports. Other reports use available history.
        </p>
        {d.daily && (
          <label>
            Weekly and monthly report end
            <input
              type="date"
              value={end}
              onChange={(e) => e.target.value && setEnd(e.target.value)}
            />
          </label>
        )}
        <div className="csCards">
          {info.reports.map((name: string, i: number) =>
            i === 3 && yt ? null : (
              <article key={name}>
                <ChartSpline />
                <h3>{name}</h3>
                {i < 2 && !d.daily ? (
                  <p>Requires daily records</p>
                ) : (
                  <div className="csLine">
                    {["pdf", "csv"].map((ext) => (
                      <button
                        key={ext}
                        className="btn"
                        onClick={() => generate(name, i, ext)}
                      >
                        <Download />
                        {ext.toUpperCase()}
                      </button>
                    ))}
                  </div>
                )}
              </article>
            ),
          )}
        </div>
      </Panel>
      <Panel title="Generated reports">
        <Table rows={d.reports} keys={["name", "window", "ext", "created"]} />
      </Panel>
    </>
  );
}
