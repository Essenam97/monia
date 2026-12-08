# MONIA – traducteur oral Waci ↔ français

**MONIA** construit un traducteur **entièrement oral** entre le **Waci** (langue gbe parlée au Bénin et au Togo, code ISO 639-3 `wci`) et le **français**, dans les deux sens :

- Waci parlé → français parlé
- français parlé → Waci parlé

L'utilisateur n'a rien à lire ni à écrire. Le produit sera **gratuit**, sans usage commercial. Les enregistrements restent **privés** pour protéger les locuteurs ; ils peuvent être partagés sur demande avec des chercheurs.

## Pourquoi

Le Waci n'a presque aucune ressource numérique : les grands modèles de Meta (MMS) ne savent ni le reconnaître ni le parler, et aucun jeu de données Waci ↔ français n'existe (voir [docs/recherche/etape1_recherche.md](docs/recherche/etape1_recherche.md)). Le corpus de MONIA sera, à notre connaissance, le premier du genre.

## Méthode

- **Données** : une phrase française écrite + la même phrase dite en Waci par un locuteur natif. Aucune écriture du Waci n'est demandée aux locuteurs.
- **Waci → français** : un modèle qui passe directement de la voix Waci au texte français, puis une synthèse vocale française existante.
- **Français → Waci** : reconnaissance vocale française existante (ex. Whisper), puis un modèle qui produit la voix Waci. Piste étudiée : utiliser une transcription automatique du Waci (Omnilingual ASR de Meta) comme texte intermédiaire. Détails : [docs/recherche/sans_ecriture_waci.md](docs/recherche/sans_ecriture_waci.md).

## Avancement

| Étape | État |
|---|---|
| 1. Recherche : modèles, données, licences | ✅ terminée |
| 2. Outil de collecte + première liste de 304 phrases | ✅ terminée |
| 3. Pilote : collecte avec 3 locuteurs, test de transcription automatique, premier entraînement | 🔄 en cours |
| 4. Collecte élargie, entraînements successifs | à venir |
| 5. Application gratuite pour téléphone | à venir |

Le journal de toutes les décisions est dans [docs/decisions.md](docs/decisions.md).

## Contenu du dépôt

- `corpus/phrases.csv` : phrases françaises à enregistrer (`id,theme,francais`)
- `docs/` : recherches, décisions, accord des locuteurs
- `entrainement/` : notebooks Google Colab (rangement des données, test d'Omnilingual ASR) et scripts
- Outil de collecte (application web, PC et iPhone) : https://monia-waci.github.io

Les enregistrements audio ne sont **pas** dans ce dépôt : ils restent privés et peuvent être partagés sur demande, sans aucun nom de personne, pour la recherche.

## Licence

- **Code** : licence [MIT](LICENSE).
- **Liste de phrases** : licence [CC BY-NC 4.0](LICENCE_DONNEES.md). **Enregistrements** : privés, partage sur demande pour la recherche (voir [LICENCE_DONNEES.md](LICENCE_DONNEES.md)).
- **Modèles entraînés** : ils suivront la licence du modèle de départ. Les licences des modèles et jeux de données utilisés sont listées dans [docs/decisions.md](docs/decisions.md).

---

## English summary

**MONIA** is building a fully **speech-to-speech translator between Waci** (a Gbe language of Benin and Togo, ISO 639-3 `wci`) **and French**, in both directions, for users who neither read nor write. Waci has almost no digital resources: Meta's MMS models do not cover it for ASR or TTS, and no Waci–French parallel data exists. MONIA collects pairs of *written French sentence + spoken Waci* from native speakers (no Waci writing required), using a web recording app with automatic upload. Planned models: Waci speech → French text (speech translation), and French text → Waci speech, possibly using Omnilingual ASR transcriptions as an intermediate representation. The project is free and non-commercial; recordings are kept private to protect speakers and may be shared with researchers on request. Code: MIT. Sentence list: CC BY-NC 4.0. Status: research and data-collection tooling done; pilot in progress.
