import type { NextConfig } from "next";

// Adresse de l'API FastAPI, vue depuis le serveur Next.js.
// Par défaut : l'API lancée avec `make api` ou `docker compose up -d api`.
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Le navigateur appelle /api-rendement/... sur le même serveur que la page ;
  // Next.js relaie vers l'API. Pas de problème CORS, l'API n'a pas à changer.
  async rewrites() {
    return [{ source: "/api-rendement/:chemin*", destination: `${API_URL}/:chemin*` }];
  },
};

export default nextConfig;
