// Copie du contrat de l'API (api/schemas.py) côté navigateur.
// Si le contrat Python change, mettre ce fichier à jour.

export const REGIONS = ["sikasso", "koulikoro", "kayes", "segou", "mopti"] as const;
export const CULTURES = ["coton", "mais", "sorgho", "mil", "riz"] as const;
export const SOLS = ["sableux", "limoneux", "argileux"] as const;
export const OUI_NON = ["oui", "non"] as const;

export type Parcelle = {
  parcelle_id: string | null;
  region: (typeof REGIONS)[number];
  culture: (typeof CULTURES)[number];
  type_sol: (typeof SOLS)[number];
  superficie_ha: number;
  pluie_mm: number;
  irrigation: "oui" | "non";
  semences_ameliorees: "oui" | "non";
  engrais_kg_ha: number | null;
  retard_semis_jours: number;
  nb_sarclages: number;
  niveau_ravageurs: number;
  conseil_agricole: "oui" | "non";
  membre_cooperative: "oui" | "non";
};

export type NiveauRisque = "faible" | "moyen" | "eleve";

export type Prediction = {
  parcelle_id: string | null;
  probabilite_rendement_faible: number;
  rendement_faible: boolean;
  niveau_risque: NiveauRisque;
  recommandation: string;
  version_modele: string;
};

export type Sante = {
  statut: "ok" | "degrade";
  modele_charge: boolean;
  version_modele: string;
};

type ChampChoix = { nom: keyof Parcelle; libelle: string; type: "choix"; valeurs: readonly string[] };
type ChampNombre = {
  nom: keyof Parcelle;
  libelle: string;
  type: "nombre";
  min: number;
  max: number;
  minExclu?: boolean; // superficie : strictement > 0
  entier?: boolean;
  optionnel?: boolean;
  unite?: string;
  aide?: string;
};
export type Champ = ChampChoix | ChampNombre;

// Mêmes bornes que les Field(...) de Pydantic
export const CHAMPS: Champ[] = [
  { nom: "region", libelle: "Région", type: "choix", valeurs: REGIONS },
  { nom: "culture", libelle: "Culture", type: "choix", valeurs: CULTURES },
  { nom: "type_sol", libelle: "Type de sol", type: "choix", valeurs: SOLS },
  { nom: "superficie_ha", libelle: "Superficie", type: "nombre", min: 0, max: 100, minExclu: true, unite: "ha" },
  { nom: "pluie_mm", libelle: "Pluie cumulée", type: "nombre", min: 0, max: 2500, unite: "mm" },
  { nom: "engrais_kg_ha", libelle: "Engrais", type: "nombre", min: 0, max: 600, optionnel: true, unite: "kg/ha", aide: "peut rester vide" },
  { nom: "retard_semis_jours", libelle: "Retard de semis", type: "nombre", min: 0, max: 120, entier: true, unite: "jours" },
  { nom: "nb_sarclages", libelle: "Nombre de sarclages", type: "nombre", min: 0, max: 6, entier: true },
  { nom: "niveau_ravageurs", libelle: "Niveau de ravageurs", type: "nombre", min: 0, max: 3, entier: true, aide: "0 = aucun … 3 = forte attaque" },
  { nom: "irrigation", libelle: "Irrigation", type: "choix", valeurs: OUI_NON },
  { nom: "semences_ameliorees", libelle: "Semences améliorées", type: "choix", valeurs: OUI_NON },
  { nom: "conseil_agricole", libelle: "Conseil agricole", type: "choix", valeurs: OUI_NON },
  { nom: "membre_cooperative", libelle: "Membre d'une coopérative", type: "choix", valeurs: OUI_NON },
];

export const COLONNES_REQUISES = CHAMPS.filter((c) => !(c.type === "nombre" && c.optionnel)).map((c) => c.nom);

// Affichage avec accents (l'API attend les valeurs sans accent ni majuscule)
const AFFICHAGE: Record<string, string> = {
  sikasso: "Sikasso", koulikoro: "Koulikoro", kayes: "Kayes", segou: "Ségou", mopti: "Mopti",
  coton: "Coton", mais: "Maïs", sorgho: "Sorgho", mil: "Mil", riz: "Riz",
  sableux: "Sableux", limoneux: "Limoneux", argileux: "Argileux",
  oui: "Oui", non: "Non",
  faible: "Faible", moyen: "Moyen", eleve: "Élevé",
};
export const afficher = (v: string | null | undefined) => (v == null ? "" : AFFICHAGE[v] ?? v);

// « Ségou », « SEGOU », « segou » -> « segou » ; « Maïs » -> « mais »
export function normaliserTexte(v: string): string {
  return v.normalize("NFD").replace(/[̀-ͯ]/g, "").trim().toLowerCase();
}

/**
 * Transforme une ligne de texte (formulaire ou CSV) en Parcelle valide pour l'API.
 * Renvoie la liste des erreurs si une valeur ne respecte pas le contrat.
 */
export function versParcelle(ligne: Record<string, string | undefined>): { parcelle?: Parcelle; erreurs: string[] } {
  const erreurs: string[] = [];
  const sortie: Record<string, unknown> = {};
  const id = (ligne.parcelle_id ?? "").trim();
  sortie.parcelle_id = id === "" ? null : id;

  for (const champ of CHAMPS) {
    const brut = (ligne[champ.nom] ?? "").trim();
    if (champ.type === "choix") {
      const v = normaliserTexte(brut);
      if (!champ.valeurs.includes(v)) {
        erreurs.push(`${champ.libelle} : « ${brut || "vide"} » n'est pas permis (${champ.valeurs.join(", ")})`);
      }
      sortie[champ.nom] = v;
      continue;
    }
    if (brut === "") {
      if (champ.optionnel) sortie[champ.nom] = null;
      else erreurs.push(`${champ.libelle} : valeur obligatoire`);
      continue;
    }
    const n = Number(brut.replace(",", "."));
    if (!Number.isFinite(n)) {
      erreurs.push(`${champ.libelle} : « ${brut} » n'est pas un nombre`);
      continue;
    }
    const tropPetit = champ.minExclu ? n <= champ.min : n < champ.min;
    if (tropPetit || n > champ.max) {
      const borne = champ.minExclu ? `> ${champ.min}` : `≥ ${champ.min}`;
      erreurs.push(`${champ.libelle} : ${n} hors limites (${borne} et ≤ ${champ.max})`);
    } else if (champ.entier && !Number.isInteger(n)) {
      erreurs.push(`${champ.libelle} : ${n} doit être un nombre entier`);
    }
    sortie[champ.nom] = n;
  }
  return erreurs.length ? { erreurs } : { parcelle: sortie as Parcelle, erreurs };
}
