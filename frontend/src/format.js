// Mise en forme des nombres et des dates, en français.
const nf = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });

export const dt = (v) => `${nf.format(Math.round(v || 0))} DT`;
export const pct = (v) => `${Math.round((v || 0) * 100)} %`;

const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
  "août", "septembre", "octobre", "novembre", "décembre"];
const MOIS_COURT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.",
  "août", "sept.", "oct.", "nov.", "déc."];

// "2026-10" -> "octobre 2026"
export const moisLong = (m) => `${MOIS[+m.slice(5) - 1]} ${m.slice(0, 4)}`;
// "2026-10" -> "oct."
export const moisCourt = (m) => MOIS_COURT[+m.slice(5) - 1];
// "2026-10-03" -> "03/10/2026"
export const dateFr = (d) => (d ? d.split("-").reverse().join("/") : "—");

export const LIBELLES = {
  Voice: "Vocal", OCR: "Photo (OCR)", Manual: "Manuel",
  Paid: "Payé", Partial: "Partiel", Pending: "En attente",
  Delivered: "Livrée", InProgress: "En cours", Confirmed: "Confirmée", Cancelled: "Annulée",
};
