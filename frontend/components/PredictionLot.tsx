"use client";

import { useMemo, useState, type ChangeEvent } from "react";
import { predireLot, TAILLE_MAX_LOT } from "@/lib/api";
import { COLONNES_REQUISES, afficher, versParcelle, type NiveauRisque, type Parcelle, type Prediction } from "@/lib/contrat";
import { ecrireCsv, lireCsv, telecharger } from "@/lib/csv";
import Erreur from "./Erreur";
import { Badge, Jauge } from "./Risque";

type Rejet = { numero: number; id: string; erreurs: string[] };
type Fichier = {
  nom: string;
  parcelles: Parcelle[];
  reels: (string | undefined)[]; // colonne rendement_faible si présente (0/1)
  rejets: Rejet[];
  colonnesManquantes: string[];
};
type Ligne = Parcelle & Prediction & { reel?: string; rang: number };

const AFFICHAGE_MAX = 300;

export default function PredictionLot() {
  const [fichier, setFichier] = useState<Fichier | null>(null);
  const [resultats, setResultats] = useState<Ligne[] | null>(null);
  const [erreur, setErreur] = useState<unknown>(null);
  const [progression, setProgression] = useState<string | null>(null);
  const [filtre, setFiltre] = useState<NiveauRisque | "tous">("tous");

  function analyser(nom: string, texte: string) {
    setErreur(null);
    setResultats(null);
    const { entetes, lignes } = lireCsv(texte);
    const colonnesManquantes = COLONNES_REQUISES.filter((c) => !entetes.includes(c));
    const parcelles: Parcelle[] = [];
    const reels: (string | undefined)[] = [];
    const rejets: Rejet[] = [];
    if (colonnesManquantes.length === 0) {
      lignes.forEach((ligne, i) => {
        const { parcelle, erreurs } = versParcelle(ligne);
        if (parcelle) {
          parcelles.push(parcelle);
          reels.push(ligne.rendement_faible);
        } else rejets.push({ numero: i + 2, id: ligne.parcelle_id ?? "", erreurs });
      });
    }
    setFichier({ nom, parcelles, reels, rejets, colonnesManquantes });
  }

  async function choisirFichier(e: ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) analyser(f.name, await f.text());
    e.target.value = "";
  }

  async function chargerExemple() {
    const rep = await fetch("/exemple_lot.csv");
    analyser("exemple_lot.csv", await rep.text());
  }

  async function lancer() {
    if (!fichier?.parcelles.length) return;
    setErreur(null);
    try {
      const preds = await predireLot(fichier.parcelles, (n, total) => setProgression(`Paquet ${n} / ${total}…`));
      setResultats(
        preds.map((p, i) => ({ ...fichier.parcelles[i], ...p, reel: fichier.reels[i], rang: i + 1 })),
      );
    } catch (err) {
      setErreur(err);
    } finally {
      setProgression(null);
    }
  }

  const synthese = useMemo(() => {
    if (!resultats) return null;
    const compte = { faible: 0, moyen: 0, eleve: 0 } as Record<NiveauRisque, number>;
    let prevus = 0;
    let avecReel = 0;
    let justes = 0;
    let reelsFaibles = 0;
    for (const r of resultats) {
      compte[r.niveau_risque]++;
      if (r.rendement_faible) prevus++;
      if (r.reel === "0" || r.reel === "1") {
        avecReel++;
        if (r.reel === "1") reelsFaibles++;
        if ((r.reel === "1") === r.rendement_faible) justes++;
      }
    }
    return { compte, prevus, avecReel, justes, reelsFaibles, total: resultats.length };
  }, [resultats]);

  const visibles = useMemo(
    () =>
      (resultats ?? [])
        .filter((r) => filtre === "tous" || r.niveau_risque === filtre)
        .sort((a, b) => b.probabilite_rendement_faible - a.probabilite_rendement_faible),
    [resultats, filtre],
  );

  function exporter() {
    if (!resultats) return;
    const colonnes = [
      "parcelle_id", "region", "culture", "probabilite_rendement_faible", "rendement_faible",
      "niveau_risque", "recommandation", "version_modele",
    ];
    const lignes = visibles.map((r) => ({ ...r, rendement_faible: r.rendement_faible ? 1 : 0 }));
    telecharger(`predictions_${fichier?.nom ?? "lot.csv"}`, ecrireCsv(colonnes, lignes));
  }

  const pct = (a: number, b: number) => (b ? `${Math.round((100 * a) / b)} %` : "–");

  return (
    <div className="pile">
      <section className="carte">
        <h2>1. Charger un fichier CSV</h2>
        <p className="discret">
          Mêmes colonnes que <code>data/raw/parcelles.csv</code> (séparateur « , » ou « ; »). Les colonnes en plus
          sont ignorées ; si <code>rendement_faible</code> est présente, elle sert à comparer avec la réalité. Par
          exemple : <code>data/nouvelles/campagne_secheresse.csv</code>.
        </p>
        <div className="actions">
          <label className="bouton">
            Choisir un fichier…
            <input type="file" accept=".csv,text/csv" onChange={choisirFichier} hidden />
          </label>
          <button type="button" className="secondaire" onClick={chargerExemple}>
            Utiliser le fichier d&apos;exemple
          </button>
        </div>

        {fichier && (
          <div className="bilan">
            <p>
              <strong>{fichier.nom}</strong> : {fichier.parcelles.length} parcelle(s) valide(s)
              {fichier.rejets.length > 0 && <>, {fichier.rejets.length} rejetée(s)</>}.
            </p>
            {fichier.colonnesManquantes.length > 0 && (
              <div className="alerte alerte-erreur">
                Colonnes manquantes : {fichier.colonnesManquantes.join(", ")}
              </div>
            )}
            {fichier.rejets.length > 0 && (
              <details className="alerte alerte-avertissement">
                <summary>
                  {fichier.rejets.length} ligne(s) ne respectent pas le contrat de l&apos;API et ne seront pas
                  envoyées
                </summary>
                <ul>
                  {fichier.rejets.slice(0, 50).map((r) => (
                    <li key={r.numero}>
                      Ligne {r.numero} {r.id && `(${r.id})`} : {r.erreurs.join(" ; ")}
                    </li>
                  ))}
                </ul>
              </details>
            )}
            {fichier.parcelles.length > 0 && (
              <div className="actions">
                <button type="button" onClick={lancer} disabled={progression !== null}>
                  {progression ?? `2. Prédire ${fichier.parcelles.length} parcelle(s)`}
                </button>
                {fichier.parcelles.length > TAILLE_MAX_LOT && (
                  <span className="discret">
                    Envoi en {Math.ceil(fichier.parcelles.length / TAILLE_MAX_LOT)} paquets de {TAILLE_MAX_LOT}{" "}
                    maximum (limite de l&apos;API).
                  </span>
                )}
              </div>
            )}
          </div>
        )}
        <Erreur erreur={erreur} />
      </section>

      {resultats && synthese && (
        <section className="carte">
          <div className="entete-carte">
            <h2>3. Résultats</h2>
            <span className="discret">Modèle : {resultats[0]?.version_modele}</span>
          </div>

          <div className="indicateurs">
            <div className="indicateur">
              <span className="valeur">{synthese.total}</span>
              <span>parcelles évaluées</span>
            </div>
            <div className="indicateur indicateur-eleve">
              <span className="valeur">{synthese.compte.eleve}</span>
              <span>risque élevé</span>
            </div>
            <div className="indicateur indicateur-moyen">
              <span className="valeur">{synthese.compte.moyen}</span>
              <span>risque moyen</span>
            </div>
            <div className="indicateur indicateur-faible">
              <span className="valeur">{synthese.compte.faible}</span>
              <span>risque faible</span>
            </div>
            <div className="indicateur">
              <span className="valeur">{pct(synthese.prevus, synthese.total)}</span>
              <span>rendement faible prévu</span>
            </div>
            {synthese.avecReel > 0 && (
              <>
                <div className="indicateur">
                  <span className="valeur">{pct(synthese.reelsFaibles, synthese.avecReel)}</span>
                  <span>rendement faible réel</span>
                </div>
                <div className="indicateur">
                  <span className="valeur">{pct(synthese.justes, synthese.avecReel)}</span>
                  <span>prédictions justes</span>
                </div>
              </>
            )}
          </div>

          <div className="actions">
            <label className="champ-inline">
              Afficher :
              <select value={filtre} onChange={(e) => setFiltre(e.target.value as NiveauRisque | "tous")}>
                <option value="tous">tous les niveaux</option>
                <option value="eleve">risque élevé (visites prioritaires)</option>
                <option value="moyen">risque moyen</option>
                <option value="faible">risque faible</option>
              </select>
            </label>
            <button type="button" className="secondaire" onClick={exporter}>
              Télécharger ces {visibles.length} résultats (CSV)
            </button>
          </div>

          <div className="tableau-conteneur">
            <table>
              <thead>
                <tr>
                  <th>Parcelle</th>
                  <th>Région</th>
                  <th>Culture</th>
                  <th>Pluie (mm)</th>
                  <th>Probabilité</th>
                  <th>Risque</th>
                  {synthese.avecReel > 0 && <th>Réel</th>}
                  <th>Action conseillée</th>
                </tr>
              </thead>
              <tbody>
                {visibles.slice(0, AFFICHAGE_MAX).map((r) => (
                  <tr key={r.rang}>
                    <td>{r.parcelle_id ?? `#${r.rang}`}</td>
                    <td>{afficher(r.region)}</td>
                    <td>{afficher(r.culture)}</td>
                    <td className="nombre">{r.pluie_mm}</td>
                    <td>
                      <Jauge probabilite={r.probabilite_rendement_faible} />
                    </td>
                    <td>
                      <Badge niveau={r.niveau_risque} />
                    </td>
                    {synthese.avecReel > 0 && (
                      <td>{r.reel === "1" ? "faible" : r.reel === "0" ? "normal" : "–"}</td>
                    )}
                    <td className="recommandation">{r.recommandation}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {visibles.length > AFFICHAGE_MAX && (
            <p className="discret">
              Affichage des {AFFICHAGE_MAX} premières lignes (triées par probabilité) sur {visibles.length} ; le
              fichier téléchargé contient tout.
            </p>
          )}
        </section>
      )}
    </div>
  );
}
