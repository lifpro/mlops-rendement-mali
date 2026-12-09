"use client";

import { useState } from "react";
import EtatApi from "@/components/EtatApi";
import FormulaireParcelle from "@/components/FormulaireParcelle";
import PredictionLot from "@/components/PredictionLot";

type Onglet = "une" | "lot";

export default function Accueil() {
  const [onglet, setOnglet] = useState<Onglet>("une");

  return (
    <>
      <header className="bandeau">
        <div className="bandeau-contenu">
          <div>
            <h1>Rendement Mali</h1>
            <p>Repérer les parcelles à risque de rendement faible, pour envoyer en priorité les conseillers agricoles.</p>
          </div>
          <EtatApi />
        </div>
        <nav className="onglets" aria-label="Mode de prédiction">
          <button className={onglet === "une" ? "actif" : ""} onClick={() => setOnglet("une")}>
            Une parcelle (formulaire)
          </button>
          <button className={onglet === "lot" ? "actif" : ""} onClick={() => setOnglet("lot")}>
            Un lot de parcelles (CSV)
          </button>
        </nav>
      </header>

      <main className="contenu">{onglet === "une" ? <FormulaireParcelle /> : <PredictionLot />}</main>

      <footer className="pied">
        Formation MLOps – données fictives. API : <code>POST /predict</code> et <code>POST /predict/batch</code>{" "}
        · documentation Swagger sur{" "}
        <a href="http://localhost:8000/docs" target="_blank" rel="noreferrer">
          localhost:8000/docs
        </a>
      </footer>
    </>
  );
}
