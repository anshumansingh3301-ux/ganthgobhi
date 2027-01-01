import { Link, useNavigate } from "react-router-dom";
import { memo, useEffect, useRef, useState, type ReactNode } from "react";
import {
  Bookmark,
  ThumbsUp,
  ThumbsDown,
  EllipsisVertical,
  Sparkles,
  X,
  EyeOff,
  Share2,
  RotateCw,
  Clapperboard,
  ChevronRight,
  Check,
  UserPlus,
  Trash,
} from "lucide-react";
import {
  store,
  set,
  api,
  base,
  clock,
  useData,
  invalidate,
  notice,
  fail,
  vid,
  type Video,
} from "./api";
export function Logo() {
  return (
    <Link className="logo" aria-label="GanthGobhi" to="/home">
      <img src="/mark.svg" alt="" />
      <span>
        Ganth<strong>Gobhi</strong>
      </span>
    </Link>
  );
}
export function useT() {
  const lang = store((s) => s.settings.lang);
  return (a: string, b: string) => (lang === "hi" ? b : a);
}
export function Title({
  name,
  sub,
  children,
}: {
  name: string;
  sub?: string;
  children?: ReactNode;
}) {
  return (
    <div className="title">
      <div>
        <h1>{name}</h1>
        {sub && <p>{sub}</p>}
      </div>
      <div className="row wrap">{children}</div>
    </div>
  );
}
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty">
      <Clapperboard />
      {children}
    </div>
  );
}
export function Load({ q }: { q: any }) {
  return q.isError ? (
    <div className="empty" role="alert">
      {q.error.message}
      <button onClick={() => q.refetch()}>
        <RotateCw /> Retry
      </button>
    </div>
  ) : q.isPending ? (
    <>
      <p className="hint" role="status">
        Preparing your feed · First model load can take a few seconds
      </p>
      <div className="grid8">
        {Array.from({ length: 6 }, (_, i) => (
          <div className="skeleton" key={i} />
        ))}
      </div>
    </>
  ) : null;
}
export function Modal({
  children,
  close,
  label,
}: {
  children: ReactNode;
  close: () => void;
  label: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      aria-label={label}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="modal">
        <div className="between">
          <h2>{label}</h2>
          <button className="icon" aria-label="Close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
export const tiles: Record<string, number[]> = {
  Gaming: [0, 1, 2, 3],
  Technology: [4, 5, 3, 0],
  Science: [6, 7, 4],
  Travel: [8, 9, 11, 15],
  "Daily Vlogs": [10, 11, 9, 8],
  Education: [12, 13, 5],
  Finance: [14, 15, 13],
  Comedy: [17, 16],
  Entertainment: [16, 17, 1],
  Fitness: [18, 19, 9],
};
export function Art({ tile, extra = "" }: { tile: number; extra?: string }) {
  return (
    <span
      aria-hidden
      className={"art " + extra}
      style={{
        backgroundPosition:
          ((tile % 4) * 100) / 3 + "% " + Math.floor(tile / 4) * 25 + "%",
      }}
    />
  );
}
export function Poster({ v, tile }: { v: Video; tile?: number }) {
  const a = tiles[v.category] || [0];
  return (
    <div className="poster">
      {v.playable ? (
        <img
          loading="lazy"
          src={base + "/media/" + vid(v) + "/poster"}
          alt=""
        />
      ) : (
        <Art
          tile={
            tile ??
            (v as any).tile ??
            a[Number(vid(v)?.slice(1)) % a.length] ??
            0
          }
        />
      )}
      {!!v.duration && <span className="duration">{clock(v.duration)}</span>}
      {!!v.position && (
        <div
          className="progress"
          style={{
            width: Math.min(100, (100 * v.position) / (v.duration || 1)) + "%",
          }}
        />
      )}
    </div>
  );
}
export function Avatar({ name }: { name: string }) {
  const n = Number(name?.slice(1)) || 12;
  return (
    <span
      className="avatar"
      style={{
        background:
          "linear-gradient(135deg, hsl(" +
          n * 37 +
          " 70% 64%),hsl(" +
          (n * 37 + 64) +
          " 55% 35%))",
      }}
    >
      {name?.slice(-2)}
    </span>
  );
}
export function Bars({ v }: { v: Video }) {
  const entries = Object.entries(v.contributions || {})
    .filter(([, n]) => n !== 0)
    .sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  const max = Math.max(...entries.map(([, n]) => Math.abs(n)));
  return (
    <>
      {entries.map(([k, n]) => (
        <div className="bar" key={k}>
          <div className="between">
            <span>{k.replaceAll("_", " ")}</span>
            <strong>{n.toFixed(4)}</strong>
          </div>
          <i
            style={{
              width: (Math.abs(n) / max) * 100 + "%",
              background: n < 0 ? "#fb858f" : undefined,
            }}
          />
        </div>
      ))}
    </>
  );
}
export function Drawer({ v }: { v: Video }) {
  const interests = useData("/users/me/interests"),
    exp = useData(
      "/recommendations/" + vid(v) + "/explain",
      !v.playable && !v.reason,
    );
  const item = exp.data || v;
  const interest = v.playable
    ? undefined
    : interests.data?.dynamic?.[v.category];
  return (
    <Modal label="Why this recommendation?" close={() => set({ drawer: null })}>
      <Poster v={v} />
      <h3>{v.title}</h3>
      <div className="row accent">
        <Sparkles />
        {item.reason || "No current ranking evidence for this video."}
      </div>
      {item.ranking_score != null && (
        <p>
          Ranking score <b>{item.ranking_score.toFixed(4)}</b> · Higher scores
          move videos up the list. This is not a probability.
        </p>
      )}
      {interest !== undefined && (
        <p>
          Your current {v.category} interest weight is {interest.toFixed(3)}.
        </p>
      )}
      <Bars v={item} />
      <small>
        {v.playable
          ? "Only your library is used. TF-IDF compares words and semantic similarity compares meaning. Watching or skipping a video can move it down. Diversity spreads out categories and creators."
          : "Content compares words. Semantic similarity compares meaning. Item, user and ALS draw on viewing patterns. Reranking shows the final adjustment. Only recorded signals appear here."}
      </small>
    </Modal>
  );
}
export async function act(v: Video, kind: string, seconds = 0) {
  if (kind === "share") {
    const url = location.origin + "/watch/" + vid(v);
    if (v.playable) {
      notice("Private files are only available to your account");
      return;
    }
    if (navigator.share) await navigator.share({ title: v.title, url });
    else await navigator.clipboard.writeText(url);
  }
  if (v.playable) await api("/media/" + vid(v) + "/event", "POST", { kind });
  else
    await api("/events", "POST", {
      kind,
      video_id: vid(v),
      seconds,
      event_id: crypto.randomUUID(),
    });
  invalidate(
    "/browser/library",
    "/media",
    "/media/history",
    "/users/me/export",
    "/users/me/interests",
  );
  notice(
    (
      {
        like: "Liked",
        dislike: "Disliked",
        share: "Shared",
        not_interested: "Feedback recorded",
        completion: "Simulated watch recorded",
        progress: "Simulated watch recorded",
        save: "Library updated",
        hide: "Hidden",
        show: "Restored",
      } as Record<string, string>
    )[kind] || "Feedback saved",
  );
}
export function Actions({
  v,
  compact = false,
}: {
  v: Video;
  compact?: boolean;
}) {
  const [more, open] = useState(false),
    library = useData("/browser/library", !v.playable),
    nav = useNavigate(),
    t = useT();
  const liked = v.playable
    ? v.vote
    : library.data?.votes.find((i: any) => i.video_id === vid(v))?.kind;
  const saved = v.playable
    ? v.saved
    : library.data?.saved_videos.some((i: any) => i.video_id === vid(v));
  const followed = library.data?.creator_follows.some(
    (i: any) => i.creator_id === v.creator_id,
  );
  function on(kind: string) {
    open(false);
    act(v, kind).catch(fail);
  }
  const why = () => {
    open(false);
    set({ drawer: v });
  };
  const common = (
    <>
      <button
        className={liked === "like" ? "on" : ""}
        onClick={() => on("like")}
      >
        <ThumbsUp />
        {t("Like", "Pasand")}
      </button>
      <button
        className={liked === "dislike" ? "on" : ""}
        onClick={() => on("dislike")}
      >
        <ThumbsDown />
        Dislike
      </button>
      <button className={saved ? "on" : ""} onClick={() => on("save")}>
        <Bookmark />
        {saved ? "Saved" : t("Save", "Save karein")}
      </button>
      <button
        onClick={() =>
          on(v.playable ? (v.hidden ? "show" : "hide") : "not_interested")
        }
      >
        <EyeOff />
        {v.hidden ? "Unhide" : "Not interested"}
      </button>
      {!v.playable && (
        <>
          <button onClick={() => on("share")}>
            <Share2 />
            Share
          </button>
          <button onClick={() => on(followed ? "unfollow" : "follow")}>
            <UserPlus />
            {followed ? "Unfollow" : "Follow"} {v.creator_id}
          </button>
        </>
      )}
      {(v.reason || !v.playable) && (
        <button onClick={why}>
          <Sparkles />
          Why recommended?
        </button>
      )}
      {v.playable && (
        <button
          onClick={async () => {
            if (
              confirm(
                "Delete this private video and all its activity permanently?",
              )
            )
              try {
                await api("/media/" + vid(v), "DELETE");
                invalidate("/media", "/media/history");
                nav("/library");
              } catch (e) {
                fail(e);
              }
          }}
        >
          <Trash />
          Delete media
        </button>
      )}
    </>
  );
  return compact ? (
    <>
      <button
        className="icon more"
        aria-label="Video actions"
        onClick={() => open(true)}
      >
        <EllipsisVertical />
      </button>
      {more && (
        <Modal label="Video actions" close={() => open(false)}>
          <h3>{v.title}</h3>
          <div className="vertical">{common}</div>
        </Modal>
      )}
    </>
  ) : (
    <div className="row wrap actions">{common}</div>
  );
}
export const Card = memo(function Card({
  v,
  tile,
}: {
  v: Video;
  tile?: number;
}) {
  const path = "/watch/" + vid(v);
  return (
    <article className="card">
      <Link to={path} state={{ v: { ...v, tile } }} aria-label={v.title}>
        <Poster v={v} tile={tile} />
      </Link>
      {v.reason && (
        <button
          className="why"
          title="Why recommended?"
          aria-label="Why recommended?"
          onClick={() => set({ drawer: { ...v, tile } as Video })}
        >
          <Sparkles />
        </button>
      )}
      <div className="cardInfo">
        <Avatar name={v.creator_id || "AI"} />
        <div>
          <Link className="cardTitle" to={path} state={{ v: { ...v, tile } }}>
            {v.title}
          </Link>
          <div className="meta">
            {v.playable ? (
              v.creator_id === "You" ? (
                "Your library"
              ) : (
                v.creator_id
              )
            ) : (
              <Link to={"/channel/" + v.creator_id}>
                Creator {v.creator_id}
              </Link>
            )}{" "}
            <span>·</span> {v.category}
          </div>
        </div>
        <Actions v={v} compact />
      </div>
    </article>
  );
});
export function Grid({ items }: { items: Video[] }) {
  const counts: Record<string, number> = {};
  const seen = new Set<string>();
  return items.length ? (
    <div className="grid8">
      {items.map((v) => {
        const k = vid(v);
        if (seen.has(k)) return null;
        seen.add(k);
        const list = tiles[v.category] || [1];
        const i = counts[v.category] || 0;
        counts[v.category] = i + 1;
        return <Card key={k} v={v} tile={list[i % list.length]} />;
      })}
    </div>
  ) : (
    <Empty>No matching videos here yet.</Empty>
  );
}
export function Chips({
  values,
  value,
  select,
}: {
  values: string[];
  value: string;
  select: (k: string) => void;
}) {
  const ref = useRef<HTMLDivElement>(null),
    [overflow, more] = useState(false);
  useEffect(() => {
    const el = ref.current!;
    function measure() {
      more(el.scrollWidth > el.clientWidth + 2);
    }
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [values.length]);
  return (
    <div className="chips">
      <div ref={ref}>
        {values.map((k) => (
          <button
            aria-pressed={k === value}
            key={k}
            onClick={(e) => {
              select(k);
              e.currentTarget.scrollIntoView({
                block: "nearest",
                inline: "nearest",
              });
            }}
          >
            {k === value && k !== "All" && <Check />}
            {k}
          </button>
        ))}
      </div>
      {overflow && values.length > 6 && (
        <button
          aria-label="More categories"
          className="icon"
          onClick={() =>
            ref.current!.scrollBy({ left: 250, behavior: "smooth" })
          }
        >
          <ChevronRight />
        </button>
      )}
    </div>
  );
}
export function Categories({
  value,
  select,
}: {
  value: string;
  select: (k: string) => void;
}) {
  const q = useData("/categories");
  return (
    <Chips
      values={["All", ...(q.data || []).map((c: any) => c.name)]}
      value={value}
      select={select}
    />
  );
}
