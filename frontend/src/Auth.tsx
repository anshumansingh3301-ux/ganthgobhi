import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Eye,
  EyeOff,
  Sparkles,
  Check,
  Play,
  LoaderCircle,
} from "lucide-react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { api, login, useData, invalidate } from "./api";
import { Logo, Art, tiles, Load } from "./ui";
function Onboard() {
  const cats = useData("/categories"),
    [selected, change] = useState<string[]>([]),
    nav = useNavigate(),
    [error, err] = useState("");
  return (
    <div className="onboard">
      <Logo />
      <h1>What are you into?</h1>
      <p>Pick a few interests to shape your first recommendations.</p>
      <Load q={cats} />
      <div className="catGrid">
        {cats.data?.map((c: any) => (
          <button
            key={c.id}
            aria-pressed={selected.includes(c.id)}
            onClick={() =>
              change(
                selected.includes(c.id)
                  ? selected.filter((i) => i !== c.id)
                  : [...selected, c.id],
              )
            }
          >
            <Art tile={tiles[c.name][0]} />
            <b>{c.name}</b>
            {selected.includes(c.id) && <Check />}
          </button>
        ))}
      </div>
      <p role="alert">{error}</p>
      <div className="between">
        <Link to="/home">Skip for now</Link>
        <button
          className="primary"
          disabled={!selected.length}
          onClick={async () => {
            try {
              await api("/users/me/preferences", "PUT", {
                categories: selected,
              });
              invalidate("/users/me/preferences");
              nav("/home");
            } catch (e) {
              err(String(e));
            }
          }}
        >
          Continue <ArrowRight />
        </button>
      </div>
    </div>
  );
}
export default function Auth() {
  const loc = useLocation(),
    reg = loc.pathname === "/register",
    nav = useNavigate();
  const [visible, toggle] = useState(false),
    [busy, wait] = useState(false),
    [error, err] = useState("");
  const schema = z.object({
    name: reg
      ? z.string().trim().min(1, "Enter your name").max(64)
      : z.string().optional(),
    email: z.email("Enter a valid email"),
    password: z.string().min(12, "Use at least 12 characters").max(128),
  });
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm({ resolver: zodResolver(schema) });
  if (loc.pathname === "/onboarding") return <Onboard />;
  async function enter(data?: z.infer<typeof schema>) {
    wait(true);
    err("");
    try {
      if (reg && data) await api("/auth/register", "POST", data);
      if (data)
        await login("login", { email: data.email, password: data.password });
      else await login("demo");
      nav(reg && data ? "/onboarding" : loc.state?.from || "/home", {
        replace: true,
      });
    } catch (e) {
      err(e instanceof Error ? e.message : "Try again");
    } finally {
      wait(false);
    }
  }
  return (
    <div className="auth">
      <div className="intro">
        <div className="mosaic">
          {[
            0, 4, 8, 12, 6, 3, 9, 1, 16, 11, 7, 2, 14, 5, 17, 18, 15, 10, 19,
            13,
          ].map((i) => (
            <Art tile={i} key={i} />
          ))}
        </div>
        <div className="slogan">
          <span className="eyebrow">
            <Sparkles /> YOUR PERSONAL DISCOVERY LAB
          </span>
          <h1>
            Discover What
            <br />
            <em>You Love.</em>
          </h1>
          <p>
            See why videos are recommended and experiment with the algorithms
            behind them.
          </p>
        </div>
      </div>
      <div className="authSide">
        <form onSubmit={handleSubmit((v) => enter(v))}>
          <Logo />
          <h1>{reg ? "Create your account" : "Welcome back"}</h1>
          <p>
            {reg
              ? "Start shaping your personalized feed."
              : "Sign in to your GanthGobhi workspace."}
          </p>
          {reg && (
            <label>
              Display name
              <input
                autoComplete="name"
                placeholder="Your name"
                {...register("name")}
              />
              {errors.name?.message}
            </label>
          )}
          <label>
            Email address
            <input
              autoComplete="email"
              placeholder="you@example.com"
              {...register("email")}
            />
            {errors.email?.message}
          </label>
          <label>
            Password
            <div className="password">
              <input
                type={visible ? "text" : "password"}
                autoComplete={reg ? "new-password" : "current-password"}
                placeholder="At least 12 characters"
                {...register("password")}
              />
              <button
                type="button"
                className="icon"
                aria-label="Toggle password"
                onClick={() => toggle(!visible)}
              >
                {visible ? <EyeOff /> : <Eye />}
              </button>
            </div>
            {errors.password?.message}
          </label>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          <button className="primary" disabled={busy}>
            {busy ? (
              <LoaderCircle className="spin" />
            ) : reg ? (
              "Create account"
            ) : (
              "Sign in"
            )}
            <ArrowRight />
          </button>
          <div className="divider">or</div>
          <button type="button" disabled={busy} onClick={() => enter()}>
            <Play />
            Explore demo
          </button>
          <p className="small">Private imports require a personal account.</p>
          <p>
            {reg ? "Have an account?" : "New to GanthGobhi?"}{" "}
            <Link className="accent" to={reg ? "/login" : "/register"}>
              {reg ? "Sign in" : "Create account"}
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
