import { ErreurApi } from "@/lib/api";

export default function Erreur({ erreur }: { erreur: unknown }) {
  if (!erreur) return null;
  const message = erreur instanceof Error ? erreur.message : String(erreur);
  const details = erreur instanceof ErreurApi ? erreur.details : [];
  return (
    <div className="alerte alerte-erreur" role="alert">
      <strong>{message}</strong>
      {details.length > 0 && (
        <ul>
          {details.slice(0, 20).map((d, i) => (
            <li key={i}>{d}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
