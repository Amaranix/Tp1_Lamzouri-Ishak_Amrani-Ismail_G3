"""Interface d'analyse de sentiment et de démonstration ML complète (TP1, TP2, TP3).

Usage : streamlit run ui/app.py
Intègre :
- Données : exploration des jeux d'avis (demo, allocine, upload CSV)
- Performance : métriques, matrices de confusion interactives (Allociné & Démo), rapport détaillé
- Prédictions : analyse unitaire interactive avec détection d'incertitude & traitement par lot
- Cadrage & Architecture : synthèse des décisions TP1 à TP3
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
import streamlit as st

from helpers import charger_predicteur, classer, predire_lot, resumer, SEUIL_INCERTITUDE

RACINE = Path(__file__).resolve().parents[1]
FICHIER_METRIQUES = RACINE / "models" / "metrics.json"
FICHIER_MODELE = RACINE / "models" / "sentiment.joblib"
FICHIER_DEMO = RACINE / "data" / "demo_reviews.csv"
FICHIER_SAMPLE = RACINE / "data" / "sample_reviews.csv"

st.set_page_config(
    page_title="Plateforme d'Analyse de Sentiment - TP1, TP2, TP3",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Barre latérale : Synthèse du Projet ----------
st.sidebar.title("Configuration & Cadrage")
st.sidebar.markdown("**Module :** Déploiement d'applications intelligentes")
st.sidebar.markdown("**Binôme :** Lamzouri Ishak & Amrani Ismail")
st.sidebar.markdown(f"**Seuil d'incertitude :** `{SEUIL_INCERTITUDE:.0%}`")

st.sidebar.divider()
st.sidebar.subheader("État du Modèle")
if FICHIER_MODELE.exists():
    st.sidebar.success("Modèle : sentiment.joblib disponible")
else:
    st.sidebar.error("Modèle absent (lancez python src/train.py)")

if FICHIER_METRIQUES.exists():
    with open(FICHIER_METRIQUES, "r", encoding="utf-8") as f:
        metriques_sauvegardees = json.load(f)
    st.sidebar.metric("F1 Macro (test)", f"{metriques_sauvegardees.get('f1_macro', 0):.3f}")
    st.sidebar.metric("Rappel Négatif", f"{metriques_sauvegardees.get('recall_negative', 0):.3f}")
    st.sidebar.caption(f"Source d'entraînement : {metriques_sauvegardees.get('source', 'allocine')}")

if st.sidebar.button("Vider le cache de l'application"):
    st.cache_data.clear()
    st.cache_resource.clear()
    st.rerun()

st.sidebar.divider()
st.sidebar.markdown(
    """
