import {
  Component,
  lazy,
  Suspense,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  Link,
  NavLink,
  Navigate,
  Outlet,
  useNavigate,
  useLocation,
} from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig, motion } from "framer-motion";
import {
  House,
  Flame,
  Compass,
  Clapperboard,
  Library,
  History,
  ChartNoAxesCombined,
  SlidersHorizontal,
  FlaskConical,
  Settings,
  PanelLeft,
  Search,
  Sun,
  Moon,
  Upload,
  LogOut,
  Shield,
  Menu,
  X,
  Sparkles,
  ArrowRight,
  ChevronDown,
  User,
  CloudOff,
  Radio,
} from "lucide-react";
import {
  store,
  set,
  cache,
  restore,
  logout,
  useLive,
  fail,
  pref,
  useDelay,
  useData,
} from "./api";
import { Drawer, Logo, useT } from "./ui";
import "./style.css";
const Landing = lazy(() => import("./Landing"));
const Studio = lazy(() => import("./Studio"));
const Auth = lazy(() => import("./Auth")),
  Browse = lazy(() => import("./Browse")),
  Media = lazy(() => import("./Media")),
  Lab = lazy(() => import("./Lab")),
  Insights = lazy(() => import("./Insights")),
  Account = lazy(() => import("./Account"));
