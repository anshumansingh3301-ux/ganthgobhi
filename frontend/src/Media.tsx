import { Timeline } from "./playback";
import { useEffect, useRef, useState } from "react";
import {
  Link,
  useLocation,
  useNavigate,
  useParams,
  useSearchParams,
} from "react-router-dom";
import {
  Upload,
  Trash2,
  ArrowDown,
  ArrowUp,
  VideoIcon,
  FolderOpen,
  Pause,
  Play,
  Volume2,
  VolumeX,
} from "lucide-react";
import {
  store,
  pref,
  api,
  base,
  useData,
  notice,
  fail,
  invalidate,
  clock,
  vid,
  type Video,
} from "./api";
import {
  Actions,
  act,
  Avatar,
  Chips,
  Empty,
  Grid,
  Load,
  Modal,
  Poster,
  Title,
  useT,
} from "./ui";

function Importer({ close }: { close: () => void }) {
  const cats = useData("/categories"),
    user = store((s) => s.user),
    [busy, setBusy] = useState(false),
    [error, err] = useState("");
  return (
    <Modal label="Import a local video" close={close}>
      {user?.trial ? (
        <p>Sign out and create a personal account to keep private videos.</p>
      ) : (
        <form
          className="stack"
          onSubmit={async (e) => {
            e.preventDefault();
            const data = Object.fromEntries(new FormData(e.currentTarget)),
              file = data.file as File;
            if (
              !["video/mp4", "video/webm"].includes(file.type) ||
              file.size > 256 * 1024 ** 2
            ) {
              err("Choose MP4 or WebM up to 256 MiB.");
              return;
            }
            delete data.file;
            setBusy(true);
            try {
              await api(
                "/media/import",
                "POST",
                Object.assign(file, { info: data }),
              );
              invalidate("/media");
              notice("Video added to your private library");
              close();
            } catch (e) {
              err(String(e));
            } finally {
              setBusy(false);
            }
          }}
        >
          <p>Private to your account · MP4 or WebM · Up to 256 MiB</p>
          <label>
            Video file
            <input
              name="file"
              type="file"
              accept="video/mp4,video/webm"
              required
            />
          </label>
          <label>
            Title
            <input name="title" required maxLength={140} />
          </label>
          <label>
            Creator
            <input name="creator_id" maxLength={80} placeholder="You" />
          </label>
          <label>
            Category
            <select name="category" required>
              {cats.data?.map((c: any) => (
                <option key={c.id}>{c.name}</option>
              ))}
            </select>
          </label>
          <label>
            Description
            <textarea name="description" maxLength={800} />
          </label>
          <label>
            Tags
            <input name="tags" maxLength={180} placeholder="science, travel" />
          </label>
          {error && <p className="error">{error}</p>}
          <button className="primary" disabled={busy}>
            <Upload />
            {busy ? "Reading video…" : "Import video"}
          </button>
        </form>
      )}
    </Modal>
  );
}
export function Player({
  v,
  active = true,
  short = false,
  next,
}: {
  v: Video;
  active?: boolean;
  short?: boolean;
  next?: () => void;
}) {
  const ref = useRef<HTMLVideoElement>(null),
    auto = store((s) => s.settings.auto === "1"),
    [muted, mute] = useState(short),
    [paused, pause] = useState(true);
  const id = vid(v);
  const latest = useRef({ next, auto, active });
  latest.current = { next, auto, active };
  useEffect(() => {
    const el = ref.current!;
    let queue = Promise.resolve();
    const timeline = new Timeline((sample) => {
      const payload = { ...sample, event_id: crypto.randomUUID() };
      queue = queue
        .then(async () => {
          await api("/media/" + id + "/event", "POST", payload);
          invalidate("/media/history", "/media", "/media/" + id + "/metrics");
        })
        .catch(fail);
    });
    function on(event: Event) {
      switch (event.type) {
        case "loadedmetadata":
          if (v.position && v.position < el.duration - 0.5 && !short) {
            timeline.restore();
            el.currentTime = v.position;
          }
          break;
        case "play":
          if (!latest.current.active) {
            el.pause();
            return;
          }
          document.querySelectorAll("video").forEach((other) => {
            if (other !== el) other.pause();
          });
          pause(false);
          break;
        case "pause":
          pause(true);
          break;
        case "ended":
          if (latest.current.auto) latest.current.next?.();
          break;
        case "volumechange":
          mute(el.muted);
          break;
      }
      timeline.handle(event.type, el);
    }
    const events = [
      "ratechange",
      "waiting",
      "loadedmetadata",
      "play",
      "playing",
      "pause",
      "seeking",
      "seeked",
      "ended",
      "timeupdate",
      "volumechange",
    ];
    events.forEach((k) => el.addEventListener(k, on));
    function visibility() {
      if (document.hidden) el.pause();
    }
    document.addEventListener("visibilitychange", visibility);
    return () => {
      events.forEach((k) => el.removeEventListener(k, on));
      if (!el.paused) {
        timeline.handle("pause", el);
        el.pause();
      }
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [id]);
  useEffect(() => {
    const el = ref.current!;
    if (!active) el.pause();
    else if (short || auto) el.play().catch(() => pause(true));
  }, [active, short, id]);
  function toggle() {
    const el = ref.current!;
    if (el.paused) el.play().catch(fail);
    else el.pause();
  }
  return (
    <div
      className="player"
      onKeyDown={(e) => {
        if (e.target !== ref.current) return;
        const el = ref.current!;
        if (e.key === " " || e.key === "k") {
          e.preventDefault();
          toggle();
        }
        if (e.key === "m") el.muted = !el.muted;
        if (e.key === "f") el.requestFullscreen().catch(fail);
        if (e.key === "j" || e.key === "l")
          el.currentTime += e.key === "j" ? -5 : 5;
      }}
    >
      <video
        ref={ref}
        aria-label={v.title}
        tabIndex={0}
        controls
        playsInline
        muted={muted}
        poster={base + "/media/" + id + "/poster"}
        preload={short ? "none" : "metadata"}
        src={base + "/media/" + id + "/file"}
        onError={() => notice("Playback failed. Check codec or sign in again.")}
      />
      <div className="row wrap">
        <button onClick={toggle} aria-label={paused ? "Play" : "Pause"}>
          {paused ? <Play /> : <Pause />}
        </button>
        <button
          aria-label={muted ? "Unmute" : "Mute"}
          onClick={() => (ref.current!.muted = !muted)}
        >
          {muted ? <VolumeX /> : <Volume2 />}
        </button>
        <select
          aria-label="Playback speed"
          onChange={(e) => (ref.current!.playbackRate = Number(e.target.value))}
          defaultValue="1"
        >
          {[0.5, 0.75, 1, 1.25, 1.5, 2].map((n) => (
            <option key={n} value={n}>
              {n}×
            </option>
          ))}
        </select>
        <label className="row">
          <input
            type="checkbox"
            checked={auto}
            onChange={() => pref("auto", auto ? "0" : "1")}
          />
          Autoplay next
        </label>
      </div>
    </div>
  );
}
function Sim({ v }: { v: Video }) {
  return (
    <>
      <div className="simulation">
        <Poster v={v} />
        <span>SIMULATOR · NO PLAYABLE MEDIA</span>
      </div>
      <div className="row wrap">
        <button
          onClick={() =>
            act(v, "progress", Math.floor((v.duration || 1) * 0.5)).catch(fail)
          }
        >
          Simulate 50% watch
        </button>
        <button onClick={() => act(v, "completion", v.duration).catch(fail)}>
          Simulate completion
        </button>
        <button onClick={() => act(v, "skip").catch(fail)}>
          Simulate skip
        </button>
      </div>
    </>
  );
}
function Watch() {
  const { videoId: id } = useParams(),
    local = !/^V\d+$/.test(id!),
    loc = useLocation(),
    nav = useNavigate();
  const q = useData("/videos/" + id, !local),
    library = useData<Video[]>("/media", local),
    found = library.data?.find((v) => vid(v) === id);
  const v: Video | undefined = local
    ? found
    : q.data && { ...q.data, ...loc.state?.v, video_id: id };
  const similar = useData<Video[]>(
    local
      ? "/media/recommendations?limit=8&similar=" + id
      : "/videos/" + id + "/similar?limit=8",
    !!v,
  );
  const metrics = useData("/media/" + id + "/metrics", local);
  const next = local ? similar.data?.[0] : undefined;
  if (!v)
    return local && library.data ? (
      <Empty>Private video unavailable</Empty>
    ) : (
      <Load q={local ? library : q} />
    );
  return (
    <div className="watch">
      <section className="vertical">
        {local ? (
          <Player
            key={id}
            v={v}
            next={next ? () => nav("/watch/" + vid(next)) : undefined}
          />
        ) : (
          <Sim v={v} />
        )}
        <h1>{v.title}</h1>
        <div className="row">
          <Avatar name={v.creator_id!} />
          {local ? (
            v.creator_id + " · Private video"
          ) : (
            <Link to={"/channel/" + v.creator_id}>Creator {v.creator_id}</Link>
          )}{" "}
          · {v.category}
        </div>
        {local && metrics.data && (
          <p className="meta" data-testid="coverage">
            {metrics.data.estimated ? "Estimated " : ""}
            {metrics.data.completion_percentage.toFixed(2)}% watched ·{" "}
            {metrics.data.elapsed_seconds.toFixed(1)} s elapsed ·{" "}
            {metrics.data.content_seconds.toFixed(1)} s played ·{" "}
            {metrics.data.unique_seconds.toFixed(1)} s unique ·{" "}
            {metrics.data.skipped_seconds.toFixed(1)} s skipped ·{" "}
            {metrics.data.replay_count}{" "}
            {metrics.data.replay_count === 1 ? "replay" : "replays"}
          </p>
        )}
        <Actions v={v} />
        {local && (
          <div className="row">
            <button
              onClick={async () => {
                try {
                  const el = document.querySelector(
                    ".watch video",
                  ) as HTMLVideoElement;
                  el.pause();
                  await api("/media/" + id + "/event", "POST", {
                    kind: "skip",
                    rate: el.playbackRate,
                    position: el.currentTime,
                  });
                  invalidate(
                    "/media",
                    "/media/history",
                    "/media/" + id + "/metrics",
                  );
                  nav("/home?feed=playable");
                } catch (e) {
                  fail(e);
                }
              }}
            >
              Skip video
            </button>
            <Link to="/home?feed=playable">Refresh my feed</Link>
          </div>
        )}
        <p>{v.description}</p>
        <small>{v.tags}</small>
      </section>
      <div>
        <h2>Similar videos</h2>
        <Load q={similar} />
        {similar.data && (
          <Grid items={similar.data.filter((a) => vid(a) !== id)} />
        )}
      </div>
    </div>
  );
}
function Shorts() {
  const q = useData<Video[]>("/media"),
    sim = useData("/recommendations/discover"),
    [mode, choose] = useState(""),
    [active, activate] = useState(0),
    view = useRef<HTMLDivElement>(null);
  const parts = q.data?.filter((v) => !v.hidden) || [],
    local = mode ? mode === "Local playback" : !!parts.length;
  const items: Video[] = local ? parts : sim.data?.items || [];
  function go(i: number) {
    view.current?.children[i]?.scrollIntoView({ block: "nearest" });
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (
        e.target instanceof HTMLSelectElement ||
        document.querySelector("dialog[open]")
      )
        return;
      if (["ArrowDown", "ArrowUp"].includes(e.key)) {
        e.preventDefault();
        go(active + (e.key === "ArrowDown" ? 1 : -1));
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [active]);
  return (
    <div className="shorts">
      <div className="between">
        <h1>Shorts</h1>
        <div className="row">
          <button
            aria-label="Previous"
            disabled={!active}
            onClick={() => go(active - 1)}
          >
            <ArrowUp />
          </button>
          <button
            aria-label="Next"
            disabled={active >= items.length - 1}
            onClick={() => go(active + 1)}
          >
            <ArrowDown />
          </button>
        </div>
      </div>
      <Chips
        values={["Local playback", "Simulator"]}
        value={local ? "Local playback" : "Simulator"}
        select={(v) => {
          choose(v);
          activate(0);
          view.current?.scrollTo(0, 0);
        }}
      />
      {!(local ? q.data : sim.data) ? (
        <Load q={local ? q : sim} />
      ) : !items.length ? (
        <Empty>Import a playable video in your library.</Empty>
      ) : (
        <div
          className="snaps"
          ref={view}
          onScroll={(e) =>
            activate(
              Math.round(
                e.currentTarget.scrollTop / e.currentTarget.clientHeight,
              ),
            )
          }
        >
          {items.map((v, i) => (
            <section key={vid(v)}>
              {local ? (
                <Player
                  v={v}
                  short
                  active={active === i}
                  next={() => go(i + 1)}
                />
              ) : (
                <Sim v={v} />
              )}
              <h3>{v.title}</h3>
              <small>
                {local ? "Your video" : "Creator " + v.creator_id} ·{" "}
                {v.category}
              </small>
              <Actions v={v} />
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
function Library({ history }: { history: boolean }) {
  const [params, setParams] = useSearchParams(),
    t = useT();
  const [tab, pick] = useState(history ? "Recently watched" : "Imports"),
    [term, query] = useState(""),
    [count, more] = useState(12);
  const q = useData("/browser/library"),
    media = useData<Video[]>("/media"),
    log = useData<any[]>("/media/history", history);
  const d = q.data,
    files = media.data || [];
  const localIds = [
    ...new Set(
      log.data
        ?.filter((x) =>
          ["play", "progress", "ended", "pause"].includes(x.data.kind),
        )
        .map((x) => x.media_id),
    ),
  ];
  const watched = localIds
    .map((id) => files.find((v) => vid(v) === id))
    .filter(Boolean) as Video[];
  function group(k: string, kind = "") {
    return (d?.[k] || [])
      .filter((x: any) => !kind || x.kind === kind)
      .map((x: any) => d.videos.find((v: Video) => vid(v) === x.video_id))
      .filter(Boolean);
  }
  const data: Video[] =
    tab === "Imports"
      ? files
      : tab === "Recently watched"
        ? watched
        : tab === "Continue watching"
          ? watched.filter((a) => a.position && a.position < a.duration! - 0.5)
          : tab === "Simulated"
            ? group("watch_history")
            : tab === "Liked"
              ? [
                  ...files.filter((v) => v.vote === "like"),
                  ...group("votes", "like"),
                ]
              : [...files.filter((v) => v.saved), ...group("saved_videos")];
  const filter = (x: string) => x.toLowerCase().includes(term.toLowerCase());
  const filtered = data.filter((v) => filter(v.title + " " + v.category));
  return (
    <>
      <Title
        name={history ? t("History", "History") : t("Library", "Meri Library")}
        sub={
          history
            ? "Playback and simulated activity stay separate."
            : "Your private media and saved discoveries."
        }
      >
        {!history && (
          <button
            className="primary"
            onClick={() => setParams({ import: "1" })}
          >
            <Upload />
            Import video
          </button>
        )}
      </Title>
      <Chips
        values={
          history
            ? ["Recently watched", "Continue watching", "Simulated", "Searches"]
            : ["Imports", "Saved", "Liked", "Following"]
        }
        value={tab}
        select={(s) => {
          pick(s);
          more(12);
        }}
      />
      <div className="row tools">
        <input
          placeholder="Filter by name or category"
          value={term}
          onChange={(e) => query(e.target.value)}
        />
        {history && (
          <button
            aria-label="Clear history"
            onClick={async () => {
              if (
                !confirm(
                  "Clear " +
                    (tab === "Simulated"
                      ? "simulated watch"
                      : tab === "Searches"
                        ? "search"
                        : "all local playback") +
                    " history?",
                )
              )
                return;
              try {
                await api(
                  tab === "Searches"
                    ? "/search/history"
                    : tab === "Simulated"
                      ? "/browser/history"
                      : "/media/history",
                  "DELETE",
                );
                invalidate(
                  "/browser/library",
                  "/media/history",
                  "/media",
                  "/users/me/export",
                  "/search/history",
                );
                notice("History cleared");
              } catch (e) {
                fail(e);
              }
            }}
          >
            <Trash2 />
            Clear
          </button>
        )}
      </div>
      <Load q={q} />
      <Load q={media} />
      {tab === "Following" || tab === "Searches" ? (
        <div className="vertical">
          {(
            d?.[tab === "Following" ? "creator_follows" : "search_history"] ||
            []
          )
            .filter((a: any) => filter(a.creator_id || a.query))
            .slice(0, count)
            .map((a: any) => (
              <Link
                key={a.id}
                className="btn"
                to={
                  a.creator_id
                    ? "/channel/" + a.creator_id
                    : "/search?q=" + encodeURIComponent(a.query)
                }
              >
                {a.creator_id ? "Creator " + a.creator_id : a.query}
              </Link>
            ))}
          {!d?.[tab === "Following" ? "creator_follows" : "search_history"]
            .length && <Empty>Nothing here yet.</Empty>}
        </div>
      ) : (
        <Grid items={filtered.slice(0, count)} />
      )}
      {(tab === "Following"
        ? d?.creator_follows.length
        : tab === "Searches"
          ? d?.search_history.length
          : filtered.length) > count && (
        <button className="center" onClick={() => more(count + 12)}>
          Load more
        </button>
      )}
      {params.has("import") && (
        <Importer
          close={() => {
            pick("Imports");
            setParams({});
          }}
        />
      )}
    </>
  );
}
export default function Media() {
  const p = useLocation().pathname;
  return p === "/shorts" ? (
    <Shorts />
  ) : p.startsWith("/watch/") ? (
    <Watch />
  ) : (
    <Library key={p} history={p === "/history"} />
  );
}
