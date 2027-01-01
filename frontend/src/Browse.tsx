import { useState, useEffect } from "react";
import { useInfiniteQuery } from "@tanstack/react-query";
import {
  useLocation,
  useParams,
  useSearchParams,
  Link,
} from "react-router-dom";
import {
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  ArrowDown,
  FolderOpen,
} from "lucide-react";
import {
  api,
  store,
  set,
  useData,
  type Feed,
  type Video,
  invalidate,
  fail,
  vid,
} from "./api";
import {
  Categories,
  Grid,
  Load,
  Title,
  Chips,
  Empty,
  Avatar,
  useT,
  act,
} from "./ui";
function Search() {
  const [params, change] = useSearchParams(),
    q = params.get("q") || "",
    term = encodeURIComponent(q);
  const [cat, filter] = useState("All"),
    [mode, choose] = useState("Semantic"),
    [scope, source] = useState("Catalogue");
  const local = scope === "Local",
    recent = useData("/search/history", !q);
  const kw = useData<Video[]>(
    local
      ? "/media/retrieve?method=content&q=" + term
      : "/search?limit=50&q=" + term,
    !!q && mode !== "Semantic",
  );
  const sem = useData<Video[]>(
    local
      ? "/media/retrieve?method=semantic&q=" + term
      : "/search/semantic?multilingual=true&limit=50&q=" + term,
    !!q && mode !== "Keyword",
  );
  return (
    <>
      <Title
        name={q ? "Results for “" + q + "”" : "Search"}
        sub="Search in English, Hindi or Hinglish"
      >
        <Chips values={["Catalogue", "Local"]} value={scope} select={source} />
      </Title>
      {q ? (
        <>
          <Chips
            value={mode}
            select={choose}
            values={["Semantic", "Keyword", "Compare"]}
          />
          <Categories value={cat} select={filter} />
          <div className={mode === "Compare" ? "split" : ""}>
            {[kw, sem].map(
              (query, i) =>
                (mode === "Compare" ||
                  mode === (i ? "Semantic" : "Keyword")) && (
                  <div key={i}>
                    <h3>{i ? "Semantic matches" : "Keyword matches"}</h3>
                    <Load q={query} />
                    {query.data && (
                      <Grid
                        items={query.data.filter(
                          (v) => cat === "All" || v.category === cat,
                        )}
                      />
                    )}
                  </div>
                ),
            )}
          </div>
        </>
      ) : (
        <>
          <div className="between">
            <h2>Recent searches</h2>
            <button
              onClick={async () => {
                if (confirm("Clear your search history?"))
                  try {
                    await api("/search/history", "DELETE");
                    invalidate(
                      "/search/history",
                      "/browser/library",
                      "/users/me/export",
                    );
                  } catch (e) {
                    fail(e);
                  }
              }}
            >
              <Trash2 />
              Clear
            </button>
          </div>
          <div className="vertical">
            {recent.data?.map((r: any) => (
              <button key={r.id} onClick={() => change({ q: r.query })}>
                {r.query}
              </button>
            ))}
          </div>
          {!recent.data?.length && (
            <Empty>Type in the search bar to get started.</Empty>
          )}
        </>
      )}
    </>
  );
}
function Channel() {
  const { creatorId } = useParams(),
    q = useData<Video[]>("/browser/channel/" + creatorId),
    lib = useData("/browser/library");
  const follow = lib.data?.creator_follows.some(
    (x: any) => x.creator_id === creatorId,
  );
  return (
    <>
      <Title name={"Creator " + creatorId} sub="Synthetic catalogue">
        <Avatar name={creatorId!} />
        {q.data?.[0] && (
          <button
            onClick={() =>
              act(q.data![0], follow ? "unfollow" : "follow").catch(fail)
            }
          >
            {follow ? "Unfollow" : "Follow"}
          </button>
        )}
      </Title>
      <Load q={q} />
      {q.data && <Grid items={q.data} />}
    </>
  );
}
export default function Browse() {
  const { pathname } = useLocation(),
    t = useT(),
    [cat, filter] = useState("All"),
    [params, setParams] = useSearchParams(),
    source = params.get("feed"),
    ranked = source === "playable",
    local = ranked || source === "library",
    [diversity, vary] = useState("0.35"),
    scope = (name: string) => {
      filter("All");
      setParams(name ? { feed: name } : {});
    },
    [model, modelSet] = useState(
      store.getState().settings.model || "optimized",
    );
  const update = store((s) => s.update),
    feed = ["/home", "/trending", "/discover"].includes(pathname);
  const k =
    pathname === "/trending"
      ? "trending"
      : pathname === "/discover"
        ? "discovery"
        : model;
  const q = useInfiniteQuery({
    queryKey: ["feed", k],
    initialPageParam: "",
    enabled: feed && !local,
    queryFn: ({ pageParam, signal }) =>
      api<Feed>(
        "/recommendations/feed?limit=12&model=" +
          k +
          (pageParam ? "&cursor=" + pageParam : ""),
        "GET",
        undefined,
        signal,
      ),
    getNextPageParam: (p) => p.next_cursor ?? undefined,
  });
  useEffect(() => {
    if (q.dataUpdatedAt) set({ update: false });
  }, [q.dataUpdatedAt]);
  const media = useData<Video[]>(
    ranked ? "/media/recommendations?diversity=" + diversity : "/media",
    local && feed,
  );
  if (pathname === "/search") return <Search />;
  if (pathname.startsWith("/channel")) return <Channel />;
  const title =
    pathname === "/home"
      ? t("For you", "Aapke liye")
      : pathname === "/discover"
        ? t("Discover", "Khojein")
        : "Trending";
  const items =
    (local
      ? media.data?.filter((v) => !v.hidden)
      : q.data?.pages.flatMap((p) => p.items)) || [];
  const all = items.filter((v) => cat === "All" || cat === v.category);
  return (
    <>
      <div className="feedHeader">
        <h1>
          {ranked ? "Picked for you" : local ? "Local videos" : title}{" "}
          {!local && <Sparkles />}
        </h1>
        <div className="row">
          {pathname === "/home" && !local && (
            <select
              aria-label="Ranking model"
              value={model}
              onChange={(e) => modelSet(e.target.value)}
            >
              {Object.entries({
                optimized: "Optimized hybrid",
                rrf: "Rank fusion",
                balanced: "Balanced",
                learned: "LightGBM",
                behaviour: "Behavioural",
                semantic: "Semantic",
                session: "Session focused",
                content: "Content",
                collaborative: "Collaborative",
              }).map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          )}
          <button
            className={"icon btn " + (update ? "accent" : "")}
            title="Refresh recommendations"
            aria-label="Refresh recommendations"
            onClick={() => {
              set({ update: false });
              if (local) media.refetch();
              else q.refetch();
            }}
          >
            <RefreshCw
              className={(local ? media : q).isFetching ? "spin" : ""}
            />
          </button>
        </div>
      </div>
      <div className="modeStrip">
        <button aria-pressed={!local} onClick={() => scope("")}>
          <Sparkles />
          Synthetic Simulator
        </button>
        <button
          aria-pressed={local && !ranked}
          onClick={() => scope("library")}
        >
          <FolderOpen />
          Personal Video Library
        </button>
        <button aria-pressed={ranked} onClick={() => scope("playable")}>
          <Sparkles /> Personalized Playable Feed
        </button>
        <span className="spacer" />
        <small>{local ? "Private media" : "Synthetic catalogue"}</small>
      </div>
      {ranked && (
        <div className="privateOptions">
          <small>Only your videos · Based on your interests and playback</small>
          <label>
            Diversity{" "}
            <select value={diversity} onChange={(e) => vary(e.target.value)}>
              <option value="0">Focused</option>
              <option value="0.35">Balanced</option>
              <option value="1">Explore</option>
            </select>
          </label>
        </div>
      )}
      <Categories value={cat} select={filter} />
      <Load q={local ? media : q} />
      {update && !local && (
        <button
          className="refresh"
          onClick={() => {
            q.refetch();
            set({ update: false });
          }}
        >
          New signals · Refresh feed
        </button>
      )}
      {(local ? media.data : q.data) && <Grid items={all} />}
      {local && media.data && !items.length && (
        <Link className="btn primary" to="/library?import=1">
          Import a video
        </Link>
      )}
      {!local && q.hasNextPage && (
        <button
          className="center"
          disabled={q.isFetching}
          onClick={() => q.fetchNextPage()}
        >
          {q.isFetching ? "Loading…" : "Load more"}
          <ArrowDown />
        </button>
      )}
      {!local && cat !== "All" && !all.length && !q.hasNextPage && (
        <Link to={"/search?q=" + encodeURIComponent(cat)} className="btn">
          Search the catalogue
        </Link>
      )}
    </>
  );
}
