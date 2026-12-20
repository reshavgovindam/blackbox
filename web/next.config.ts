import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  serverExternalPackages: ["@gear-js/api", "sails-js"],
  outputFileTracingIncludes: {
    "/vara": ["./src/lib/blackbox/blackbox.idl", "./node_modules/sails-js/**/*.wasm"],
    "/evidence": ["./src/lib/blackbox/blackbox.idl", "./node_modules/sails-js/**/*.wasm"],
  },
  cacheComponents: false,
  partialPrefetching: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
