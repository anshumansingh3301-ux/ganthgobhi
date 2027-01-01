/** A run covers a continuous stretch of media at one speed. Only playing
 * advances the elapsed clock. No position jump can join two runs. */
export type Sample = {
  kind: string;
  rate: number;
  position: number;
  seconds: number;
  span?: [number, number];
  seek_from?: number;
};
export class Timeline {
  private anchor = 0;
  private last = 0;
  private started: number | null = null;
  private speed = 1;
  private origin: number | null = null;
  private restored = false;
  constructor(
    private send: (sample: Sample) => void,
    private now = () => performance.now() / 1000,
  ) {}
  private mark(kind: string, position: number, extra: Partial<Sample> = {}) {
    this.send({ kind, position, rate: this.speed, seconds: 0, ...extra });
  }
  private close(position: number, kind = "progress") {
    const now = this.now();
    if (this.started !== null && position > this.anchor) {
      const delta = position - this.anchor;
      const wall = now - this.started;
      const expected = delta / this.speed;
      // Background throttling may delay a callback. Exclude time with no progress.
      const seconds =
        Math.abs(wall - expected) <= 0.3 && wall > 0 ? wall : expected;
      const parts = Math.max(1, Math.ceil(seconds / 29));
      for (let i = 0; i < parts; i++) {
        const a = this.anchor + (delta * i) / parts,
          b = this.anchor + (delta * (i + 1)) / parts;
        this.mark(i === parts - 1 ? kind : "progress", b, {
          seconds: seconds / parts,
          span: [a, b],
        });
      }
    } else if (kind !== "progress") this.mark(kind, position);
    this.started = null;
    this.anchor = this.last = position;
  }
  restore() {
    this.restored = true;
  }
  handle(type: string, el: HTMLVideoElement) {
    const p = el.currentTime;
    if (!Number.isFinite(p)) return;
    if (type === "seeking" || el.seeking) {
      if (this.origin === null) {
        let from = this.last;
        if (this.started !== null) {
          const limit =
            this.anchor + (this.now() - this.started + 0.05) * this.speed;
          for (let i = 0; i < el.played.length; i++) {
            const end = el.played.end(i);
            if (
              el.played.start(i) <= this.last + 0.001 &&
              end >= from &&
              end <= limit
            )
              from = end;
          }
        }
        this.close(from);
        this.origin = from;
      }
      if (type === "pause") this.mark("pause", p);
      return;
    }
    if (type === "seeked") {
      if (!this.restored)
        this.mark("seek", p, { seek_from: this.origin ?? this.last });
      this.restored = false;
      this.origin = null;
      this.anchor = this.last = p;
      if (!el.paused && el.readyState >= 3) this.started = this.now();
      return;
    }
    if (type === "ratechange") {
      const active = this.started !== null;
      if (active) this.close(p);
      this.speed = el.playbackRate;
      if (active) this.started = this.now();
    } else if (type === "play") {
      this.speed = el.playbackRate;
      this.anchor = this.last = p;
      this.mark("play", p);
    } else if (type === "playing") {
      if (this.started === null) this.started = this.now();
      this.speed = el.playbackRate;
    } else if (type === "waiting" || type === "pause" || type === "ended") {
      this.close(p, type === "waiting" ? "progress" : type);
    } else if (type === "timeupdate" && this.started !== null) {
      this.last = p;
      if (this.now() - this.started >= 5) {
        this.close(p);
        this.started = this.now();
      }
    }
  }
}
