/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  images: {
    remotePatterns: [
      {
        protocol: 'https',
        hostname: 'web.poecdn.com',
        pathname: '/gen/image/**',
      },
    ],
  },
}

module.exports = nextConfig
