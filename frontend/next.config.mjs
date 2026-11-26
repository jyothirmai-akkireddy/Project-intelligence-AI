const api = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000/api/v1';
const config = {
  experimental: {proxyTimeout: 120000},
  async rewrites() {
    return [{source:'/api/v1/:path*', destination:api + '/:path*'}];
  }
};

export default config;
