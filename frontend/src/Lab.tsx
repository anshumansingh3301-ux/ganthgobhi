import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Download,
  RotateCcw,
  Sparkles,
  Save,
  FlaskConical,
  ArrowRight,
  Trash,
  SlidersHorizontal,
} from "lucide-react";
import {
  api,
  download,
  fail,
  invalidate,
  notice,
  set,
  useData,
  vid,
  type Video,
} from "./api";
import { Title, Load, Poster, Empty } from "./ui";
import { Chart } from "./charts";
const defaults = {
  model: "custom",
  weights: [30, 20, 15, 10, 10, 15],
  diversity: 0.12,
  exploration: 0.05,
  freshness: 0.15,
  session: 0.15,
  pool: 200,
};
const names = [
  "Semantic",
  "TF-IDF",
  "Item KNN",
  "User KNN",
  "Implicit ALS",
  "Popularity",
];
export const models: Record<string, string> = {
  custom: "Custom blend",
  optimized: "Optimized hybrid",
  content: "TF-IDF",
  user: "User KNN",
  item: "Item KNN",
  als: "Implicit ALS",
  semantic: "Semantic hybrid",
  rrf: "Rank fusion",
  behaviour: "Behavioural",
  learned: "LightGBM",
  balanced: "Balanced",
  discovery: "Discovery",
  session: "Session",
  trending: "Trending",
  collaborative: "Collaborative",
};
const pct = (n: number) => (n == null ? "—" : (100 * n).toFixed(1) + "%");
function Ranking({
  data,
  other,
  right,
}: {
  data: any;
  other: Video[];
  right?: boolean;
}) {
  return (
    <section className="box ranking">
      <small>{right ? "EXPERIMENT" : "CURRENT"}</small>
      <h2>{models[data.model]}</h2>
      <div className="between">
        <span className="metric">{data.latency.toFixed(1)} ms</span>
        <small>{pct(data.diversity)} category diversity</small>
      </div>
      {data.items.map((v: Video, i: number) => {
        const previous = other.findIndex((a) => vid(a) === vid(v));
        return (
          <button
            key={vid(v)}
            onClick={() => set({ drawer: v })}
            className="rankItem"
            title="Inspect ranking"
          >
            <b>{i + 1}</b>
            <Poster v={v} />
            <div>
              <strong>{v.title}</strong>
              <small>
                {v.category} · Score {v.ranking_score?.toFixed(3)}
              </small>
            </div>
            {previous < 0 ? (
              <em>{right ? "New" : "Out"}</em>
            ) : right && previous !== i ? (
              <em className={previous < i ? "error" : ""}>
                {previous > i ? "↑" : "↓"}
                {Math.abs(i - previous)}
              </em>
            ) : (
              <Sparkles />
            )}
          </button>
        );
      })}
    </section>
  );
}
function Playground() {
  const [c, config] = useState(defaults),
    [applied, apply] = useState(defaults),
    presets = useData("/lab/presets");
  const result = useQuery({
    queryKey: ["rank", applied],
    queryFn: ({ signal }) => api("/lab/rank", "POST", applied, signal),
    staleTime: 0,
  });
  const total = c.weights.reduce((a, b) => a + b, 0),
    custom = c.model === "custom",
    d = result.data;
  function run() {
    if (JSON.stringify(c) === JSON.stringify(applied)) result.refetch();
    else apply(c);
  }
  return (
    <>
      <Title
        name="AI Playground"
        sub="Compare two rankings on your current profile."
      >
        <button disabled={!d} onClick={() => download("rankings.json", d)}>
          <Download />
          Export
        </button>
        <button
          className="primary"
          disabled={result.isFetching || !total}
          onClick={run}
        >
          <Sparkles />
          {result.isFetching ? "Computing…" : "Run comparison"}
        </button>
      </Title>
      <div className="lab">
        <section className="box knobs">
          <div className="between">
            <h2>Configuration</h2>
            <button
              title="Reset"
              aria-label="Reset"
              className="icon"
              onClick={() => {
                config(defaults);
                apply(defaults);
              }}
            >
              <RotateCcw />
            </button>
          </div>
          <select
            aria-label="Algorithm"
            value={c.model}
            onChange={(e) => config({ ...c, model: e.target.value })}
          >
            {Object.entries(models).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          {custom ? (
            <>
              <hr />
              <h3>Signal weights</h3>
              <small>Automatically normalized to 100%</small>
              {names.map((name, i) => (
                <label key={name}>
                  <span className="between">
                    {name}
                    <em>{pct(c.weights[i] / (total || 1))}</em>
                  </span>
                  <input
                    type="range"
                    aria-label={name}
                    value={c.weights[i]}
                    onChange={(e) =>
                      config({
                        ...c,
                        weights: c.weights.map((n, j) =>
                          i === j ? +e.target.value : n,
                        ),
                      })
                    }
                  />
                </label>
              ))}
              {!total && <p className="error">Raise a weight to compare.</p>}
              <hr />
              {(
                ["diversity", "exploration", "freshness", "session"] as const
              ).map((k) => (
                <label key={k}>
                  <span className="between">
                    {k}
                    <em>{pct(c[k])}</em>
                  </span>
                  <input
                    type="range"
                    value={Math.round(c[k] * 100)}
                    onChange={(e) =>
                      config({ ...c, [k]: +e.target.value / 100 })
                    }
                  />
                </label>
              ))}
              <small>
                Freshness and session affect the popularity signal. Sparse
                profiles fall back to popularity.
              </small>
              <label>
                Pool per source
                <select
                  value={c.pool}
                  onChange={(e) => config({ ...c, pool: +e.target.value })}
                >
                  {[50, 100, 200, 500].map((n) => (
                    <option key={n}>{n}</option>
                  ))}
                </select>
              </label>
            </>
          ) : (
            <p>
              Using this model’s native settings. Select Custom blend for
              adjustable weights.
            </p>
          )}
          <button
            disabled={!total}
            onClick={async () => {
              try {
                await api("/lab/presets", "POST", c);
                invalidate("/lab/presets");
                notice("Preset saved");
              } catch (e) {
                fail(e);
              }
            }}
          >
            <Save />
            Save preset
          </button>
          {presets.data?.map((p: any, i: number) => (
            <div key={p.id} className="row">
              <button onClick={() => config(p.data)}>
                #{presets.data.length - i} {models[p.data.model]}
              </button>
              <button
                className="icon"
                aria-label="Remove preset"
                onClick={() =>
                  api("/lab/presets/" + p.id, "DELETE")
                    .then(() => invalidate("/lab/presets"))
                    .catch(fail)
                }
              >
                <Trash />
              </button>
            </div>
          ))}
        </section>
        <div>
          <p className="hint">
            Live simulation · Select any row to inspect contributions. Scores
            are model-specific, not probabilities.
          </p>
          <Load q={result} />
          {d && (
            <div className="split">
              <Ranking data={d.current} other={d.experiment.items} />
              <Ranking data={d.experiment} other={d.current.items} right />
            </div>
          )}
        </div>
      </div>
    </>
  );
}
export function Bench({ rows }: { rows: any[] }) {
  return (
    <div className="tableWrap">
      <table>
        <thead>
          <tr>
            {[
              "Model / history",
              "HR@10",
              "NDCG@10",
              "Diversity",
              "Coverage",
              "Mean latency",
            ].map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((a) => (
            <tr key={a.model ?? a.history}>
              <td>{models[a.model] || a.model || a.history + " events"}</td>
              <td>{pct(a.HR10)}</td>
              <td>{a.NDCG10.toFixed(4)}</td>
              <td>{pct(a.category_diversity)}</td>
              <td>{pct(a.coverage)}</td>
              <td>{a.ms ? a.ms.toFixed(2) + " ms" : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
const scenarios = [
  "Gaming / Technology",
  "Technology / Finance",
  "Comedy / Education",
  "Gaming / temporary",
  "Gaming / mixed",
  "Cold start",
  "Discovery vs relevance",
  "Model comparison",
];
function Experiments() {
  const [name, choose] = useState(scenarios[0]);
  const result = useMutation({
    mutationFn: (n: string) =>
      api("/lab/scenario?name=" + encodeURIComponent(n), "POST"),
  });
  const data = result.data?.rows;
  return (
    <>
      <Title
        name="Experiments"
        sub="Offline synthetic research · Separate from your activity"
      >
        <button
          disabled={!data}
          onClick={() => download("scenario.json", result.data)}
        >
          <Download />
          Export
        </button>
      </Title>
      <div className="box stack">
        <div className="row wrap">
          <select
            aria-label="Scenario"
            value={name}
            disabled={result.isPending}
            onChange={(e) => {
              choose(e.target.value);
              result.reset();
            }}
          >
            {scenarios.map((k) => (
              <option key={k} value={k}>
                {k.replace(" / ", " → ")}
              </option>
            ))}
          </select>
          <button
            className="primary"
            disabled={result.isPending}
            onClick={() => result.mutate(name)}
          >
            <FlaskConical />
            {result.isPending ? "Computing scenario…" : "Run experiment"}
          </button>
        </div>
        {result.isError && <p role="alert">{result.error.message}</p>}
        {!data && !result.isPending && (
          <Empty>Choose a scenario to inspect its results.</Empty>
        )}
        {data?.[0]?.step ? (
          <>
            <div className="row wrap">
              <h2>Interest adaptation</h2>
              <span className="metric">
                {data.at(-1).standard
                  ? "Detected after " + data.at(-1).standard + " events"
                  : "No standard shift detected"}
              </span>
            </div>
            <p>
              Scripted replay · Top-ten target share and Jensen-Shannon
              divergence at selected interactions
            </p>
            <Chart rows={data} x="step" keys={["top10_share", "js"]} />
            <div className="split">
              {[data[0], data.at(-1)].map((a) => (
                <div key={a.step}>
                  <h3>
                    After {a.step} interaction{a.step > 1 ? "s" : ""}
                  </h3>
                  {a.titles.map((s: string, i: number) => (
                    <p key={i}>
                      {i + 1}. {s}
                    </p>
                  ))}
                </div>
              ))}
            </div>
          </>
        ) : (
          data && (
            <>
              <p>
                Phase 6 archived holdout ·{" "}
                {name === "Cold start"
                  ? "100 truncated histories"
                  : "400 synthetic users"}{" "}
                · Pairwise category diversity
              </p>
              <Bench
                rows={
                  name.startsWith("Discovery")
                    ? data.filter((x: any) =>
                        ["learned", "discovery", "balanced"].includes(x.model),
                      )
                    : data
                }
              />
            </>
          )
        )}
      </div>
    </>
  );
}
export default function Lab() {
  return useLocation().pathname === "/experiments" ? (
    <Experiments />
  ) : (
    <Playground />
  );
}