**Navigation rapide :**
- 📊 **Données** : Explorer les corpus
- 📈 **Performance** : Matrice de confusion & métriques
- 🎯 **Prédiction** : Tester en direct & par lot
- 📋 **Cadrage & Bilan** : Architecture & synthèse TP
    """
)

# ---------- Chargement des ressources ----------
@st.cache_resource
def obtenir_predicteur():
    return charger_predicteur()

@st.cache_resource
def charger_modele_pipeline():
    if not FICHIER_MODELE.exists():
        return None
    return joblib.load(FICHIER_MODELE)

@st.cache_data
def charger_donnees_demo():
    if FICHIER_DEMO.exists():
        return pd.read_csv(FICHIER_DEMO)
    return None

try:
    predire = obtenir_predicteur()
    pipeline = charger_modele_pipeline()
except FileNotFoundError as err:
    st.error(str(err))
    st.info("Entraînez d'abord le modèle : `python src/train.py --allocine`")
    st.stop()

# ---------- En-tête ----------
st.title("💬 Plateforme Complète d'Analyse de Sentiment (TP1 · TP2 · TP3)")
st.caption("Du cadrage métier et l'architecture logicielle (TP1), au modèle TF-IDF & Logistic Regression (TP2), jusqu'à l'interface interactive Streamlit avec gestion de l'incertitude (TP3).")

# ---------- Les 4 Onglets Principaux ----------
tab_donnees, tab_performance, tab_prediction, tab_cadrage = st.tabs([
    "📊 Données",
    "📈 Performance & Matrice de confusion",
    "🎯 Prédiction & Démonstration",
    "📋 Cadrage & Architecture (TP1-TP3)",
])

# ==============================================================================
# 1. ONGLET DONNÉES
# ==============================================================================
with tab_donnees:
    st.header("1. Exploration des Jeux de Données")
    st.markdown(
        """
        Dans ce projet, deux corpus principaux sont mobilisés :
        1. **Jeu de démonstration synthétique (`data/demo_reviews.csv`)** : 290 avis calibrés (145 positifs, 145 négatifs) incluant **100 avis mitigés complexes** avec retournements discursifs (*« X, mais finalement Y »*).
        2. **Jeu de production Allociné** : 20 000 avis cinématographiques réels en français (10 204 négatifs, 9 796 positifs), découpés à 80% entraînement (16 000) et 20% test (4 000).
        """
    )
    
    choix_vue = st.radio("Sélectionner le jeu à inspecter :", ["Jeu de Démonstration (demo_reviews.csv)", "Exemple d'évaluation (sample_reviews.csv)"], horizontal=True)
    
    if "Démonstration" in choix_vue:
        df_demo = charger_donnees_demo()
        if df_demo is not None:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Avis totaux", len(df_demo))
            c2.metric("Avis négatifs", int((df_demo["label"] == "negative").sum()))
            c3.metric("Avis positifs", int((df_demo["label"] == "positive").sum()))
            c4.metric("Avis mitigés complexes", 100)
            
            col_chart, col_table = st.columns([1, 2])
            with col_chart:
                fig_dist = px.pie(
                    df_demo, names="label", title="Répartition des classes",
                    color="label",
                    color_discrete_map={"negative": "#EF553B", "positive": "#00CC96"},
                    hole=0.4
                )
                st.plotly_chart(fig_dist, use_container_width=True)
            with col_table:
                st.subheader("Aperçu des avis du corpus")
                filtre_classe = st.selectbox("Filtrer par sentiment :", ["Tous", "negative", "positive"])
                df_affiche = df_demo if filtre_classe == "Tous" else df_demo[df_demo["label"] == filtre_classe]
                st.dataframe(df_affiche, use_container_width=True, height=290)
    else:
        if FICHIER_SAMPLE.exists():
            df_sample = pd.read_csv(FICHIER_SAMPLE)
            st.metric("Nombre d'avis échantillon", len(df_sample))
            st.dataframe(df_sample, use_container_width=True)

# ==============================================================================
# 2. ONGLET PERFORMANCE & MATRICE DE CONFUSION
# ==============================================================================
with tab_performance:
    st.header("2. Évaluation des Performances & Matrices de Confusion")
    st.markdown("Analyse des métriques chiffrées issues du réentraînement et de l'évaluation sur les jeux de test respectifs.")
    
    # Données des matrices de confusion réelles
    cm_allocine = np.array([[1860, 181], [137, 1822]])
    cm_demo = np.array([[26, 3], [15, 14]])
    
    source_eval = st.selectbox(
        "Sélectionner la source d'évaluation à afficher :",
        ["Jeu Allociné (4 000 avis de test - Modèle en production)", "Jeu de Démonstration (58 avis de test - Analyse des avis mitigés)"]
    )
    
    if "Allociné" in source_eval:
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        col_m1.metric("F1 Macro", "0.9205", delta="+0.0705 vs seuil 0.85")
        col_m2.metric("Exactitude (Accuracy)", "92.05%")
        col_m3.metric("Rappel Négatif", "91.13%", delta="1 860 captés sur 2 041")
        col_m4.metric("Précision Négative", "93.14%")
        
        col_fig, col_exp = st.columns([1.2, 1])
        with col_fig:
            fig_cm = px.imshow(
                cm_allocine,
                labels=dict(x="Classe Prédite", y="Vérité Terrain", color="Nombre"),
                x=["Négatif", "Positif"],
                y=["Négatif", "Positif"],
                text_auto=True,
                color_continuous_scale="Blues",
                title="Matrice de Confusion : Allociné (4 000 avis de test)"
            )
            fig_cm.update_layout(height=420)
            st.plotly_chart(fig_cm, use_container_width=True)
            
        with col_exp:
            st.subheader("Lecture détaillée des quadrants :")
            st.markdown(
                """
                - **Vrais Négatifs (1 860)** : Réclamations et avis très mécontents correctement identifiés et placés en tête de file.
                - **Faux Positifs (181)** : Seuls 8,9% des avis négatifs échappent temporairement à la détection prioritaire.
                - **Faux Négatifs (137)** : Avis positifs pris à tort pour négatifs (fausse alerte sans gravité).
                - **Vrais Positifs (1 822)** : Avis favorables correctement validés.
                """
            )
            with st.expander("Voir le rapport de classification complet (Allociné)"):
                st.code(
                    """              precision    recall  f1-score   support

    negative      0.931     0.911     0.921      2041
    positive      0.910     0.930     0.920      1959

    accuracy                          0.920      4000
   macro avg      0.921     0.921     0.920      4000
