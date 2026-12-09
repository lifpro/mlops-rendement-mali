import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Rendement Mali – prédiction",
  description: "Interface web de l'API de prédiction du risque de rendement faible (formation MLOps)",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
