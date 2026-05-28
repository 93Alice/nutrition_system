/**
 * Vite 設定
 */

import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
    plugins: [react()],
    server: {
        // 字串以 . 開頭，代表允許該網域下的所有子網域
        allowedHosts: [".trycloudflare.com"],
    },
});
