import { create } from "zustand";
import { QueryClient, useQuery } from "@tanstack/react-query";
import type { components } from "./schema";
import { useEffect, useState } from "react";
export type Profile = components["schemas"]["Profile"] & { trial: boolean };
export type Feed = components["schemas"]["Feed"];
export type Video = Partial<components["schemas"]["Item"]> & {
  id?: string;
  description?: string;
  tags?: string;
  position?: number;
  vote?: string;
  saved?: boolean;
  hidden?: boolean;
  score?: number;
} extends infer V
  ? Omit<V, "playable"> & {
      title: string;
      category: string;
      playable?: boolean;
    }
  : never;
export const vid = (v: Video) => v.video_id || v.id!;
export const base = "/api/v1";
export const cache = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30000, retry: false, refetchOnWindowFocus: false },
  },
});
export const store = create<{
  user: Profile | null;
  toast: string;
  online: boolean;
  update: boolean;
  drawer: Video | null;
  settings: Record<string, string>;
  menu: boolean;
}>(() => ({
  user: null,
  toast: "",
  online: false,
  update: false,
  drawer: null,
  settings: JSON.parse(localStorage.getItem("ui") || "{}"),
  menu: false,
}));
export const set = store.setState;
export function pref(k: string, v: string) {
  const settings = { ...store.getState().settings, [k]: v };
  set({ settings });
  localStorage.setItem("ui", JSON.stringify(settings));
}
let timer: number;
export function notice(toast: string) {
  set({ toast });
  clearTimeout(timer);
  timer = window.setTimeout(() => set({ toast: "" }), 3800);
}
export let token = "";
let pending: Promise<boolean> | null = null;
let expires = 0;
function accept(p: { access_token: string; expires_in: number }) {
  token = p.access_token;
  expires = Date.now() + p.expires_in * 1000;
}
function reset() {
  token = "";
  cache.clear();
  set({ user: null, drawer: null, update: false, online: false, menu: false });
}
export async function refresh() {
  if (pending) return pending;
  const rotate = async () => {
    try {
      const r = await fetch(base + "/browser/refresh", {
        method: "POST",
        headers: { "X-RecMind": "web" },
      });
      if (!r.ok) {
        if (r.status === 401) reset();
        return false;
      }
      const session = await r.json();
      if (!session.access_token) {
        reset();
        return false;
      }
      accept(session);
      return true;
    } finally {
      pending = null;
    }
  };
  pending = navigator.locks
    ? Promise.resolve(navigator.locks.request("rm-session", rotate))
    : rotate();
  return pending;
}
export async function api<T = any>(
  path: string,
  method = "GET",
  body?: unknown,
  signal?: AbortSignal,
  retry = true,
): Promise<T> {
  const file = body instanceof File;
  const headers: Record<string, string> = { "X-RecMind": "web" };
  if (token) headers.Authorization = "Bearer " + token;
  if (body) headers["Content-Type"] = file ? body.type : "application/json";
  if (file)
    headers["X-Video-Info"] = encodeURIComponent(
      JSON.stringify((body as File & { info: unknown }).info),
    );
  const r = await fetch(base + path, {
    method,
    body: body ? (file ? body : JSON.stringify(body)) : undefined,
    headers,
    signal,
  });
  if (
    r.status === 401 &&
    retry &&
    token &&
    !path.startsWith("/browser/login") &&
    (await refresh())
  )
    return api(path, method, body, signal, false);
  const json = await r.json().catch(() => null);
  if (!r.ok || !json)
    throw Error(
      json?.error?.message ||
        json?.detail ||
        "Cannot reach GanthGobhi. Check the local server.",
    );
  return json;
}
export async function login(path: string, body?: unknown) {
  const p = await api("/browser/" + path, "POST", body);
  accept(p);
  cache.clear();
  set({ user: await api("/browser/session") });
}
export async function restore() {
  if (await refresh()) set({ user: await api("/browser/session") });
}
export async function logout() {
  await api("/browser/logout", "POST");
  sessionStorage.removeItem("studio");
  reset();
}
export function useData<T = any>(
  path: string,
  enabled = true,
  interval?: number,
) {
  return useQuery<T>({
    queryKey: [path],
    queryFn: ({ signal }) => api<T>(path, "GET", undefined, signal),
    enabled: !!path && enabled,
    refetchInterval: interval,
  });
}
export function invalidate(...paths: string[]) {
  if (paths.includes("/media") || paths.includes("/users/me/preferences"))
    cache.invalidateQueries({
      predicate: (q) =>
        String(q.queryKey[0]).startsWith("/media/recommendations?"),
    });
  paths.forEach((k) => cache.invalidateQueries({ queryKey: [k] }));
}
export function useDelay(s: string) {
  const [v, setV] = useState(s);
  useEffect(() => {
    const id = setTimeout(() => setV(s), 350);
    return () => clearTimeout(id);
  }, [s]);
  return v;
}
export function useLive() {
  const user = store((s) => s.user);
  useEffect(() => {
    if (!user) return;
    let done = false,
      ws: WebSocket | undefined,
      id = 0,
      tries = 0,
      seen = -1;
    function connect() {
      if (done || !token) return;
      ws = new WebSocket("ws://" + location.host + base + "/ws");
      ws.onopen = () => ws?.send(JSON.stringify({ access_token: token }));
      ws.onmessage = (e) => {
        const d = JSON.parse(e.data);
        set({ online: true });
        tries = 0;
        if (
          (seen !== -1 && seen !== d.revision) ||
          d.types.includes("recommendations")
        ) {
          set({ update: true });
          invalidate(
            "/browser/library",
            "/users/me/interests",
            "/analytics/me",
            "/sessions/current",
          );
        }
        seen = d.revision;
        if (d.types.includes("training")) invalidate("/admin/model-status");
      };
      ws.onclose = async (e) => {
        if (done) return;
        set({ online: false });
        if (e.code === 4401) await refresh().catch(() => false);
        if (!done)
          id = window.setTimeout(connect, Math.min(30000, 1000 * 2 ** tries++));
      };
    }
    connect();
    const tick = window.setInterval(() => {
      if (Date.now() > expires - 90000) refresh().catch(() => {});
      if (!store.getState().online) {
        invalidate(
          "/users/me/interests",
          "/sessions/current",
          "/browser/library",
        );
        set({ update: true });
      }
    }, 30000);
    return () => {
      done = true;
      clearInterval(tick);
      clearTimeout(id);
      ws?.close();
    };
  }, [user?.id]);
}
export function download(name: string, data: unknown) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [typeof data === "string" ? data : JSON.stringify(data, null, 2)],
      { type: name.endsWith("csv") ? "text/csv" : "application/json" },
    ),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 500);
}
export function fail(error: unknown) {
  notice(error instanceof Error ? error.message : "Please retry");
}
export const clock = (n = 0) =>
  Math.floor(n / 60) + ":" + String(Math.floor(n % 60)).padStart(2, "0");
