import html
from pathlib import Path

import pandas as pd
import streamlit as st

from src.conversion import digits_to_words_in_text, words_to_digits_in_text
from src.detection import detect_numbers
from src.formats import convert_formats
from src.translation import translate_text
from src.verification import check_conservation

DOSSIER = Path(__file__).parent
LANGUES = {"fr": "Français", "en": "Anglais"}

st.set_page_config(page_title="Traduction et nombres", page_icon="🔢", layout="centered")

st.markdown("""
<style>
.stApp { background: #F5F6FA; }
.bandeau { background: linear-gradient(100deg, #7A8BC8, #96C3FF); color: white;
  padding: 28px 32px; border-radius: 18px; border: 3px solid #17151F; margin-bottom: 18px; }
.bandeau h1 { color: white; margin: 0; padding: 0; font-size: 1.8rem; }
.bandeau p { margin: 6px 0 0; }
.carte { background: white; color: #17151F; border: 3px solid #17151F;
  border-radius: 14px; padding: 16px 20px; margin-bottom: 12px; font-size: 1.1rem; }
.vert { background: #66CC66; } .orange { background: #FFD064; } .rouge { background: #FF7070; }
.stButton button { background: #7660E8; color: white; border: 3px solid #17151F;
  border-radius: 12px; font-weight: 700; }
.stButton button:hover { background: #5C47CC; color: white; border-color: #17151F; }
.stTextArea textarea { background: white; color: #17151F; }
</style>
<div class="bandeau">
  <h1>🔢 Traduction et conservation des nombres</h1>
  <p>Projet A33, équipe R&amp;R</p>
</div>
""", unsafe_allow_html=True)


def carte(contenu, couleur=""):
    st.markdown(f'<div class="carte {couleur}">{html.escape(contenu)}</div>',
                unsafe_allow_html=True)


def tableau_nombres(texte, langue):
    nombres = detect_numbers(texte, langue)
    if nombres:
        st.table([{"Texte": n["text"], "Valeur": str(n["value"]), "Type": n["kind"]}
                  for n in nombres])
    else:
        st.info("Aucun nombre détecté.")


def analyser(texte, source):
    if not texte.strip():
        st.warning("Écris d'abord une phrase.")
        return
    cible = "en" if source == "fr" else "fr"
    with st.spinner("Traduction en cours..."):
        traduction = translate_text(texte, source, cible)
    res = check_conservation(texte, traduction, source, cible)

    st.subheader("💬 Traduction")
    carte(traduction)

    if res["conserved"]:
        carte("✅ Tous les nombres sont conservés.", "vert")
    elif res["omitted"] or res["modified"]:
        carte("❌ Des nombres sont omis ou modifiés.", "rouge")
    else:
        carte("⚠️ Des nombres ont été ajoutés.", "orange")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("✅ Conservés", len(res["matched"]))
    c2.metric("🕳️ Omis", len(res["omitted"]))
    c3.metric("✏️ Modifiés", len(res["modified"]))
    c4.metric("➕ Ajoutés", len(res["added"]))

    for titre, cle in [("Omis", "omitted"), ("Ajoutés", "added")]:
        if res[cle]:
            st.write(f"{titre} : " + ", ".join(map(str, res[cle])))
    if res["modified"]:
        st.write("Modifiés : " + ", ".join(f"{a} devient {b}" for a, b in res["modified"]))

    st.subheader("🔎 Nombres dans le texte source")
    tableau_nombres(texte, source)
    st.subheader("🔎 Nombres dans la traduction")
    tableau_nombres(traduction, cible)


onglets = st.tabs(["💬 Analyser", "🔁 Convertir", "📚 Corpus", "📊 Résultats"])

with onglets[0]:
    source = st.radio("Langue source", list(LANGUES), format_func=LANGUES.get, horizontal=True)
    texte = st.text_area("Phrase", "La ville compte 1 250 000 habitants.")
    if st.button("🔎 Analyser", key="analyser"):
        analyser(texte, source)

with onglets[1]:
    st.caption("Utilise la phrase et la langue de l'onglet Analyser.")
    cible = "en" if source == "fr" else "fr"
    st.subheader("🌍 Format de la langue cible")
    carte(convert_formats(texte, source, cible))
    st.subheader("🔤 Chiffres vers lettres")
    carte(digits_to_words_in_text(texte, source))
    st.subheader("🔢 Lettres vers chiffres")
    carte(words_to_digits_in_text(texte, source))

with onglets[2]:
    corpus = pd.read_csv(DOSSIER / "data" / "corpus.csv", encoding="utf-8",
                         dtype=str, keep_default_na=False)
    i = st.selectbox("Phrase du corpus", corpus.index,
                     format_func=lambda k: f"{corpus.lang[k]} : {corpus.text[k]}")
    if st.button("🔎 Analyser", key="analyser_corpus"):
        analyser(corpus.text[i], corpus.lang[i])

with onglets[3]:
    fichiers = [("Résultats globaux", "results_summary.csv"),
                ("Résultats par type", "results_by_type.csv")]
    for titre, nom in fichiers:
        chemin = DOSSIER / "data" / nom
        st.subheader(titre)
        if chemin.exists():
            st.dataframe(pd.read_csv(chemin, encoding="utf-8"), hide_index=True)
        else:
            st.info("Fichier absent. Dans le terminal, lance : python -m src.evaluation")