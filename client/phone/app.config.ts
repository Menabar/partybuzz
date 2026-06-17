import { defineConfig } from "@solidjs/start/config";

export default defineConfig({
  ssr: false,
  server: { preset: "static", baseURL: "/apps/party-game" },
  vite: { base: "/apps/party-game/" },
});
