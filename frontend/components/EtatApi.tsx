"use client";

import { useEffect, useState } from "react";
import { lireSante } from "@/lib/api";
import type { Sante } from "@/lib/contrat";

type Etat = { type: "chargement" } | { type: "ok"; sante: Sante } | { type: "erreur" };

/** Pastille d'état : interroge GET /health toutes les 15 secondes. */
export default function EtatApi() {
  const [etat, setEtat] = useState<Etat>({ type: "chargement" });

  useEffect(() => {
    let actif = true;
    const verifier = () =>
      lireSante()
        .then((sante) => actif && setEtat({ type: "ok", sante }))
        .catch(() => actif && setEtat({ type: "erreur" }));
    verifier();
    const minuteur = setInterval(verifier, 15000);
    return () => {
      actif = false;
      clearInterval(minuteur);
    };
  }, []);

  if (etat.type === "chargement") return <span className="etat">Vérification de l&apos;API…</span>;
  if (etat.type === "erreur")
    return (
      <span className="etat etat-ko" title="Lancer l'API : make api (ou docker compose up -d api)">
        ● API injoignable
      </span>
    );
  const { sante } = etat;
  return sante.modele_charge ? (
    <span className="etat etat-ok">● API prête · modèle {sante.version_modele}</span>
  ) : (
    <span className="etat etat-degrade" title="Lancer make all puis redémarrer l'API">
      ● API sans modèle (dégradé)
    </span>
  );
}
