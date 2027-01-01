// @vitest-environment jsdom
import { test, expect, afterEach, vi } from "vitest";
import {
  render,
  screen,
  fireEvent,
  cleanup,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClientProvider } from "@tanstack/react-query";
import { cache } from "./src/api";
import { Load } from "./src/ui";
import Auth from "./src/Auth";
import Browse from "./src/Browse";
import { Timeline, type Sample } from "./src/playback";
import { Player } from "./src/Media";
import Lab from "./src/Lab";
import Studio, { Imports } from "./src/Studio";
import type { ReactNode } from "react";
HTMLElement.prototype.scrollIntoView = vi.fn();
const video = {
  title: "Home footage",
  category: "Gaming",
  creator_id: "Me",
  video_id: "abcd",
  playable: true,
  reason: "Category affinity",
};
function view(node: ReactNode, path = "/home") {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => new Promise(() => {})),
  );
  render(
    <QueryClientProvider client={cache}>
      <MemoryRouter initialEntries={[path]}>{node}</MemoryRouter>
    </QueryClientProvider>,
  );
}
afterEach(() => {
  cleanup();
  cache.clear();
  vi.unstubAllGlobals();
});
test("registration validates empty fields before sending", async () => {
  view(<Auth />, "/register");
  fireEvent.click(screen.getByRole("button", { name: "Create account" }));
  await screen.findByText(/Enter your name/);
  expect(fetch).not.toHaveBeenCalled();
});
test("login password visibility", () => {
  view(<Auth />, "/login");
  fireEvent.click(screen.getByLabelText("Toggle password"));
  expect(
    screen.getByPlaceholderText("At least 12 characters").getAttribute("type"),
  ).toBe("text");
});
test("synthetic, private library and ranked feed have separate sources", () => {
  cache.setQueryData(["feed", "optimized"], {
    pages: [
      {
        items: [{ ...video, title: "Sim", video_id: "V123", playable: false }],
      },
    ],
    pageParams: [""],
  });
  cache.setQueryData(["/media"], [{ ...video, title: "Raw" }]);
  cache.setQueryData(["/media/recommendations?diversity=0.35"], [video]);
  view(<Browse />);
  screen.getByText("Sim");
  fireEvent.click(screen.getByText("Personal Video Library"));
  screen.getByText("Raw");
  fireEvent.click(screen.getByText("Personalized Playable Feed"));
  expect(screen.getByText(video.title).getAttribute("href")).toBe(
    "/watch/abcd",
  );
  expect(screen.queryByText("Sim")).toBeNull();
  fireEvent.change(screen.getByLabelText("Diversity"), {
    target: { value: "1" },
  });
  expect(screen.getByRole("status").textContent).toContain("Preparing");
});
test("semantic search switches to private keyword retrieval", () => {
  view(<Browse />, "/search?q=space");
  fireEvent.click(screen.getByText("Local"));
  fireEvent.click(screen.getByText("Keyword"));
  expect(fetch).toHaveBeenCalledWith(
    "/api/v1/media/retrieve?method=content&q=space",
    expect.anything(),
  );
});
test("player uses private media and changes playback rate", () => {
  view(<Player v={video} />);
  const el = screen.getByLabelText(video.title) as HTMLVideoElement;
  expect(el.src).toContain("/media/abcd/file");
  fireEvent.change(screen.getByLabelText("Playback speed"), {
    target: { value: "1.5" },
  });
  expect(el.playbackRate).toBe(1.5);
});
test("playground switches model and resets", () => {
  view(<Lab />, "/playground");
  const menu = screen.getByLabelText("Algorithm") as HTMLSelectElement;
  fireEvent.change(menu, { target: { value: "optimized" } });
  expect(menu.value).toBe("optimized");
  fireEvent.click(screen.getByLabelText("Reset"));
  expect(menu.value).toBe("custom");
});
test("creator studio starts with a workspace form", () => {
  cache.setQueryData(["/studio"], { profiles: [] });
  view(<Studio />, "/creator");
  screen.getByText("Start a creator workspace");
  screen.getByText("Load four demo channels");
});
test("CSV file opens preview before import", async () => {
  const run = vi.fn();
  view(
    <Imports
      p={{ platform: "YouTube" }}
      d={{ connection: {}, batches: [] }}
      run={run}
      yt
      info={{ configured: {} }}
    />,
  );
  fireEvent.change(document.querySelector("input[type=file]")!, {
    target: { files: [new File(["Title,Views"], "test.csv")] },
  });
  await waitFor(() =>
    expect(run).toHaveBeenCalledWith(
      "import",
      expect.objectContaining({ ext: "csv", commit: false }),
      false,
    ),
  );
});
test("loading placeholder", () => {
  view(<Load q={{ isPending: true }} />);
  screen.getByRole("status");
});
test("error offers retry", () => {
  const refetch = vi.fn();
  view(<Load q={{ isError: true, error: new Error("Offline"), refetch }} />);
  screen.getByRole("alert");
  fireEvent.click(screen.getByText("Retry"));
  expect(refetch).toHaveBeenCalledOnce();
});

function clockFixture() {
  let now = 0;
  const rows: Sample[] = [];
  const clock = new Timeline(
    (row) => rows.push(row),
    () => now,
  );
  const el = {
    currentTime: 0,
    playbackRate: 1,
    paused: false,
    seeking: false,
    readyState: 4,
    played: { length: 0 },
  };
  function send(type: string, at: number, position: number) {
    now = at;
    el.currentTime = position;
    clock.handle(type, el as HTMLVideoElement);
  }
  return { rows, send, el };
}
test("buffering, pause and resume exclude idle duration", () => {
  const { rows, send } = clockFixture();
  send("play", 0, 0);
  send("playing", 2, 0);
  send("waiting", 5, 3);
  send("playing", 19, 3);
  send("pause", 21, 5);
  send("play", 33, 5);
  send("playing", 34, 5);
  send("ended", 37, 8);
  expect(rows.reduce((n, e) => n + e.seconds, 0)).toBe(8);
  expect(rows.flatMap((e) => e.span ?? [])).toEqual([0, 3, 3, 5, 5, 8]);
});
test("speed change splits runs under their original rate", () => {
  const { rows, send, el } = clockFixture();
  send("playing", 0, 0);
  el.playbackRate = 2;
  send("ratechange", 2, 2);
  send("pause", 5, 8);
  expect(rows.map((r) => [r.seconds, r.rate])).toEqual([
    [2, 1],
    [3, 2],
  ]);
});
test("seeking forward never joins noncontiguous spans", () => {
  const { rows, send } = clockFixture();
  send("playing", 0, 0);
  send("timeupdate", 3, 3);
  send("seeking", 3, 45);
  send("seeked", 4, 45);
  send("playing", 4, 45);
  send("pause", 7, 48);
  expect(rows.map((r) => r.span)).toEqual([[0, 3], undefined, [45, 48]]);
  expect(rows[1].seek_from).toBe(3);
});
test("slow playback chunks keep elapsed time even after delayed callbacks", () => {
  const { rows, send, el } = clockFixture();
  el.playbackRate = 0.5;
  send("playing", 0, 0);
  send("ended", 120, 60);
  expect(rows.every((r) => r.seconds <= 30)).toBe(true);
  expect(rows.reduce((n, e) => n + e.seconds, 0)).toBe(120);
  expect(rows.at(-1)?.position).toBe(60);
});
