import path from "path";
import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ command, mode }) => {
  // Загружаем переменные окружения (.env) в зависимости от режима (development/production)
  const env = loadEnv(mode, process.cwd(), '');
  const isProduction = command === 'build';

  return {
    plugins: [react()],

    resolve: {
      alias: {
        "@": path.resolve(__dirname, "./src"),
      },
    },

    // Конфигурация для сборки (Production)
    build: {
      outDir: "dist",
      sourcemap: false, // Отключаем sourcemaps, чтобы не светить исходный код в браузере
      minify: "esbuild", // Быстрая и эффективная минификация кода
      chunkSizeWarningLimit: 600, // Увеличиваем лимит предупреждения о размере чанка до 600кб

      rollupOptions: {
        output: {
          // Автоматическое разделение кода (Code Splitting)
          manualChunks(id) {
            // Выносим тяжелые библиотеки из node_modules в отдельные файлы для кэширования браузером
            if (id.includes("node_modules")) {
              if (id.includes("react")) return "vendor-react";
              if (id.includes("axios") || id.includes("query")) return "vendor-network";
              return "vendor"; // Все остальные библиотеки
            }
          },
          // Настройка понятных имен для скомпилированных файлов с хэшем для сброса кэша
          entryFileNames: "assets/[name]-[hash].js",
          chunkFileNames: "assets/[name]-[hash].js",
          assetFileNames: "assets/[name]-[hash].[ext]",
        },
      },
    },

    // Конфигурация для локального сервера (Development) - игнорируется при build
    server: {
      host: true,
      port: 5173,
      watch: isProduction ? undefined : { usePolling: true }, // Отключаем пуллинг в продакшене
      proxy: {
        "/api": {
          target: env.VITE_API_URL || "http://backend:8000",
          changeOrigin: true,
        },
      },
    },
  };
});
