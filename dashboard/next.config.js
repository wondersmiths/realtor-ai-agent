/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  eslint: {
    ignoreDuringBuilds: true,
  },
  images: { unoptimized: true },
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:18080/api/:path*',
      },
      {
        source: '/ws/:path*',
        destination: 'http://localhost:18080/ws/:path*',
      },
    ];
  },
};

module.exports = nextConfig;
