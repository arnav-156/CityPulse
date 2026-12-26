const api = process.env.CITYPULSE_API ?? "http://127.0.0.1:8000";

export default {
  // Same-origin proxy, so the API needs no CORS setup.
  rewrites: async () => [{ source: "/api/:path*", destination: `${api}/api/:path*` }],
};
