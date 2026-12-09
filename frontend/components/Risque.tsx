import { afficher, type NiveauRisque } from "@/lib/contrat";

export function Badge({ niveau }: { niveau: NiveauRisque }) {
  return <span className={`badge badge-${niveau}`}>{afficher(niveau)}</span>;
}

export function Jauge({ probabilite }: { probabilite: number }) {
  const pct = Math.round(probabilite * 100);
  const couleur = probabilite >= 0.7 ? "var(--rouge)" : probabilite >= 0.4 ? "var(--orange)" : "var(--vert)";
  return (
    <span className="jauge" title={`${pct} %`}>
      <span className="jauge-barre" style={{ width: `${pct}%`, background: couleur }} />
      <span className="jauge-texte">{pct} %</span>
    </span>
  );
}
