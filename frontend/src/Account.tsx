import { Link, useLocation } from "react-router-dom";
import {
  api,
  store,
  set,
  pref,
  notice,
  fail,
  logout,
  download,
  useData,
} from "./api";
import { Title, Avatar } from "./ui";
export default function Account() {
  const { user, settings } = store(),
    p = useLocation().pathname === "/profile",
    interests = useData("/users/me/preferences");
  if (!user) return null;
  return (
    <>
      <Title name={p ? "Your profile" : "Settings"}>
        <button onClick={() => logout().catch(fail)}>Sign out</button>
      </Title>
      <div className="columns">
        <section className="vertical">
          <form
            className="box stack"
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                const profile = await api(
                  "/users/me",
                  "PATCH",
                  Object.fromEntries(new FormData(e.currentTarget)),
                );
                set({ user: { ...user, ...profile } });
                notice("Profile saved");
              } catch (e) {
                fail(e);
              }
            }}
          >
            <div className="row">
              <Avatar name={user.name} />
              {user.trial ? "Temporary demo · 2 hours" : user.email}
            </div>
            <label>
              Display name
              <input
                name="name"
                defaultValue={user.name}
                maxLength={64}
                required
              />
            </label>
            <button>Save changes</button>
          </form>
          <div className="box stack">
            <h2>Preferences</h2>
            {Object.entries({
              theme: ["dark", "light"],
              lang: ["en", "hi"],
              model: [
                "optimized",
                "balanced",
                "semantic",
                "learned",
                "session",
                "behaviour",
                "rrf",
                "content",
                "collaborative",
              ],
            }).map(([k, list]) => (
              <label className="between" key={k}>
                {
                  (
                    {
                      theme: "Theme",
                      lang: "Interface",
                      model: "Home model",
                    } as any
                  )[k]
                }
                <select
                  value={settings[k] || list[0]}
                  onChange={(e) => pref(k, e.target.value)}
                >
                  {list.map((l) => (
                    <option key={l} value={l}>
                      {l === "hi" ? "Hinglish" : l === "en" ? "English" : l}
                    </option>
                  ))}
                </select>
              </label>
            ))}
            <label className="row">
              <input
                type="checkbox"
                checked={settings.auto === "1"}
                onChange={(e) => pref("auto", e.target.checked ? "1" : "0")}
              />
              Autoplay next local video
            </label>
            <p>
              {interests.data?.categories.join(", ") || "No declared interests"}
            </p>
            <Link className="btn" to="/onboarding">
              Choose interests
            </Link>
          </div>
        </section>
        <section className="vertical">
          <div className="box stack">
            <h2>Privacy & data</h2>
            <p>
              Only you can access imported videos. Playback is recorded
              separately from simulated activity.
            </p>
            <Link className="btn" to="/history">
              Manage histories
            </Link>
            <button
              onClick={() =>
                api("/users/me/export")
                  .then((data) => download("ganthgobhi-data.json", data))
                  .catch(fail)
              }
            >
              Export my data
            </button>
          </div>
          {!user.trial && (
            <>
              <form
                className="box stack"
                onSubmit={async (e) => {
                  e.preventDefault();
                  try {
                    await api(
                      "/auth/change-password",
                      "POST",
                      Object.fromEntries(new FormData(e.currentTarget)),
                    );
                    await logout();
                    notice("Password updated. Sign in again.");
                  } catch (e) {
                    fail(e);
                  }
                }}
              >
                <h2>Change password</h2>
                <input
                  aria-label="Current password"
                  type="password"
                  autoComplete="current-password"
                  name="current"
                  placeholder="Current password"
                  required
                />
                <input
                  aria-label="New password"
                  type="password"
                  name="new"
                  autoComplete="new-password"
                  minLength={12}
                  placeholder="New password · 12+ characters"
                  required
                />
                <button>Update password</button>
              </form>
              <form
                className="box stack"
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (
                    !confirm(
                      "Permanently delete this account, all interactions and all private media?",
                    )
                  )
                    return;
                  try {
                    await api("/users/me", "DELETE", {
                      password: new FormData(e.currentTarget).get("password"),
                      confirmation: "DELETE " + user.id,
                    });
                    await logout();
                  } catch (e) {
                    fail(e);
                  }
                }}
              >
                <h2>Delete account</h2>
                <input
                  aria-label="Confirmation password"
                  placeholder="Confirm password"
                  autoComplete="current-password"
                  type="password"
                  name="password"
                  required
                />
                <button className="error">Delete account permanently</button>
              </form>
            </>
          )}
        </section>
      </div>
    </>
  );
}
