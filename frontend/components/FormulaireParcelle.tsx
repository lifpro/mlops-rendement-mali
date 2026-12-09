"use client";

import { useState, type FormEvent } from "react";
import { predireUne } from "@/lib/api";
import { CHAMPS, afficher, versParcelle, type Prediction } from "@/lib/contrat";
import Erreur from "./Erreur";
import { Badge, Jauge } from "./Risque";

type Valeurs = Record<string, string>;

// Exemple du README / de la Swagger (Ségou, mil, campagne difficile)
const EXEMPLE_SEGOU: Valeurs = {
  parcelle_id: "P-SEG-4200017", region: "segou", culture: "mil", type_sol: "sableux",
  superficie_ha: "2.5", pluie_mm: "420", irrigation: "non", semences_ameliorees: "non",
  engrais_kg_ha: "20", retard_semis_jours: "25", nb_sarclages: "1", niveau_ravageurs: "2",
  conseil_agricole: "non", membre_cooperative: "non",
};

// Première fiche de data/raw/parcelles.csv (Sikasso, maïs, bonne pluie)
const EXEMPLE_SIKASSO: Valeurs = {
  parcelle_id: "P-SIK-1100000", region: "sikasso", culture: "mais", type_sol: "argileux",
  superficie_ha: "1.82", pluie_mm: "936", irrigation: "non", semences_ameliorees: "oui",
  engrais_kg_ha: "56", retard_semis_jours: "13", nb_sarclages: "2", niveau_ravageurs: "0",
  conseil_agricole: "oui", membre_cooperative: "non",
};

export default function FormulaireParcelle() {
  const [valeurs, setValeurs] = useState<Valeurs>(EXEMPLE_SEGOU);
  const [resultat, setResultat] = useState<Prediction | null>(null);
  const [erreur, setErreur] = useState<unknown>(null);
  const [enCours, setEnCours] = useState(false);
  const [voirJson, setVoirJson] = useState(false);

  const verification = versParcelle(valeurs);
  const changer = (nom: string, v: string) => setValeurs((ancien) => ({ ...ancien, [nom]: v }));

  async function envoyer(e: FormEvent) {
    e.preventDefault();
    setErreur(null);
    setResultat(null);
    if (!verification.parcelle) {
      setErreur(new Error("Corriger le formulaire : " + verification.erreurs.join(" ; ")));
      return;
    }
    setEnCours(true);
    try {
      setResultat(await predireUne(verification.parcelle));
    } catch (err) {
      setErreur(err);
    } finally {
      setEnCours(false);
    }
  }

  const corpsJson = verification.parcelle ? JSON.stringify(verification.parcelle, null, 2) : "";

  return (
    <div className="grille-2">
      <form className="carte" onSubmit={envoyer}>
        <div className="entete-carte">
          <h2>Fiche de la parcelle</h2>
          <div className="boutons-exemple">
            <button type="button" className="bouton-lien" onClick={() => setValeurs(EXEMPLE_SEGOU)}>
              Exemple Ségou
            </button>
            <button type="button" className="bouton-lien" onClick={() => setValeurs(EXEMPLE_SIKASSO)}>
              Exemple Sikasso
            </button>
          </div>
        </div>

        <label className="champ champ-large">
          <span>Identifiant (facultatif, non utilisé par le modèle)</span>
          <input value={valeurs.parcelle_id ?? ""} onChange={(e) => changer("parcelle_id", e.target.value)} />
        </label>

        <div className="champs">
          {CHAMPS.map((c) => (
            <label key={c.nom} className="champ">
              <span>
                {c.libelle}
                {c.type === "nombre" && c.unite ? ` (${c.unite})` : ""}
              </span>
              {c.type === "choix" ? (
                <select value={valeurs[c.nom] ?? ""} onChange={(e) => changer(c.nom, e.target.value)}>
                  {c.valeurs.map((v) => (
                    <option key={v} value={v}>
                      {afficher(v)}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  inputMode="decimal"
                  step={c.entier ? 1 : "any"}
                  min={c.min}
                  max={c.max}
                  required={!c.optionnel}
                  value={valeurs[c.nom] ?? ""}
                  placeholder={c.aide}
                  onChange={(e) => changer(c.nom, e.target.value)}
                />
              )}
              {c.type === "nombre" && c.aide && <small>{c.aide}</small>}
            </label>
          ))}
        </div>

        <div className="actions">
          <button type="submit" disabled={enCours}>
            {enCours ? "Calcul…" : "Évaluer le risque"}
          </button>
          <button type="button" className="secondaire" onClick={() => setVoirJson((v) => !v)}>
            {voirJson ? "Masquer" : "Voir"} la requête
          </button>
        </div>

        {voirJson && corpsJson && (
          <pre className="code">
            {`curl -X POST http://localhost:8000/predict \\\n  -H "Content-Type: application/json" \\\n  -d '${JSON.stringify(verification.parcelle)}'\n\n# Corps JSON envoyé :\n${corpsJson}`}
          </pre>
        )}
      </form>

      <section className="carte">
        <h2>Résultat</h2>
        <Erreur erreur={erreur} />
        {!resultat && !erreur && (
          <p className="discret">Remplissez la fiche puis cliquez sur « Évaluer le risque ».</p>
        )}
        {resultat && (
          <div className="resultat">
            <p className="discret">{resultat.parcelle_id ?? "Parcelle sans identifiant"}</p>
            <p className="grand-chiffre">{Math.round(resultat.probabilite_rendement_faible * 100)} %</p>
            <p>de probabilité de rendement faible</p>
            <Jauge probabilite={resultat.probabilite_rendement_faible} />
            <p>
              Niveau de risque : <Badge niveau={resultat.niveau_risque} />
            </p>
            <div className="alerte">
              <strong>Action conseillée :</strong> {resultat.recommandation}
            </div>
            <p className="discret">Modèle utilisé : {resultat.version_modele}</p>
          </div>
        )}
      </section>
    </div>
  );
}
