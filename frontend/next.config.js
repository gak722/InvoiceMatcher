/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  webpack: (config) => {
    // pdfjs-dist worker is loaded via import.meta.url in webpack.mjs
    config.resolve.alias.canvas = false;
    return config;
  },
};

module.exports = nextConfig;
