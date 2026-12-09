// Lecture / écriture CSV simple, sans dépendance.
// Accepte « , » ou « ; » (Excel en français) comme séparateur, et les champs entre guillemets.

export type TableCsv = { entetes: string[]; lignes: Record<string, string>[] };

function decouper(texte: string, sep: string): string[][] {
  const lignes: string[][] = [];
  let ligne: string[] = [];
  let champ = "";
  let entreGuillemets = false;
  for (let i = 0; i < texte.length; i++) {
    const c = texte[i];
    if (entreGuillemets) {
      if (c === '"' && texte[i + 1] === '"') {
        champ += '"';
        i++;
      } else if (c === '"') entreGuillemets = false;
      else champ += c;
    } else if (c === '"') entreGuillemets = true;
    else if (c === sep) {
      ligne.push(champ);
      champ = "";
    } else if (c === "\n" || c === "\r") {
      if (c === "\r" && texte[i + 1] === "\n") i++;
      ligne.push(champ);
      lignes.push(ligne);
      ligne = [];
      champ = "";
    } else champ += c;
  }
  if (champ !== "" || ligne.length) {
    ligne.push(champ);
    lignes.push(ligne);
  }
  return lignes.filter((l) => l.some((v) => v.trim() !== ""));
}

export function lireCsv(texte: string): TableCsv {
  const propre = texte.replace(/^﻿/, ""); // BOM d'Excel
  const premiere = propre.split(/\r?\n/, 1)[0] ?? "";
  const sep = (premiere.match(/;/g)?.length ?? 0) > (premiere.match(/,/g)?.length ?? 0) ? ";" : ",";
  const [entetesBruts, ...donnees] = decouper(propre, sep);
  const entetes = (entetesBruts ?? []).map((e) => e.trim().toLowerCase());
  const lignes = donnees.map((valeurs) => Object.fromEntries(entetes.map((e, i) => [e, valeurs[i] ?? ""])));
  return { entetes, lignes };
}

export function ecrireCsv(colonnes: string[], lignes: Record<string, unknown>[]): string {
  const echapper = (v: unknown) => {
    const s = v == null ? "" : String(v);
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  return [colonnes.join(","), ...lignes.map((l) => colonnes.map((c) => echapper(l[c])).join(","))].join("\n");
}

export function telecharger(nomFichier: string, contenu: string) {
  const url = URL.createObjectURL(new Blob(["﻿" + contenu], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = nomFichier;
  a.click();
  URL.revokeObjectURL(url);
}
