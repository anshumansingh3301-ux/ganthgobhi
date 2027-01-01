import { createServer, preview } from "vite";
import fs from "node:fs";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL(".", import.meta.url)));
const dev = process.argv[2] === "dev";
const [port, api] = process.argv.slice(3).map(Number);
const target = "http://127.0.0.1:" + (api || 8000);
const opts = {
  host: "127.0.0.1",
  port: port || 5173,
  strictPort: true,
  proxy: {
    "/api/v1": {
      target,
      changeOrigin: true,
      ws: true,
      timeout: 180000,
      configure(proxy) {
        const adjust = (up, req) => {
          const source = req.headers.origin;
          if (
            source &&
            source === "http://127.0.0.1:" + port &&
            port !== 5173 &&
            !process.env.RM_TEST
          )
            up.setHeader("origin", "http://127.0.0.1:5173");
        };
        proxy.on("proxyReq", adjust);
        proxy.on("proxyReqWs", adjust);
      },
    },
  },
};
const server = dev
  ? await createServer({ server: opts })
  : await preview({ preview: opts });
if (dev) await server.listen();
const id = crypto.randomUUID();
const dir = "../.local/" + (process.env.RM_TEST ? "qa8" : "backend");
fs.mkdirSync(dir, { recursive: true });
const marker = dir + "/frontend.json";
fs.writeFileSync(
  marker,
  JSON.stringify({ id, port: opts.port, api: api || 8000, pid: process.pid }),
);
setInterval(async () => {
  const stop = dir + "/" + id + ".stop";
  if (fs.existsSync(stop)) {
    fs.unlinkSync(stop);
    if (fs.readFileSync(marker, "utf8").includes(id)) fs.unlinkSync(marker);
    await server.close();
    process.exit(0);
  }
}, 400);
