# MONIA – dossier `entrainement`

Ce dossier contient les notebooks Google Colab (le calcul se fait chez Google, pas sur le PC) et les petits
scripts qui préparent les données.

| Fichier | À quoi il sert | GPU ? |
|---|---|---|
| `00_ranger_les_enregistrements.ipynb` | Range les enregistrements reçus dans Drive au format du projet et écrit un rapport de contrôle | Non |
| `01_test_omnilingual_waci.ipynb` | Teste si le modèle Omnilingual ASR de Meta écrit le Waci de façon stable | Oui (T4 gratuit) |
| `02_pilote_waci_vers_francais.ipynb` | **Pilote** : Waci parlé → Omnilingual ASR → Waci écrit → NLLB-200 affiné → français écrit ; mesure avant/après, tableau d'écoute, modèle rangé dans le Drive | Oui (T4 gratuit) |
| `importer_depuis_drive.py` | Sur le PC : copie les données rangées (téléchargées depuis Drive) dans `MONIA\enregistrements\` et écrit `docs\controle_donnees.md` | – |
| `stabilite.py` | Fonctions de choix des enregistrements et de mesure de stabilité (utilisées par le notebook 01) | – |
| `pilote.py` | Fonctions du notebook 02 : contrôle, cache des transcriptions, nettoyage du Waci écrit, découpage entraînement / test | – |
| `transcrire_omnilingual.py`, `traduction_nllb.py` | Programmes recopiés dans Colab par les notebooks 01 et 02 (transcription ; traduction et affinage NLLB) | – |
| `construire_notebooks.py`, `tests\` | Pour l'ingénieur seulement (fabrique les notebooks, vérifie le code). Le porteur n'y touche pas. | – |

---

## 1. Ouvrir un notebook dans Colab

### Le plus simple : lien direct (notebook 02)

Cliquez sur ce lien (Chrome ou Edge), connecté au **compte Google qui reçoit les enregistrements** :

**https://colab.research.google.com/github/Essenam97/monia/blob/main/entrainement/02_pilote_waci_vers_francais.ipynb**

Le lien ne marche que si le fichier a été envoyé sur GitHub (dépôt `Essenam97/monia`). Sinon, utilisez la méthode
ci-dessous. Pour garder vos réglages, faites ensuite **Fichier → Enregistrer une copie dans Drive**.

### Depuis le PC (importer le fichier)


1. Ouvrez Google Chrome (ou Edge) et allez sur **https://colab.research.google.com**.
2. Si besoin, cliquez **Se connecter** en haut à droite et choisissez **le compte Google qui reçoit les
   enregistrements** (celui où se trouvent `MONIA_enregistrements` et `MONIA_suivi`).
3. Une fenêtre « Ouvrir un notebook » s'affiche. Cliquez sur l'onglet **Importer** (à droite).
   (Si la fenêtre n'apparaît pas : menu **Fichier → Importer le notebook**.)
4. Cliquez **Parcourir**, allez dans `C:\Users\HP\Desktop\MONIA\entrainement\`, choisissez le fichier
   (par exemple `01_test_omnilingual_waci.ipynb`), puis **Ouvrir**.
5. Le notebook s'ouvre. Colab en garde une copie dans votre Drive, dossier **Colab Notebooks**.
   La prochaine fois, vous pourrez l'ouvrir depuis **Fichier → Ouvrir un notebook → Google Drive**.

> Si l'ingénieur vous envoie une nouvelle version du notebook, refaites les étapes 3 et 4 (importer à nouveau).

## 2. Choisir le GPU T4 gratuit (notebooks 01 et 02)

1. Menu **Exécution** (en haut) → **Modifier le type d'exécution**.
2. Sous « Accélérateur matériel », cliquez **T4 GPU**.
3. Cliquez **Enregistrer**.

Les notebooks 01 et 02 demandent déjà la T4 tout seuls, mais vérifiez quand même.
Pour le notebook 00, laissez **CPU** (pas besoin de GPU : ça économise votre quota gratuit).

Si Colab affiche « Impossible de se connecter à un backend GPU » : le quota gratuit du jour est épuisé.
Réessayez plus tard (souvent le lendemain). Cela ne coûte rien.

## 3. Lancer le notebook

1. Menu **Exécution → Tout exécuter** (ou touches **Ctrl + F9**).
2. Si Colab dit « Avertissement : ce notebook n'a pas été créé par Google » → cliquez **Exécuter quand même**.
3. **Autorisation Google Drive** : une fenêtre demande « Autoriser ce notebook à accéder à vos fichiers Google Drive ? »
   → **Se connecter à Google Drive** → choisissez votre compte → cochez tout si on vous le demande → **Continuer / Autoriser**.
4. **Autorisation Google Sheets** (lecture de la feuille `MONIA_suivi`) : une 2e fenêtre → **Autoriser** → même compte → **Autoriser**.
5. **Notebook 01 seulement** : l'installation (étape 3) dure 5 à 10 minutes. Vous n'avez **rien à choisir** :
   - avec le Python actuel de Colab (3.13 ou plus récent), le notebook installe un Python 3.12 séparé et
     **continue tout seul, sans redémarrage** ;
   - si un jour Colab revient à Python 3.12 ou moins, la session **redémarre toute seule** après l'installation
     (Colab peut afficher « Votre session a planté » : c'est **normal et voulu**). Faites alors une 2e fois
     **Exécution → Tout exécuter** ; l'installation est sautée et il faudra redonner les deux autorisations (points 3 et 4).
6. Attendez. Une cellule en cours a un rond qui tourne à gauche ; une cellule finie a une coche verte.
   Ne fermez pas l'onglet pendant le calcul (vous pouvez faire autre chose sur le PC).
7. Si une cellule affiche une erreur en rouge : faites une capture d'écran du message et envoyez-la à l'ingénieur.
   Pour le notebook 02 : menu **Fichier → Télécharger → Télécharger le fichier .ipynb** et envoyez ce fichier
   (il contient tous les messages).

### Si la mémoire manque pendant « Étape 9 – Charger le modèle et transcrire » (notebook 01)

En général, rien à faire : le notebook passe tout seul au modèle plus petit `omniASR_LLM_300M_v2`.
Seulement si Colab affiche « Votre session a planté après avoir utilisé toute la RAM disponible » :
dans la cellule de l'étape 9, remplacez `omniASR_LLM_1B_v2` par `omniASR_LLM_300M_v2`,
puis **Exécution → Tout exécuter**.

## 3 bis. Valider les personnes (fichier `locuteurs_valides.txt`)

Pourquoi : n'importe qui pourrait envoyer de faux enregistrements à votre Drive. Les notebooks 00, 01, 02 et
`importer_depuis_drive.py` ne gardent donc **que les personnes que vous avez reconnues**, écrites dans
**Mon Drive → MONIA_resultats → locuteurs_valides.txt** (un code par ligne, par exemple `L3VFQ`).
Le code est celui de la **personne** : il vaut pour son téléphone et pour son PC. Une ligne qui commence par `#`
est ignorée. Les accords enregistrés ne servent jamais à l'entraînement.

