import type { Parcelle, Prediction, Sante } from "./contrat";

// Relayé par Next.js vers l'API FastAPI (voir next.config.ts)
const BASE = "/api-rendement";
export const TAILLE_MAX_LOT = 1000; // limite de l'API (Lot.max_length)

export class ErreurApi extends Error {
  constructor(public statut: number, message: string, public details: string[] = []) {
    super(message);
  }
}

async function appel<T>(chemin: string, init?: RequestInit): Promise<T> {
  let reponse: Response;
  try {
    reponse = await fetch(BASE + chemin, {
      ...init,
      headers: { "Content-Type": "application/json" },
      cache: "no-store",
    });
  } catch {
    throw new ErreurApi(0, "Le serveur Next.js ne répond pas.");
  }
  if (reponse.ok) return (await reponse.json()) as T;

  let corps: { detail?: unknown } | null = null;
  try {
    corps = await reponse.json();
  } catch {
    /* corps non JSON */
  }
  const detailBrut = corps?.detail;
  if (reponse.status === 422 && Array.isArray(detailBrut)) {
    const details = (detailBrut as { loc?: (string | number)[]; msg?: string }[]).map(
      (d) => `${(d.loc ?? []).slice(1).join(" › ")} : ${d.msg ?? ""}`,
    );
    throw new ErreurApi(422, "Données refusées par le contrat de l'API (422).", details);
  }
  if (reponse.status === 503) {
    throw new ErreurApi(503, "L'API tourne mais aucun modèle n'est chargé (503) : lancer `make all`, puis redémarrer l'API.");
  }
  if (reponse.status >= 500) {
    throw new ErreurApi(
      reponse.status,
      `API injoignable ou en erreur (${reponse.status}). Vérifier qu'elle tourne : \`make api\` ou \`docker compose up -d api\`.`,
    );
  }
  const detail = typeof detailBrut === "string" ? ` : ${detailBrut}` : "";
  throw new ErreurApi(reponse.status, `Erreur ${reponse.status}${detail}`);
}

export const lireSante = () => appel<Sante>("/health");

export const predireUne = (parcelle: Parcelle) =>
  appel<Prediction>("/predict", { method: "POST", body: JSON.stringify(parcelle) });

/** Envoie les parcelles par paquets de 1 000 (limite de l'API), dans l'ordre. */
export async function predireLot(
  parcelles: Parcelle[],
  surProgression?: (paquet: number, total: number) => void,
): Promise<Prediction[]> {
  const resultats: Prediction[] = [];
  const total = Math.ceil(parcelles.length / TAILLE_MAX_LOT);
  for (let i = 0; i < total; i++) {
    surProgression?.(i + 1, total);
    const paquet = parcelles.slice(i * TAILLE_MAX_LOT, (i + 1) * TAILLE_MAX_LOT);
    const rep = await appel<{ predictions: Prediction[] }>("/predict/batch", {
      method: "POST",
      body: JSON.stringify({ parcelles: paquet }),
    });
    resultats.push(...rep.predictions);
  }
  return resultats;
}