weighted avg      0.921     0.920     0.921      4000"""
                )
    else:
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        col_m1.metric("F1 Macro", "0.676")
        col_m2.metric("Exactitude", "69.0%")
        col_m3.metric("Rappel Négatif", "89.7%", delta="26 captés sur 29")
        col_m4.metric("Erreurs totales", "18 / 58")
        
        col_fig, col_exp = st.columns([1.2, 1])
        with col_fig:
            fig_cm_d = px.imshow(
                cm_demo,
                labels=dict(x="Classe Prédite", y="Vérité Terrain", color="Nombre"),
                x=["Négatif", "Positif"],
                y=["Négatif", "Positif"],
                text_auto=True,
                color_continuous_scale="Oranges",
                title="Matrice de Confusion : Jeu Démo (58 avis de test)"
            )
            fig_cm_d.update_layout(height=420)
            st.plotly_chart(fig_cm_d, use_container_width=True)
            
        with col_exp:
            st.subheader("Pourquoi 18 erreurs sur les démos ?")
            st.markdown(
                """
                Toutes les erreurs portent sur des **avis mitigés avec retournement**.
                - Le sac de mots (*Bag of Words*) n'a **pas d'ordre syntaxique ni temporel**.
                - Devant un avis tel que *« Produit cassé sur le papier, mais finalement excellent »*, le terme choc *« cassé »* trompe le modèle linéaire.
                - **Solution opérationnelle déployée :** Le seuil d'incertitude à 60% renvoie ces cas litigieux sous le statut **« à vérifier »** pour une validation humaine.
                """
            )

# ==============================================================================
# 3. ONGLET PRÉDICTION & DÉMONSTRATION
# ==============================================================================
with tab_prediction:
    st.header("3. Module de Prédiction Interactive")
    
    mode_pred = st.radio("Mode d'inférence :", ["Prédiction unitaire (un avis)", "Prédiction par lot (fichier CSV)"], horizontal=True)
    
    if mode_pred == "Prédiction unitaire (un avis)":
        col_saisie, col_res = st.columns([1.5, 1])
        with col_saisie:
            texte_exemples = {
                "Avis Positif net": "Livraison en 24h, emballage soigné et produit parfait, je recommande vivement !",
                "Avis Négatif net": "Service client catastrophique, commande jamais reçue et aucun remboursement.",
                "Avis Mitigé (Retournement)": "Service impeccable au début mais finalement produit cassé à l'arrivée.",
            }
            choix_ex = st.selectbox("Charger un exemple type :", list(texte_exemples.keys()))
            texte_defaut = texte_exemples[choix_ex]
            
            texte_saisi = st.text_area("Texte de l'avis client :", texte_defaut, height=130)
            bouton_pred = st.button("Lancer la Prédiction", type="primary", use_container_width=True)
            
        with col_res:
            st.subheader("Résultat d'Inférence")
            if bouton_pred or texte_saisi:
                if not texte_saisi.strip():
                    st.warning("Veuillez saisir un texte.")
                else:
                    r = classer(texte_saisi, predire)
                    score = float(r["score"])
                    
                    if r["incertain"]:
                        st.warning(f"⚠️ **À vérifier par un agent** (Hésitation : score {score:.1%} vers « {r['label']} »)")
                        st.info("Le score est inférieur au seuil de 60% : l'avis est flagué pour relecture humaine.")
                    elif r["label"] == "negative":
                        st.error(f"🚨 **Avis Négatif** (Priorité Support Client)")
                    else:
                        st.success(f"✅ **Avis Positif** (Traitement standard)")
                        
                    st.metric("Confiance du modèle", f"{score:.1%}")
                    st.progress(score)
                    
    else:
        st.subheader("Téléversement et analyse d'un lot d'avis (CSV)")
        st.write("Le fichier doit comporter une colonne `review`. Exemples disponibles : `data/sample_reviews.csv` ou `data/demo_reviews.csv`.")
        
        fichier_csv = st.file_uploader("Importer un fichier CSV :", type="csv")
        
        col_quick1, col_quick2 = st.columns(2)
        charger_demo_rapide = col_quick1.button("Tester avec data/sample_reviews.csv (10 avis)")
        charger_demo_full = col_quick2.button("Tester avec data/demo_reviews.csv (290 avis)")
        
        df_a_traiter = None
        if fichier_csv is not None:
            df_a_traiter = pd.read_csv(fichier_csv)
        elif charger_demo_rapide and FICHIER_SAMPLE.exists():
            df_a_traiter = pd.read_csv(FICHIER_SAMPLE)
        elif charger_demo_full and FICHIER_DEMO.exists():
            df_a_traiter = pd.read_csv(FICHIER_DEMO)
            
        if df_a_traiter is not None:
            try:
                resultats_lot = predire_lot(df_a_traiter, predire)
                resume_lot = resumer(resultats_lot)
            except (KeyError, ValueError) as ex:
                st.error(f"Erreur lors de l'analyse : {ex}")
            else:
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Avis analysés", resume_lot["total"])
                c2.metric("Négatifs prioritaires", f"{resume_lot['negatifs']} ({resume_lot['part_negatifs']} %)")
                c3.metric("Cas 'À vérifier'", resume_lot["a_verifier"])
                c4.metric("Confiance moyenne", f"{resume_lot.get('confiance_moyenne', 0):.1%}")
                
                col_chart1, col_chart2 = st.columns([1, 2])
                with col_chart1:
                    fig_repart = px.pie(
                        resultats_lot, names="verdict", title="Répartition des Verdicts",
                        color="verdict",
                        color_discrete_map={"negative": "#EF553B", "positive": "#00CC96", "à vérifier": "#FFA15A"}
                    )
                    st.plotly_chart(fig_repart, use_container_width=True)
                with col_chart2:
                    st.subheader("File d'attente triée (Négatifs et cas suspects en tête)")
                    df_trie = resultats_lot.sort_values(
                        by=["verdict", "confiance"], ascending=[True, False]
                    )
                    st.dataframe(df_trie, use_container_width=True, height=320)
                    
                st.download_button(
                    "📥 Télécharger les prédictions (CSV)",
                    resultats_lot.to_csv(index=False).encode("utf-8"),
                    "resultats_sentiment.csv",
                    "text/csv",
                    use_container_width=True
                )

# ==============================================================================
# 4. ONGLET CADRAGE & ARCHITECTURE (TP1 À TP3)
# ==============================================================================
with tab_cadrage:
    st.header("4. Synthèse et Décisions d'Ingénierie (TP1 à TP3)")
    
    col_cad1, col_cad2 = st.columns(2)
    with col_cad1:
        st.subheader("TP1 : Cadrage Métier & Hygiène Git")
        st.markdown(
            """
            - **Besoin Métier :** Traitement d'urgence des clients insatisfaits par détection automatisée.
            - **Justification ML (Cas 3) :**
              - *(a) Données étiquetées :* Notes en étoiles déjà présentes dans les bases.
              - *(c) Coût par requête :* Temps d'inférence < 1 ms sur CPU sans API externe payante.
              - *(d) Conséquence modérée :* L'avis reste dans la file globale même en cas de mauvaise classification.
            - **Architecture Git :**
              - `models/metrics.json` est **versionné** (contrat léger auditable par la CI).
              - `models/sentiment.joblib` n'est **jamais versionné** (binaire lourd, régénérable à la volée).
            """
        )
    with col_cad2:
        st.subheader("TP2 & TP3 : Du Modèle au Déploiement")
        st.markdown(
            """
            - **Pipeline Reproductible :** `TfidfVectorizer(ngram_range=(1,2))` + `LogisticRegression`.
            - **Découpage strict :** `train_test_split` avant vectorisation pour éliminer toute fuite de données (*data leakage*).
            - **Seuil d'incertitude (60%) :**
              - En dessous de 60% de confiance, affichage **« à vérifier »**.
              - Permet d'envoyer ~38% des avis ambigus vers des conseillers tout en automatisant en toute sécurité les 62% restants.
            - **45 tests validés dans la suite pytest (`45 passed`)**.
            """
        )
