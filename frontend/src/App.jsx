import { useEffect, useMemo, useState } from "react";
import {
  Area, AreaChart, CartesianGrid, Line, LineChart, ReferenceArea,
  ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";

const API = "http://localhost:8000/api/volatilite";

const PERIODES = [
  { code: "6M", mois: 6 },
  { code: "1A", mois: 12 },
  { code: "3A", mois: 36 },
  { code: "Max", mois: null },
];

const COULEUR_NIVEAU = {
  Normal: "var(--normal)",
  "Élevé": "var(--eleve)",
  "Élevé, proche d'Extrême": "var(--eleve)",
  "Extrême": "var(--extreme)",
};

const nombre = (v, decimales) =>
  v.toLocaleString("fr-FR", { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
const pct = (v, decimales = 1) => `${nombre(v * 100, decimales)} %`;
const dateFr = (iso) => new Date(iso).toLocaleDateString("fr-FR");
const moisAn = (iso) => new Date(iso).toLocaleDateString("fr-FR", { month: "short", year: "2-digit" });

// Regroupe les séances consécutives au-dessus du seuil Extrême en épisodes
function episodesExtremes(serie) {
  const episodes = [];
  let courant = null;
  for (const jour of serie) {
    if (jour.anomalie) {
      if (!courant) courant = { debut: jour.date, fin: jour.date, pic: jour.vol_action, seances: 0 };
      courant.fin = jour.date;
      courant.pic = Math.max(courant.pic, jour.vol_action);
      courant.seances += 1;
    } else if (courant) {
      episodes.push(courant);
      courant = null;
    }
  }
  if (courant) episodes.push(courant);
  return episodes.reverse();
}

function Infobulle({ active, payload, label, format }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="infobulle">
      <div className="date">{dateFr(label)}</div>
      {payload.map((p) => (
        <div key={p.dataKey} style={{ color: p.color }} className="nombre">
          {p.name} {format(p.value)}
        </div>
      ))}
    </div>
  );
}

function Chiffre({ libelle, valeur, children }) {
  return (
    <div className="chiffre">
      <div className="libelle">{libelle}</div>
      {valeur && <div className="valeur">{valeur}</div>}
      {children}
    </div>
  );
}

export default function App() {
  const [donnees, setDonnees] = useState(null);
  const [erreur, setErreur] = useState(null);
  const [periode, setPeriode] = useState("Max");
  const [theme, setTheme] = useState(() =>
    localStorage.getItem("theme") ||
    (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")
  );

  const [petitEcran, setPetitEcran] = useState(window.innerWidth < 640);
  useEffect(() => {
    const redimensionner = () => setPetitEcran(window.innerWidth < 640);
    window.addEventListener("resize", redimensionner);
    return () => window.removeEventListener("resize", redimensionner);
  }, []);

  // Applique le thème et le mémorise pour la prochaine visite
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("theme", theme);
  }, [theme]);

  useEffect(() => {
    fetch(API)
      .then(async (reponse) => {
        const corps = await reponse.json();
        if (!reponse.ok) throw new Error(corps.detail || `Erreur ${reponse.status}`);
        setDonnees(corps);
      })
      .catch((e) =>
        setErreur(e.message === "Failed to fetch" ? "l'API ne répond pas (port 8000)." : e.message)
      );
  }, []);

  const serie = useMemo(() => {
    if (!donnees) return [];
    const { mois } = PERIODES.find((p) => p.code === periode);
    if (!mois) return donnees.serie;
    const fin = new Date(donnees.resume.date);
    const debut = new Date(fin.getFullYear(), fin.getMonth() - mois, fin.getDate());
    return donnees.serie.filter((j) => new Date(j.date) >= debut);
  }, [donnees, periode]);

  const episodes = useMemo(() => (donnees ? episodesExtremes(donnees.serie) : []), [donnees]);

  if (erreur) return <div className="message erreur">Données indisponibles : {erreur}</div>;
  if (!donnees) return <div className="message">Chargement…</div>;

  const { resume: r, qualite: q } = donnees;
  const [veille, jour] = donnees.serie.slice(-2);
  const variation = jour.prix / veille.prix - 1;
  const debutPeriode = serie[0]?.date;

  return (
    <>
      <header className="bandeau">
        <div className="titre">
          {r.action}<span>Siemens Energy AG · Xetra · comparé au DAX</span>
        </div>
        <div className="cours">
          <span className="prix">{nombre(r.prix, 2)} €</span>
          <span className={`nombre ${variation >= 0 ? "hausse" : "baisse"}`}>
            {variation >= 0 ? "+" : ""}{pct(variation, 2)}
          </span>
          <span className="meta">Clôture du {dateFr(r.date)} · {r.source}</span>
          <button className="theme" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
            {theme === "dark" ? "Mode clair" : "Mode sombre"}
          </button>
        </div>
      </header>

      <main className="contenu">
        <section className="panneau chiffres">
          <Chiffre libelle={`Vol. ${r.fenetre_jours} j (ann.)`} valeur={pct(r.vol_action)} />
          <Chiffre libelle="Percentile historique" valeur={`${r.percentile}`} />
          <Chiffre libelle="Niveau">
            <div className="statut" style={{ color: COULEUR_NIVEAU[r.niveau] }}>{r.niveau}</div>
          </Chiffre>
          <Chiffre libelle="Médiane historique" valeur={pct(r.vol_mediane)} />
          <Chiffre libelle={`Vol. DAX ${r.fenetre_jours} j`} valeur={pct(r.vol_dax)} />
          <Chiffre libelle="Bêta / DAX" valeur={nombre(r.beta, 2)} />
          <Chiffre libelle="Corrélation / DAX" valeur={nombre(r.correlation, 2)} />
        </section>

        <section className="panneau conclusion">
          Volatilité de <strong>{pct(r.vol_action, 0)}</strong>, plus haute que <strong>{r.percentile} %</strong> des séances
          depuis 2020 et <strong>{nombre(r.vol_action / r.vol_dax, 1)} fois</strong> celle du DAX :{" "}
          {r.vol_action / r.vol_dax >= 2
            ? "le risque vient du titre lui-même."
            : "l'agitation concerne l'ensemble du marché."}
        </section>

        <div className="grille">
          <div className="colonne">
            <section className="panneau">
              <div className="panneau-titre">
                Volatilité {r.fenetre_jours} jours annualisée
                <div className="periodes">
                  {PERIODES.map((p) => (
                    <button key={p.code} className={p.code === periode ? "actif" : ""} onClick={() => setPeriode(p.code)}>
                      {p.code}
                    </button>
                  ))}
                </div>
              </div>
              <div className="panneau-corps">
                <div className="legende">
                  <span><i style={{ background: "var(--principal)" }} />Siemens Energy</span>
                  <span><i style={{ background: "var(--dax)" }} />DAX</span>
                  <span><i className="zone" />Épisodes au-dessus du P95</span>
                </div>
                <ResponsiveContainer width="100%" height={petitEcran ? 240 : 330}>
                  <LineChart data={serie} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="var(--grille)" />
                    {episodes
                      .filter((e) => e.fin >= debutPeriode)
                      .map((e) => (
                        <ReferenceArea key={e.debut} x1={e.debut < debutPeriode ? debutPeriode : e.debut} x2={e.fin}
                          fill="var(--extreme)" fillOpacity={0.08} ifOverflow="hidden" />
                      ))}
                    <XAxis dataKey="date" tickFormatter={moisAn} minTickGap={48} tickLine={false} axisLine={false}
                      tick={{ fontSize: 11 }} />
                    <YAxis tickFormatter={(v) => pct(v, 0)} tickLine={false} axisLine={false} width={50}
                      tick={{ fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                    <Tooltip content={<Infobulle format={(v) => pct(v)} />} />
                    <ReferenceLine y={r.seuil_eleve} stroke="var(--eleve)" strokeDasharray="3 3"
                      label={{ value: `P75 · ${pct(r.seuil_eleve, 0)}`, position: "insideTopLeft", fill: "var(--eleve)", fontSize: 10 }} />
                    <ReferenceLine y={r.seuil_extreme} stroke="var(--extreme)" strokeDasharray="3 3"
                      label={{ value: `P95 · ${pct(r.seuil_extreme, 0)}`, position: "insideTopLeft", fill: "var(--extreme)", fontSize: 10 }} />
                    <Line type="linear" dataKey="vol_action" name={r.action} stroke="var(--principal)"
                      strokeWidth={1.6} dot={false} isAnimationActive={false} />
                    <Line type="linear" dataKey="vol_dax" name="DAX" stroke="var(--dax)"
                      strokeWidth={1.2} dot={false} isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </section>

            <section className="panneau">
              <div className="panneau-titre">Cours de clôture ajusté (€)</div>
              <div className="panneau-corps">
                <ResponsiveContainer width="100%" height={petitEcran ? 170 : 200}>
                  <AreaChart data={serie} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="var(--grille)" />
                    <XAxis dataKey="date" tickFormatter={moisAn} minTickGap={48} tickLine={false} axisLine={false}
                      tick={{ fontSize: 11 }} />
                    <YAxis tickLine={false} axisLine={false} width={50} domain={["auto", "auto"]}
                      tick={{ fontSize: 11, fontFamily: "IBM Plex Mono" }} />
                    <Tooltip content={<Infobulle format={(v) => `${nombre(v, 2)} €`} />} />
                    <Area type="linear" dataKey="prix" name="Cours" stroke="var(--principal)" strokeWidth={1.4}
                      fill="var(--principal)" fillOpacity={0.06} isAnimationActive={false} />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </section>
          </div>

          <div className="colonne">
            <section className="panneau">
              <div className="panneau-titre">Épisodes au-dessus du P95</div>
              <table>
                <thead>
                  <tr><th>Début</th><th>Fin</th><th className="droite">Séances</th><th className="droite">Pic</th></tr>
                </thead>
                <tbody>
                  {episodes.map((e) => (
                    <tr key={e.debut}>
                      <td className="nombre">{dateFr(e.debut)}</td>
                      <td className="nombre">{dateFr(e.fin)}</td>
                      <td className="nombre droite">{e.seances}</td>
                      <td className="nombre droite">{pct(e.pic, 0)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section className="panneau">
              <div className="panneau-titre">Qualité des données</div>
              <table>
                <tbody>
                  <tr><td>Séances</td><td className="nombre droite">{q.nb_seances}</td></tr>
                  <tr><td>Valeurs manquantes</td><td className={`nombre droite ${q.valeurs_manquantes === 0 ? "ok" : ""}`}>{q.valeurs_manquantes}</td></tr>
                  <tr><td>Dates en double</td><td className={`nombre droite ${q.dates_en_double === 0 ? "ok" : ""}`}>{q.dates_en_double}</td></tr>
                  <tr><td>Dernière séance</td><td className="nombre droite">{dateFr(q.derniere_date)}</td></tr>
                  <tr><td>Variations &gt; 30 %</td><td className="nombre droite">{q.variations_extremes.map(dateFr).join(", ") || "—"}</td></tr>
                </tbody>
              </table>
            </section>
          </div>
        </div>

        <div className="pied">
          Volatilité : écart-type des rendements journaliers sur {r.fenetre_jours} séances × √252 · Seuils : percentiles 75 et 95 de l'historique depuis 2020 · Zones rouges : épisodes au-dessus du P95
        </div>
      </main>
    </>
  );
}
