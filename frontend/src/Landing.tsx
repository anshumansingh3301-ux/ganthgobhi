import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowUpRight,
  ArrowRight,
  Play,
  SlidersHorizontal,
  Layers,
  ChartNoAxesColumn,
  Search,
} from "lucide-react";
import { login, fail, useData } from "./api";
import { Logo, Art } from "./ui";
import { blend } from "./blend.mjs";
import "./landing.css";
const samples = [
  ["Space exploration", 6, "Why stars change colour"],
  ["Travel films", 8, "A new route through the mountains"],
  ["Gaming", 1, "Building a better strategy"],
] as const;
export default function Landing() {
  const nav = useNavigate(),
    [busy, B] = useState(false),
    [tab, T] = useState(0),
    [weight, W] = useState(62),
    [q, Q] = useState(0);
  const mode = useData("/mode").data;
  async function explore(to = "/home") {
    B(true);
    try {
      await login("demo");
      nav(to);
    } catch (e) {
      fail(e);
    } finally {
      B(false);
    }
  }
  return (
    <div className="landing">
      <header>
        <Logo />
        <div>
          <a href="#product">Product</a>
          <a href="#stack">Architecture</a>
          <a href="/guide.html">Docs ↗</a>
        </div>
        {mode?.showcase ? (
          <b>Isolated demo</b>
        ) : (
          <div>
            <Link to="/login">Log in</Link>
            <Link className="btn" to="/register">
              Register
            </Link>
          </div>
        )}
      </header>
      <section className="landHero">
        <div>
          <small>
            <i /> HYBRID VIDEO RECOMMENDATIONS
          </small>
          <h1>
            Discover What
            <br />
            <em>You Love.</em>
          </h1>
          <p>
            Find new favorites in your private video library. Explore how
            recommendations work and see what keeps your audience watching.
          </p>
          <div className="landActions">
            <button
              className="btn primary"
              disabled={busy}
              onClick={() => explore()}
            >
              <Play fill="currentColor" />
              {busy ? "Opening…" : "Explore Demo"}
            </button>
            <a href="#product">
              See how it works <ArrowRight />
            </a>
          </div>
          <p className="landNote">
            Synthetic data · Temporary session · No account needed
          </p>
        </div>
        <div className="fan">
          <div className="fanBack">
            <Art tile={8} />
          </div>
          <div className="fanMid">
            <Art tile={1} />
          </div>
          <div className="fanFront">
            <Art tile={6} />
            <div>
              <span>SCIENCE</span>
              <h2>Deep space</h2>
            </div>
          </div>
          <div className="fanCard">
            <small>
              <Layers /> Hybrid ranking
            </small>
            {["Content", "Collaborative", "Semantic"].map((k, i) => (
              <label key={k}>
                {k}
                <meter value={[0.45, 0.35, 0.2][i]} />
                {[45, 35, 20][i]}%
              </label>
            ))}
            <span>Illustrative signal mix</span>
          </div>
        </div>
      </section>
      <div className="landStrip">
        <strong>
          5,000 <span>catalogue videos</span>
        </strong>
        <strong>
          1,000 <span>synthetic users</span>
        </strong>
        <strong>
          4 <span>creator demos</span>
        </strong>
      </div>
      <section id="product">
        <small>PRODUCT TOUR</small>
        <h2>Inside GanthGobhi</h2>
        <div className="landActions">
          {["Ranking lab", "Semantic search", "Creator Studio"].map((v, i) => (
            <button
              key={v}
              className={"btn " + (tab === i ? "primary" : "")}
              onClick={() => T(i)}
            >
              {[<SlidersHorizontal />, <Search />, <ChartNoAxesColumn />][i]}
              {v}
            </button>
          ))}
        </div>
        <div className="tour">
          <div>
            {tab === 0 ? (
              <>
                <h3>How much should similarity matter?</h3>
                <p>
                  Illustrative two-signal blend. Move the slider to compare two
                  fictional candidates. The full lab supports six signals.
                </p>
                <label>
                  Content {weight}% · Collaborative {100 - weight}%
                  <input
                    aria-label="Content weight"
                    type="range"
                    value={weight}
                    onChange={(e) => W(+e.target.value)}
                  />
                </label>
                {["Video A", "Video B"].map((v, i) => (
                  <p key={v}>
                    {v} ·{" "}
                    {blend(i ? 0.25 : 0.9, i ? 0.85 : 0.3, weight).toFixed(3)}
                  </p>
                ))}
              </>
            ) : tab === 1 ? (
              <>
                <h3>Search by meaning</h3>
                <p>
                  Try a query in the live catalogue. Full mode uses MiniLM
                  sentence vectors. Lightweight mode uses character overlap.
                </p>
                <select value={q} onChange={(e) => Q(+e.target.value)}>
                  {samples.map(([name], i) => (
                    <option key={name} value={i}>
                      {name}
                    </option>
                  ))}
                </select>
              </>
            ) : (
              <>
                <h3>Plan your next video</h3>
                <p>
                  Compare matched uploads, inspect retention and turn
                  observations into experiments. Use the synthetic channels to
                  try the workflow.
                </p>
                <a href="/example.pdf" target="_blank" rel="noreferrer">
                  View example report ↗
                </a>
              </>
            )}
            <button
              className="btn primary"
              disabled={busy}
              onClick={() =>
                explore(
                  [
                    "/playground",
                    "/search?q=" + encodeURIComponent(samples[q][0]),
                    "/creator",
                  ][tab],
                )
              }
            >
              Open {["playground", "search", "Creator Studio"][tab]}{" "}
              <ArrowUpRight />
            </button>
          </div>
          {tab === 1 ? (
            <div className="poster">
              <Art tile={samples[q][1]} />
            </div>
          ) : (
            <img
              loading="lazy"
              src={tab ? "/studio.png" : "/lab.png"}
              alt="GanthGobhi application preview"
            />
          )}
        </div>
      </section>
      <section id="stack">
        <small>ARCHITECTURE</small>
        <h2>From retrieval to feedback</h2>
        <p>
          React and TypeScript send requests to FastAPI. The ranking service
          combines text similarity, neighbourhoods and implicit factors. Session
          feedback changes the next ranking. Creator analytics use separate
          tables in SQLite or PostgreSQL.
        </p>
        <div className="landActions">
          <a href="/guide.html">Read documentation ↗</a>
          <a href="/sample.mp4" target="_blank" rel="noreferrer">
            Play original sample ↗
          </a>
        </div>
      </section>
      <footer className="brandFooter">
        <Logo />
        <span>Discover What You Love.</span>
      </footer>
    </div>
  );
}