class Guard extends Component<{ children: ReactNode }> {
  state = { bad: false };
  static getDerivedStateFromError() {
    return { bad: true };
  }
  render() {
    return this.state.bad ? (
      <div className="empty">
        <Logo />
        This page could not load.
        <button onClick={() => location.reload()}>Try again</button>
      </div>
    ) : (
      this.props.children
    );
  }
}
const links = [
  ["home", "Home", "Home", House],
  ["trending", "Trending", "Trending", Flame],
  ["discover", "Discover", "Khojein", Compass],
  ["shorts", "Shorts", "Shorts", Clapperboard],
  ["playground", "AI Playground", "AI Playground", SlidersHorizontal],
  ["analytics", "Analytics", "Aankde", ChartNoAxesCombined],
  ["experiments", "Experiments", "Experiments", FlaskConical],
  ["creator", "Creator Studio", "Creator Studio", Sparkles],
  ["history", "History", "History", History],
  ["library", "Library", "Meri Library", Library],
  ["settings", "Settings", "Settings", Settings],
  ["admin", "Admin", "Admin", Shield],
] as const;
function SearchBox() {
  const [q, update] = useState(""),
    [focus, show] = useState(false),
    t = useT(),
    navigate = useNavigate(),
    loc = useLocation();
  const term = useDelay(q),
    qs = useData(
      "/search/suggestions?limit=5&q=" + encodeURIComponent(term),
      !!term.trim() && focus,
    ),
    recent = useData("/search/history?limit=5", focus && !q);
  useEffect(() => {
    update(
      loc.pathname === "/search"
        ? new URLSearchParams(loc.search).get("q") || ""
        : "",
    );
    show(false);
  }, [loc]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key === "k") {
        e.preventDefault();
        document.querySelector<HTMLInputElement>("#search")?.focus();
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  function go(v: string) {
    navigate("/search?q=" + encodeURIComponent(v.trim()));
    show(false);
    document.querySelector<HTMLInputElement>("#search")?.blur();
  }
  return (
    <form
      className="searchbox"
      onSubmit={(e) => {
        e.preventDefault();
        go(q);
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) show(false);
      }}
    >
      <Search />
      <input
        id="search"
        aria-label="Search"
        maxLength={150}
        value={q}
        onKeyDown={(e) => {
          if (e.key === "Escape") show(false);
        }}
        placeholder={t("Search videos…", "Videos ya ideas khojein…")}
        onFocus={() => show(true)}
        onChange={(e) => {
          update(e.target.value);
          show(true);
        }}
      />
      <button title="Search" aria-label="Submit search">
        {q ? <ArrowRight /> : <kbd>Ctrl K</kbd>}
      </button>
      {focus && (
        <div className="popup">
          <small>{q ? "Suggestions" : "Recent searches"}</small>
          {(q ? qs.data : recent.data)?.map((v: any) => (
            <button
              key={v.id}
              type="button"
              onClick={() => go(v.query || v.title)}
            >
              {v.query || v.title}
            </button>
          ))}
          <button type="submit">
            <Sparkles />
            Open AI search
          </button>
        </div>
      )}
    </form>
  );
}
function Trial() {
  const q = useData("/mode");
  return (
    <div className="trialInfo">
      Synthetic demo{" "}
      {q.data?.lite &&
        " · Lite mode replaces semantic embeddings with hashed text throughout"}{" "}
      <a href="/sample.mp4" target="_blank" rel="noreferrer">
        Sample clip
      </a>{" "}
      <button onClick={() => logout().catch(fail)}>Reset demo</button>
    </div>
  );
}
function Shell() {
  const t = useT(),
    loc = useLocation();
  const { user, menu, settings, online } = store();
  const [profile, show] = useState(false);
  useEffect(() => {
    window.scrollTo(0, 0);
    set({ menu: false });
    show(false);
  }, [loc]);
  if (!user)
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: loc.pathname + loc.search }}
      />
    );
  const nav = links
    .filter((a) => a[0] !== "admin" || user.role === "admin")
    .map(([url, en, hi, Icon]) => (
      <NavLink key={url} title={t(en, hi)} to={"/" + url}>
        <Icon />
        <span>{t(en, hi)}</span>
      </NavLink>
    ));
  const compact = settings.nav === "small";
  return (
    <div
      className={
        "shell " + (compact ? "compact " : "") + (menu ? "opened" : "")
      }
    >
      <header>
        <div className="brand">
          <button
            className="icon desktop"
            aria-label="Collapse navigation"
            onClick={() => pref("nav", compact ? "large" : "small")}
          >
            <PanelLeft />
          </button>
          <button
            className="icon mobile"
            aria-label="Open navigation"
            onClick={() => set({ menu: !menu })}
          >
            <Menu />
          </button>
          <Logo />
        </div>
        <SearchBox />
        <div className="topActions">
          <Link
            className="btn import"
            to="/library?import=1"
            title="Import video"
          >
            <Upload />
            <span>{t("Import", "Import")}</span>
          </Link>
          <button
            className="icon desktop"
            title="Toggle theme"
            aria-label="Toggle theme"
            onClick={() =>
              pref("theme", settings.theme === "light" ? "dark" : "light")
            }
          >
            {settings.theme === "light" ? <Moon /> : <Sun />}
          </button>
          <button
            className="identity"
            aria-label="Account"
            aria-expanded={profile}
            onClick={() => show(!profile)}
          >
            <span className="avatar">
              {user.name
                .split(" ")
                .map((n) => n[0])
                .join("")
                .slice(0, 2)
                .toUpperCase()}
            </span>
            <ChevronDown />
          </button>
          {profile && (
            <>
              <button
                className="mask"
                aria-label="Dismiss account"
                onClick={() => show(false)}
              />
              <div className="popup account">
                <b>{user.name}</b>
                <Link to="/profile">
                  <User />
                  Profile
                </Link>
                <Link to="/settings">
                  <Settings />
                  Settings
                </Link>
                <button onClick={() => logout().catch(fail)}>
                  <LogOut />
                  {t("Sign out", "Logout karein")}
                </button>
              </div>
            </>
          )}
        </div>
      </header>
      {menu && (
        <button
          className="mask"
          aria-label="Dismiss menu"
          onClick={() => set({ menu: false })}
        />
      )}
      <aside>
        <div className="mobile between">
          <Logo />
          <button className="icon" onClick={() => set({ menu: false })}>
            <X />
          </button>
        </div>
        {nav.slice(0, 4)}
        <hr />
        <label>AI STUDIO</label>
        {nav.slice(4, 8)}
        <hr />
        <label>PERSONAL</label>
        {nav.slice(8, 10)}
        <div className="spacer" />
        {nav.slice(10)}
        <div className="live" title={online ? "Live updates" : "REST fallback"}>
          {online ? <Radio /> : <CloudOff />}
          <span>{online ? "Live updates" : "REST fallback"}</span>
        </div>
      </aside>
      <main>
        <motion.div
          initial={{ opacity: 0.35, y: 3 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.18 }}
          key={loc.pathname}
        >
          {user.trial && <Trial />}
          <Outlet />
        </motion.div>
      </main>
      <nav>{[nav[0], nav[2], nav[3], nav[4], nav[9]]}</nav>
    </div>
  );
}
function App() {
  const showcase = useData("/mode").data?.showcase;
  const { user, settings, toast, drawer } = store();
  const [ready, loaded] = useState(false);
  useEffect(() => {
    restore()
      .catch(fail)
      .finally(() => loaded(true));
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = settings.theme || "dark";
  }, [settings.theme]);
  useLive();
  if (!ready)
    return (
      <div className="empty">
        <Logo />
        Connecting…
      </div>
    );
  return (
    <MotionConfig reducedMotion="user">
      <Guard>
        <Suspense
          fallback={
            <div className="empty">
              <Logo />
              Loading…
            </div>
          }
        >
          <Routes>
            {["login", "register"].map((k) => (
              <Route
                key={k}
                path={"/" + k}
                element={
                  user ? (
                    <Navigate replace to="/home" />
                  ) : showcase ? (
                    <Navigate to="/" replace />
                  ) : (
                    <Auth />
                  )
                }
              />
            ))}
            <Route
              path="/onboarding"
              element={user ? <Auth /> : <Navigate to="/login" />}
            />
            <Route
              path="/"
              element={user ? <Navigate to="/home" replace /> : <Landing />}
            />
            <Route element={<Shell />}>
              {[
                [
                  Browse,
                  "home",
                  "discover",
                  "trending",
                  "search",
                  "channel/:creatorId",
                ],
                [Media, "watch/:videoId", "shorts", "library", "history"],
                [Lab, "playground", "experiments"],
                [Insights, "analytics"],
                [Studio, "creator/*"],
                [Account, "profile", "settings"],
              ].map(([Page, ...paths]: any[]) =>
                paths.map((path) => (
                  <Route path={path} key={path} element={<Page />} />
                )),
              )}
              <Route
                path="/admin"
                element={
                  user?.role === "admin" ? (
                    <Insights />
                  ) : (
                    <Navigate to="/home" replace />
                  )
                }
              />
            </Route>
            <Route
              path="*"
              element={
                <div className="empty">
                  <Logo />
                  <h1>404 · Off the playlist</h1>
                  <Link className="primary btn" to="/home">
                    Back to home
                  </Link>
                </div>
              }
            />
          </Routes>
          {drawer && <Drawer v={drawer} />}
        </Suspense>
      </Guard>
      {toast && (
        <div role="status" className="toast">
          {toast}
        </div>
      )}
    </MotionConfig>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <QueryClientProvider client={cache}>
      <App />
    </QueryClientProvider>
  </BrowserRouter>,
);
