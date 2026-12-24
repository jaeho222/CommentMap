import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: import.meta.dirname,
  outputFileTracingIncludes: { "/a/[ref]/opengraph-image": ["./assets/**"] },
};

export default nextConfig;
