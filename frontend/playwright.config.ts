import { defineConfig } from "@playwright/test";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { ADMIN } from "./e2e/support";

// Every run starts its own API on an empty database, with the starting catalogue and an admin.
const database = join(
  tmpdir(),
  `service-at-home-e2e-${Date.now()}.db`,
).replaceAll("\\", "/");
const createAdmin = [
  "sah-server create-admin",
  `--full-name "${ADMIN.name}" --email ${ADMIN.email} --phone ${ADMIN.phone}`,
  `--city Jaipur --password ${ADMIN.password}`,
].join(" ");

export default defineConfig({
  testDir: "e2e",
  workers: 1, // one SQLite database for the whole run
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:5174",
    channel: "msedge",
    timezoneId: "Asia/Kolkata",
    trace: "retain-on-failure",
  },
  webServer: [
    {
      command: [
        "sah-server migrate",
        "sah-server seed-categories",
        createAdmin,
        "sah-server run --port 8010",
      ].join(" && "),
      cwd: "..",
      env: { DATABASE_URL: `sqlite:///${database}` },
      url: "http://127.0.0.1:8010/api/health",
      timeout: 120_000,
    },
    {
      command: "npx vite --mode e2e --host 127.0.0.1 --port 5174 --strictPort",
      url: "http://127.0.0.1:5174",
    },
  ],
});