**La 1re fois** (ou si le fichier a été effacé), le notebook crée ce fichier avec tous les codes actuels
**désactivés** (un `#` devant chaque code), puis s'arrête avec le message « ARRÊT VOULU ». Ce n'est pas une panne.

Pour activer les codes, sans quitter Colab :

1. Dans la barre de gauche de Colab, cliquez sur l'icône **Dossier** (Fichiers).
2. Ouvrez `drive` → `MyDrive` → `MONIA_resultats` (cliquez sur le petit triangle devant chaque dossier).
3. **Double-cliquez** sur `locuteurs_valides.txt` : il s'ouvre dans un panneau à droite.
4. Pour chaque code que vous **reconnaissez** (une personne que vous avez invitée et dont vous avez écouté
   l'accord), effacez le `#` et l'espace au début de la ligne. Exemple : `# L3VFQ   (304 prises, 1re le 2026-12-01)`
   devient `L3VFQ   (304 prises, 1re le 2026-12-01)`. **Laissez le `#`** devant les codes que vous ne connaissez pas.
5. Faites **Ctrl + S** pour enregistrer, puis **Exécution → Tout exécuter**.

Autre façon, depuis https://drive.google.com (Drive ne sait pas modifier un `.txt` directement) : clic droit
sur `locuteurs_valides.txt` → **Télécharger** ; ouvrez-le avec le **Bloc-notes**, enlevez les `#`, enregistrez ;
puis glissez le fichier dans le dossier `MONIA_resultats` de Drive et choisissez **remplacer** le fichier existant
(pas « conserver les deux » : un fichier `locuteurs_valides (1).txt` serait ignoré).

**Ensuite**, à chaque passage, un code inconnu (absent de la liste) est affiché avec son nombre de prises et la date
de sa 1re prise, et ses enregistrements sont **ignorés** (jamais supprimés). Si vous le reconnaissez, ajoutez son
code sur une nouvelle ligne du fichier, puis relancez. Pour retirer une personne, remettez un `#` devant son code.

Sur le PC, `importer_depuis_drive.py` utilise la copie de cette liste que le notebook 00 met dans `MONIA_donnees`
(elle arrive avec le zip) et la garde dans `enregistrements\locuteurs_valides.txt`. **La liste du Drive fait foi** :
modifiez-la dans Drive, relancez le notebook 00, puis retéléchargez `MONIA_donnees`.

## 4. Où trouver les résultats

Allez sur **https://drive.google.com** → **Mon Drive**.

| Dossier | Contenu |
|---|---|
| `MONIA_donnees/enregistrements/` | Enregistrements rangés (notebook 00) : `<code_locuteur>/<id>.wav`, `<id>_v2.wav`, `_rejetes/`, `locuteurs.csv` (sans surnom), `journal_rangement.csv` |
| `MONIA_donnees/controle_donnees.md` | Rapport de contrôle (fichiers vides, trop courts, silences, mauvais format, fichiers manquants) |
| `MONIA_resultats/locuteurs_valides.txt` | **Vous le remplissez** : codes des personnes validées (partie 3 bis). Copie dans `MONIA_donnees/` (notebook 00) |
| `MONIA_resultats/test_omnilingual.csv` | Tableau du test : id, phrase française, locuteur, transcription automatique (notebook 01) |
| `MONIA_resultats/stabilite_phrases.csv` | Même phrase, personnes différentes : ressemblance des transcriptions (0 à 1) |
| `MONIA_resultats/mots_recurrents.csv` | Mots français (« eau », « marché »…) et suites de lettres Waci qui reviennent |
| `MONIA_resultats/controle_donnees_pilote.md` | Contrôle des fichiers utilisés par le pilote (notebook 02) |
| `MONIA_resultats/transcriptions_waci.csv` | **Cache** : Waci écrit par Omnilingual pour chaque prise (notebook 02 n'ajoute que les nouvelles) |
| `MONIA_resultats/decoupage_test.csv` | Numéros des phrases du **test** (jamais montrées au modèle) et personne mise de côté |
| `MONIA_resultats/pilote_scores.csv` | Historique des scores BLEU / chrF avant et après affinage |
| `MONIA_resultats/pilote_traductions_<date>.csv` | Test : phrase attendue, Waci écrit, traduction avant / après, colonne `jugement_porteur` |
| `MONIA_modeles/nllb600M_waci_fr_<date>/` | Modèle affiné (~1,2 Go) + `INFO_MODELE.md` (licence CC-BY-NC 4.0, réglages, scores) |

Pour lire un `.csv` : double-clic dessus dans Drive, puis en haut **Ouvrir avec → Google Sheets**.
Chaque nouveau passage garde aussi une copie datée (ex. `test_omnilingual_20261206_1530.csv`).

Pour **écouter** un enregistrement à côté de sa transcription : dans le notebook 01, étapes 12 et 13.

## 5. Copier les données rangées sur le PC (facultatif)

À faire après le notebook 00, quand vous voulez une copie sur le PC (sauvegarde, contrôle).

1. Sur **https://drive.google.com**, faites un **clic droit** sur le dossier `MONIA_donnees` → **Télécharger**.
   Google prépare un fichier `.zip` (parfois plusieurs s'il y a beaucoup de données) qui arrive dans
   **Téléchargements**.
2. Ouvrez **PowerShell** (touche Windows, tapez `PowerShell`, Entrée) et tapez :

```powershell
cd C:\Users\HP\Desktop\MONIA
python entrainement\importer_depuis_drive.py (Get-ChildItem "$env:USERPROFILE\Downloads\MONIA_donnees-*.zip" | Where-Object LastWriteTime -gt (Get-Date).AddHours(-3)).FullName
```

   (Cette commande prend les zips `MONIA_donnees` téléchargés dans les 3 dernières heures.)
3. Le script copie les nouveaux fichiers dans `C:\Users\HP\Desktop\MONIA\enregistrements\`, **sans jamais
   écraser ni supprimer** un fichier existant, puis écrit le rapport `docs\controle_donnees.md`.
   S'il écrit « CONFLIT », rien n'a été touché : prévenez l'ingénieur.
   S'il écrit « ARRÊT VOULU » : la liste des personnes validées manque, voir la partie 3 bis.
   Seules les personnes de cette liste sont copiées.

Pour refaire seulement le contrôle des fichiers déjà sur le PC :

```powershell
cd C:\Users\HP\Desktop\MONIA
python entrainement\importer_depuis_drive.py --controle-seul
```

Aucune bibliothèque à installer : le script n'utilise que Python (déjà présent sur le PC).

### Pourquoi le rangement se fait dans Colab et pas sur le PC

- Colab lit directement la feuille `MONIA_suivi` : le **statut** (active / rejetee) est toujours le plus récent.
- Pas besoin de télécharger la feuille sur le PC, donc les **surnoms (privés) ne quittent jamais Google** ;
  seules 5 colonnes publiques sont recopiées dans `locuteurs.csv`.
- Rien à installer sur le PC, et les notebooks d'entraînement liront les données directement dans Drive.

---

## 6. Durée et coût estimés

| Notebook | Matériel | Durée estimée | Coût |
|---|---|---|---|
| 00 – ranger et contrôler | Colab gratuit, CPU | 5 à 15 min (≈ 1 s par nouveau fichier) | 0 € |
| 01 – test Omnilingual (50 enregistrements) | Colab gratuit, GPU T4 | 25 à 40 min au total : installation 5–8 min, téléchargement + chargement du modèle 5–10 min, transcription 3–10 min, comparaison CTC facultative 3–6 min | 0 € |
| 02 – pilote Waci → français (100 à 300 phrases) | Colab gratuit, GPU T4 | 1re fois : 40 à 70 min (contrôle 3–10, installation Omnilingual 5–10, téléchargement du modèle + transcription 15–30, NLLB : chargement 2–5, mesure avant 1–3, affinage 3–10, mesure après 1–3, sauvegarde 2–5). Fois suivantes (transcriptions en cache) : 15 à 25 min | 0 € |

Ce sont des **estimations** (le calcul sur T4 n'a pas pu être mesuré ici) ; le notebook affiche le temps réel.

### Et si le modèle gratuit ne suffit pas ? (NE RIEN PAYER sans accord du porteur)

Le seul score publié par Meta sur le Waci (22,7 % d'erreurs de lettres) concerne le **gros modèle
`omniASR_LLM_7B_v2`**, qui demande ~17 Go de mémoire GPU : il **ne tient pas** sur la T4 gratuite (15 Go).
Pour le tester il faudrait louer un GPU de 24 Go ou plus. Prix relevés le 5 décembre 2026 sur
https://www.runpod.io/pricing (à l'heure) : RTX 3090 24 Go 0,22 à 0,50 $ ; L4 24 Go 0,44 à 0,69 $ ;
RTX 4090 24 Go 0,34 à 0,89 $. Estimation : **environ 1 heure** suffit (téléchargement du modèle de 30 Go + 50
transcriptions), soit **moins de 1 dollar US**. Cela demanderait un compte payant et une adaptation du notebook :
**seulement si le porteur le décide**.

## 7. Modèles et licences utilisés

| Outil | Rôle | Licence |
|---|---|---|
| Omnilingual ASR (Meta) : `omniASR_LLM_1B_v2` (principal), `omniASR_LLM_300M_v2` (secours), `omniASR_CTC_1B_v2` (comparaison) | transcription automatique du Waci (`wci_Latn`) | Apache 2.0 ([dépôt](https://github.com/facebookresearch/omnilingual-asr)) |
| fairseq2 | bibliothèque utilisée par Omnilingual ASR | MIT |
| PyTorch 2.8.0 | calcul sur GPU | BSD-3-Clause |
| gspread | lecture de la feuille Google | MIT |
| NLLB-200 `facebook/nllb-200-distilled-600M` (Meta) | traduction Waci écrit → français, affiné dans le notebook 02 (code source `ewe_Latn`) | **CC-BY-NC 4.0** ([fiche](https://huggingface.co/facebook/nllb-200-distilled-600M)) ; le modèle affiné garde cette licence |
| transformers (Hugging Face) | chargement et affinage de NLLB | Apache 2.0 |
| sacrebleu | scores BLEU et chrF | Apache-2.0 ([dépôt](https://github.com/mjpost/sacrebleu)) |

## 8. Pour l'ingénieur

- Les parties « OUTILS » de `importer_depuis_drive.py` et `stabilite.py` sont recopiées dans les notebooks par
  `python entrainement\construire_notebooks.py`, qui vérifie aussi le JSON et la syntaxe de chaque cellule.
  **Modifier les `.py`, puis relancer ce script** — ne pas modifier les `.ipynb` à la main.
- Tests (faux fichiers WAV dans un dossier temporaire, sans Internet) :
  `python -m unittest discover -s entrainement\tests` (outils, transcription avec faux modèle, pilote,
  liste des personnes validées).
- Liste blanche : `appliquer_liste_valides()` (partie OUTILS de `importer_depuis_drive.py`), cellule
  `VALIDER_PERSONNES` de `construire_notebooks.py` (étapes 3 bis / 6 bis / 5 bis des notebooks 00 / 01 / 02).
- `transcrire_omnilingual.py` et `traduction_nllb.py` sont recopiés tels quels dans les notebooks (cellules `%%writefile`).
- Notebook 02 : la partie « OUTILS » de `pilote.py` est recopiée avec celle de `importer_depuis_drive.py`.
