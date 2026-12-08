# -*- coding: utf-8 -*-
r"""
Fabrique les notebooks Colab à partir des modules testés sur le PC.
(Outil pour les développeurs : le porteur n'a PAS besoin de lancer ce fichier.)

    python entrainement\construire_notebooks.py

- recopie la partie « OUTILS » de importer_depuis_drive.py et stabilite.py dans les notebooks ;
- vérifie que le JSON est valide et que chaque cellule de code est du Python correct
  (les lignes « ! » et « % » propres à Colab sont remplacées par « pass » pour la vérification).
"""
import json
import os
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
URL_PHRASES = 'https://raw.githubusercontent.com/Essenam97/-monia-collecte/main/data/phrases.csv'


def outils(nom_module):
    """Lignes d'import + partie entre « # OUTILS » et « # FIN DES OUTILS » du module."""
    with open(os.path.join(ICI, nom_module), encoding='utf-8') as f:
        lignes = f.read().split('\n')
    debut = next(i for i, l in enumerate(lignes) if l.startswith('# OUTILS'))
    fin = next(i for i, l in enumerate(lignes) if l.startswith('# FIN DES OUTILS'))
    imports = [l for l in lignes[:debut] if l.startswith('import ') or l.startswith('from ')]
    corps = lignes[debut + 2:fin - 1]
    return imports, corps


def cellule_outils(titre, modules=('importer_depuis_drive.py', 'stabilite.py')):
    imports, corps = [], []
    for m in modules:
        i, c = outils(m)
        imports += [x for x in i if x not in imports]
        corps += ['', '# ---------- copie de entrainement/%s (partie OUTILS) ----------' % m] + c
    entete = ['# %s' % titre,
              '# Durée : moins d\'une seconde. Rien à modifier ici.',
              '# (Code copié automatiquement depuis les fichiers du projet, testé sur le PC.)']
    return '\n'.join(entete + imports + corps).rstrip() + '\n'


def md(texte):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': texte.strip('\n')}


def code(texte):
    return {'cell_type': 'code', 'metadata': {}, 'execution_count': None, 'outputs': [],
            'source': texte.strip('\n')}


def notebook(cellules, gpu):
    meta = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3'},
            'language_info': {'name': 'python'},
            'colab': {'provenance': []}}
    if gpu:
        meta['accelerator'] = 'GPU'
        meta['colab']['gpuType'] = 'T4'
    for c in cellules:
        lignes = c['source'].split('\n')
        c['source'] = [l + '\n' for l in lignes[:-1]] + [lignes[-1]]
    return {'nbformat': 4, 'nbformat_minor': 0, 'metadata': meta, 'cells': cellules}


# ======================================================================================
# Cellules communes
# ======================================================================================

MONTER_DRIVE = r'''
# Ce que fait cette cellule : relie ce notebook à VOTRE Google Drive (dossier /content/drive/MyDrive).
# Durée : environ 30 secondes + vos clics d'autorisation.
from google.colab import drive
drive.mount('/content/drive')
import os
MON_DRIVE = '/content/drive/MyDrive'
DOSSIER_SOURCE = os.path.join(MON_DRIVE, 'MONIA_enregistrements')
if os.path.isdir(DOSSIER_SOURCE):
    print('OK : dossier MONIA_enregistrements trouvé,', len(os.listdir(DOSSIER_SOURCE)), 'sous-dossier(s) de locuteurs.')
else:
    print("PROBLÈME : le dossier MONIA_enregistrements n'est pas à la racine de « Mon Drive ».")
    print("Vérifiez que vous avez autorisé le bon compte Google (celui qui reçoit les enregistrements).")
'''

LIRE_FEUILLE = r'''
# Ce que fait cette cellule : lit la feuille Google « MONIA_suivi » (onglets « prises » et « locuteurs »).
# Durée : environ 30 secondes + vos clics d'autorisation.
# IMPORTANT : la colonne « surnom » est PRIVÉE. On ne garde de l'onglet « locuteurs » que
# code, appareil, sexe, tranche_age, region, consentement. Le surnom n'est ni affiché ni enregistré.
from google.colab import auth
auth.authenticate_user()
import gspread
from google.auth import default
identifiants, _ = default()
gc = gspread.authorize(identifiants)

# Si la feuille n'est pas trouvée par son nom, collez son adresse entre les guillemets ci-dessous.
ADRESSE_FEUILLE = ''
classeur = gc.open_by_url(ADRESSE_FEUILLE) if ADRESSE_FEUILLE else gc.open('MONIA_suivi')

# get_all_values() : tout en texte, pour ne pas transformer '00012' en 12.
lignes_prises = classeur.worksheet('prises').get_all_values()
_brut = classeur.worksheet('locuteurs').get_all_values()
_entete = [c.strip() for c in _brut[0]] if _brut else []
_garder = ['code', 'appareil', 'sexe', 'tranche_age', 'region', 'consentement']
lignes_locuteurs = [_garder] + [[l[_entete.index(c)] if c in _entete and _entete.index(c) < len(l) else ''
                                 for c in _garder] for l in _brut[1:]]
del _brut  # on oublie tout de suite les colonnes privées
print('Onglet prises :', len(lignes_prises) - 1, 'ligne(s) ; onglet locuteurs :', len(lignes_locuteurs) - 1, 'ligne(s).')
'''

VALIDER_PERSONNES_MD = r'''
### Étape %s – Garder seulement les personnes que vous avez validées
Protection contre les fausses données : n'importe qui pourrait envoyer de faux enregistrements à votre Drive.
On ne garde donc que les personnes écrites dans **Mon Drive → MONIA_resultats → locuteurs_valides.txt**
(un code par ligne, par exemple `L3VFQ` ; le même code vaut pour le téléphone et le PC de la personne).

- **La 1re fois**, ce fichier n'existe pas : le notebook le crée avec tous les codes actuels **désactivés**
  (un `#` devant), puis **s'arrête exprès** (message « ARRÊT VOULU »). Ouvrez alors le fichier (icône **Dossier** à
  gauche → `drive` → `MyDrive` → `MONIA_resultats` → double-clic sur `locuteurs_valides.txt`), enlevez le `#`
  devant chaque code que vous **reconnaissez**, faites **Ctrl + S**, puis **Exécution → Tout exécuter**.
- **Ensuite**, un code inconnu (pas dans la liste) est affiché avec son nombre de prises et sa date, et ses
  enregistrements sont **ignorés**. Si vous le reconnaissez, ajoutez-le à la liste et relancez.
- Les accords enregistrés (piste « accord ») ne servent **jamais** à l'entraînement.
'''

VALIDER_PERSONNES = r'''
# Ce que fait cette cellule : ne garde que les prises des personnes validées par le porteur
# (Mon Drive > MONIA_resultats > locuteurs_valides.txt). Durée : moins d'une seconde.
# La 1re fois, le fichier est créé (codes désactivés par un #) et le notebook s'arrête : c'est voulu.
import os
CHEMIN_LISTE_VALIDES = os.path.join(MON_DRIVE, 'MONIA_resultats', NOM_LISTE_VALIDES)
try:
    prises_validees, PERSONNES_VALIDES, codes_inconnus = appliquer_liste_valides(
        lignes_vers_dicts(lignes_prises), CHEMIN_LISTE_VALIDES)
except ListeValidesAbsente:
    raise RuntimeError('ARRÊT VOULU : remplissez locuteurs_valides.txt (explications juste au-dessus), puis relancez tout.')
if not PERSONNES_VALIDES:
    raise RuntimeError('ARRÊT VOULU : aucun code activé dans locuteurs_valides.txt. Enlevez le # devant les codes que '
                     'vous reconnaissez, Ctrl + S, puis relancez tout.')
print('Prises gardées (personnes validées) :', len(prises_validees), 'sur', len(lignes_prises) - 1)
'''

LIRE_PHRASES = r'''
# Ce que fait cette cellule : récupère la liste des phrases françaises (corpus/phrases.csv).
# Durée : quelques secondes.
# On la prend sur le dépôt public de l'outil de collecte (même fichier que corpus/phrases.csv).
# Si Internet ne répond pas, on cherche MONIA_donnees/phrases.csv dans votre Drive.
import urllib.request, os
URL_PHRASES = '%s'
CHEMIN_PHRASES = '/content/phrases.csv'
try:
    urllib.request.urlretrieve(URL_PHRASES, CHEMIN_PHRASES)
except Exception as e:
    print('Téléchargement impossible (%%s) ; on essaie le Drive.' %% e)
    CHEMIN_PHRASES = os.path.join(MON_DRIVE, 'MONIA_donnees', 'phrases.csv')
phrases = lire_phrases(CHEMIN_PHRASES)
print(len(phrases), 'phrases françaises chargées. Exemple :', next(iter(phrases.items())))
''' % URL_PHRASES


# ======================================================================================
# Notebook 00 : rangement + contrôle (pas besoin de GPU)
# ======================================================================================

def notebook_00():
    c = []
    c.append(md(r'''
# MONIA – 00 : ranger et contrôler les enregistrements

**Ce que fait ce notebook** (aucun GPU nécessaire, environ 5 à 15 minutes selon le nombre de fichiers) :

1. il lit la feuille Google `MONIA_suivi` (onglet « prises ») : **le statut fait foi** ; seules les personnes de
   **MONIA_resultats/locuteurs_valides.txt** (liste validée par vous) sont rangées ;
2. il copie les fichiers de `MONIA_enregistrements/` vers `MONIA_donnees/enregistrements/` au format du projet :
   - `enregistrements/<code_locuteur>/<id>.wav` (1re façon de dire), `<id>_v2.wav`, `<id>_v3.wav`… (autres façons),
     `<id>_fr.wav` (phrase dite en français, si elle existe) ;
   - `enregistrements/_rejetes/<code_locuteur>/<uid>.wav` pour les prises marquées « rejetee » ;
   - `enregistrements/locuteurs.csv` avec **seulement** `code_locuteur,sexe,tranche_age,region,consentement`
     (jamais le surnom) ;
3. il contrôle chaque fichier (vide, trop court, silence, son faible, saturé, mauvais format) et écrit
   `MONIA_donnees/controle_donnees.md`.

**Règles** : rien n'est jamais supprimé ni écrasé. Le dossier d'origine `MONIA_enregistrements/` n'est jamais modifié.
On peut relancer ce notebook autant de fois qu'on veut : il n'ajoute que ce qui est nouveau.

`code_locuteur` = `<code>_<4 premiers caractères de l'appareil>` (même nom que le dossier dans Drive),
pour que deux personnes qui auraient choisi le même code ne se mélangent pas.

**Comment l'utiliser** : menu **Exécution → Tout exécuter**, puis acceptez les autorisations Google quand elles apparaissent.
'''))
    c.append(md('### Étape 1 – Relier Google Drive\nUne fenêtre vous demande d\'autoriser l\'accès à votre Drive : '
                'choisissez **le compte Google qui reçoit les enregistrements**, puis « Autoriser ».'))
    c.append(code(MONTER_DRIVE))
    c.append(md('### Étape 2 – Lire la feuille de suivi\nUne 2e autorisation est demandée (accès aux feuilles Google). '
                'Même compte, « Autoriser ».'))
    c.append(code(LIRE_FEUILLE))
    c.append(md('### Étape 3 – Charger les outils\nCette cellule contient les fonctions de rangement et de contrôle. '
                'Il n\'y a rien à modifier.'))
    c.append(code(cellule_outils("Ce que fait cette cellule : charge les fonctions de rangement, de contrôle et de mesure.")))
    c.append(md(VALIDER_PERSONNES_MD % '3 bis'))
    c.append(code(VALIDER_PERSONNES))
    c.append(md('### Étape 4 – Charger la liste des phrases'))
    c.append(code(LIRE_PHRASES))
    c.append(md('### Étape 5 – Ranger les fichiers\nCopie seulement ce qui est nouveau. Peut prendre plusieurs minutes '
                's\'il y a beaucoup de fichiers (Google Drive est lent pour les petits fichiers).'))
    c.append(code(r'''
# Ce que fait cette cellule : range les enregistrements dans MONIA_donnees/enregistrements (sans rien écraser).
# Durée : environ 1 seconde par nouveau fichier (quelques secondes si tout est déjà rangé).
import csv, os
DOSSIER_DONNEES = os.path.join(MON_DRIVE, 'MONIA_donnees')
DOSSIER_ENREG = os.path.join(DOSSIER_DONNEES, 'enregistrements')
os.makedirs(DOSSIER_ENREG, exist_ok=True)
bilan = ranger(lignes_vers_dicts(lignes_prises), lignes_vers_dicts(lignes_locuteurs),
               DOSSIER_SOURCE, DOSSIER_ENREG, ids_phrases=set(phrases), personnes_valides=PERSONNES_VALIDES)
print('Fichiers copiés maintenant :', len(bilan['copies']))
print('Fichiers déjà rangés avant :', len(bilan['deja_la']))
print('Fichiers déplacés vers _rejetes (prise rejetée depuis) :', len(bilan['deplacements']))
print('Nouveaux locuteurs ajoutés à locuteurs.csv :', ', '.join(bilan['nouveaux_locuteurs']) or 'aucun')
print('Problèmes signalés :', len(bilan['problemes']))
for p in bilan['problemes'][:30]:
    print('  -', p['type'], p['code_locuteur'], p['id_phrase'], ':', p['detail'])
# Liste complète des problèmes (remplacée à chaque passage, c'est un simple rapport)
with open(os.path.join(DOSSIER_DONNEES, 'problemes_rangement.csv'), 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLONNES_PROBLEMES, lineterminator='\n')
    w.writeheader()
    w.writerows(bilan['problemes'])
# Copie de la liste des phrases à côté des données (utile si Internet manque plus tard)
if not os.path.exists(os.path.join(DOSSIER_DONNEES, 'phrases.csv')):
    copier_sans_ecraser(CHEMIN_PHRASES, os.path.join(DOSSIER_DONNEES, 'phrases.csv'))
# Copie de la liste des personnes validées (elle part avec MONIA_donnees quand on le télécharge pour le PC).
shutil.copyfile(CHEMIN_LISTE_VALIDES, os.path.join(DOSSIER_DONNEES, NOM_LISTE_VALIDES))
'''))
    c.append(md('### Étape 6 – Contrôler les fichiers et écrire le rapport'))
    c.append(code(r'''
# Ce que fait cette cellule : vérifie chaque enregistrement rangé et écrit MONIA_donnees/controle_donnees.md.
# Durée : environ 1 seconde par fichier.
from IPython.display import Markdown, display
resultats = controler_dossier(DOSSIER_ENREG, phrases, PERSONNES_VALIDES)
texte = rapport_controle(DOSSIER_ENREG, resultats, bilan['problemes'], phrases, origine='notebook Colab 00',
                         personnes_valides=PERSONNES_VALIDES)
with open(os.path.join(DOSSIER_DONNEES, 'controle_donnees.md'), 'w', encoding='utf-8') as f:
    f.write(texte + '\n')
display(Markdown(texte))
'''))
    c.append(md(r'''
### C'est fini

- Les fichiers rangés sont dans **Mon Drive → MONIA_donnees → enregistrements**.
- Le rapport est dans **Mon Drive → MONIA_donnees → controle_donnees.md** (et affiché juste au-dessus).
- Pour avoir une copie sur le PC : voir `entrainement/LISEZMOI.md`, partie « Copier les données sur le PC ».
'''))
    return notebook(c, gpu=False)


# ======================================================================================
# Notebook 01 : test de stabilité d'Omnilingual ASR sur le Waci
# ======================================================================================

def notebook_01():
    c = []
    c.append(md(r'''
# MONIA – 01 : test de stabilité d'Omnilingual ASR sur le Waci (`wci_Latn`)

**But.** Personne ne sait écrire le Waci. On veut savoir si le modèle de Meta *Omnilingual ASR*, qui dit connaître le
Waci (code `wci_Latn`), écrit **de façon stable** ce qu'il entend :
- la même phrase dite par deux personnes donne-t-elle à peu près les mêmes lettres ?
- un même mot français (« eau », « marché »…) fait-il apparaître la même suite de lettres Waci dans des phrases différentes ?

Si oui, cette « écriture par la machine » pourra servir de texte intermédiaire (piste A de
`docs/recherche/sans_ecriture_waci.md`). Si non, cette piste s'affaiblit.

**Ce que fait le notebook** : il lit la feuille `MONIA_suivi`, garde les prises **actives** de la piste **waci**,
choisit jusqu'à **50** enregistrements (d'abord les phrases dites par plusieurs personnes ou en plusieurs façons),
les fait transcrire, calcule des indicateurs de stabilité, et écrit le résultat dans
**Mon Drive → MONIA_resultats → test_omnilingual.csv**. Une cellule permet d'écouter chaque enregistrement à côté
de sa transcription.

**Matériel** : Colab **gratuit** avec GPU **T4** (≈ 15 Go de mémoire GPU). **Coût : 0 €.**
**Durée totale estimée** : 25 à 45 minutes (dont 5 à 10 min d'installation).
Ce sont des estimations : le temps réel dépend de Colab ce jour-là.

**Version de Python de Colab** : le modèle de Meta ne fonctionne qu'avec Python 3.10 à 3.12. Le notebook s'adapte
tout seul, vous n'avez rien à choisir :
- si Colab a **Python 3.13 ou plus récent** (cas actuel), le notebook installe **à côté** un Python 3.12 séparé
  (dans `/content/py312`) et fait tourner le modèle dedans. **Pas de redémarrage.** Un seul « Tout exécuter » suffit ;
- si Colab a **Python 3.12 ou moins**, il installe le modèle directement, puis la session **redémarre toute seule**
  une fois : il faut alors refaire **Exécution → Tout exécuter**.

**Modèle utilisé** : `omniASR_LLM_1B_v2` (version « LLM », qui accepte le code langue `wci_Latn`).
Pourquoi pas le plus gros (`omniASR_LLM_7B_v2`) ? Meta indique ~17 Go de mémoire GPU pour lui : il ne tient pas sur
une T4 (15 Go). Le 1B demande ~6 Go (mesure de Meta en bf16 sur A100) ; sur T4, qui ne calcule pas bien en bf16,
on le charge en float32 (≈ 9 Go), ce qui tient.
Attention : Meta n'a publié le score sur le Waci (22,7 % d'erreurs de lettres) **que pour le 7B**. La qualité du 1B
sur le Waci est **inconnue** : c'est justement ce qu'on teste.

**Sources (vérifiées le 5 décembre 2026)**
- Dépôt officiel, installation, exemple `ASRInferencePipeline(model_card=...)` et `pipeline.transcribe(..., lang=..., batch_size=...)`,
  tableau mémoire/vitesse, limite 40 s, licence Apache 2.0 : https://github.com/facebookresearch/omnilingual-asr
- Noms exacts des modèles v2 : https://github.com/facebookresearch/omnilingual-asr/blob/main/src/omnilingual_asr/cards/models/rc_models_v2.yaml
- Code de `transcribe` (le code langue est ignoré par les modèles CTC, utilisé par les modèles LLM ; audio < 40 s) :
  https://github.com/facebookresearch/omnilingual-asr/blob/main/src/omnilingual_asr/models/inference/pipeline.py
- `wci_Latn` dans la liste des langues : https://github.com/facebookresearch/omnilingual-asr/blob/main/src/omnilingual_asr/models/wav2vec2_llama/lang_ids.py
- Score Waci du 7B (`wci_Latn,6.4,22.7`) : https://github.com/facebookresearch/omnilingual-asr/blob/main/per_language_results_table_7B_llm_asr.csv
- Problème d'installation sur Colab (versions de PyTorch/CUDA) et solution : https://github.com/facebookresearch/omnilingual-asr/issues/11
- Versions compatibles fairseq2 / PyTorch / CUDA : https://github.com/facebookresearch/fairseq2#variants
- Paquet PyPI `omnilingual-asr` 0.2.0 (Python 3.10 à 3.12) : https://pypi.org/project/omnilingual-asr/
- Paquets natifs fairseq2 pour PyTorch 2.8.0 / CUDA 12.6 (seulement Python 3.10, 3.11, 3.12) :
  https://fair.pkg.atmeta.com/fairseq2/whl/pt2.8.0/cu126/fairseq2n/
- Outil `uv` (installe un Python 3.12 séparé : `uv venv --python 3.12`, puis `uv pip install --python ...`) :
  https://docs.astral.sh/uv/pip/environments/ et https://docs.astral.sh/uv/reference/cli/
- Lecture d'une feuille Google depuis Colab (gspread) : https://colab.research.google.com/notebooks/io.ipynb

**Licences** : Omnilingual ASR (code et modèles) Apache 2.0 ; fairseq2 MIT ; PyTorch BSD ; gspread MIT ;
uv Apache 2.0 / MIT.

**Comment l'utiliser** : vérifiez que le GPU T4 est choisi (menu **Exécution → Modifier le type d'exécution**),
puis **Exécution → Tout exécuter**. Seulement si l'étape 3 annonce un redémarrage (Python 3.12 ou moins) :
relancez **Exécution → Tout exécuter** une 2e fois (l'installation est alors sautée).
'''))
    c.append(md('### Étape 1 – Vérifier qu\'on a bien un GPU\nSi le message dit « PAS DE GPU », allez dans **Exécution → '
                'Modifier le type d\'exécution**, choisissez **T4 GPU**, **Enregistrer**, puis relancez.'))
    c.append(code(r'''
# Ce que fait cette cellule : vérifie la carte graphique (GPU) et la version de Python.
# Durée : quelques secondes.
import subprocess, sys
try:
    r = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True)
    gpu = r.stdout.strip() if r.returncode == 0 else ''
except FileNotFoundError:
    gpu = ''
print('GPU :', gpu or "PAS DE GPU -> Exécution > Modifier le type d'exécution > T4 GPU, puis Enregistrer")
print('Python :', sys.version.split()[0])
if sys.version_info >= (3, 13):
    print("Information : ce Python est trop récent pour le modèle de Meta (il lui faut 3.12 au plus).")
    print("Ce n'est PAS un problème : l'étape 3 installera un Python 3.12 séparé, sans redémarrage. Continuez.")
else:
    print("Information : ce Python convient au modèle. L'étape 3 l'installera directement, "
          "puis la session redémarrera une fois.")
'''))
    c.append(md(r'''
### Étape 2 – Écrire le programme de transcription
Cette cellule enregistre sur le disque de Colab le fichier `/content/transcrire_omnilingual.py` (copie exacte de
`entrainement/transcrire_omnilingual.py`, testé sur le PC). Il sert à installer le modèle et à transcrire.
Rien à modifier ; le message « Writing … » ou « Overwriting … » est normal.
'''))
    with open(os.path.join(ICI, 'transcrire_omnilingual.py'), encoding='utf-8') as f:
        programme = f.read()
    c.append(code('%%writefile /content/transcrire_omnilingual.py\n'
                  '# Ce que fait cette cellule : écrit le programme de transcription sur le disque de Colab.\n'
                  '# Durée : moins d\'une seconde. Rien à modifier ici.\n' + programme))
    c.append(md(r'''
### Étape 3 – Installer Omnilingual ASR
Installe PyTorch 2.8 (version CUDA 12.6) + fairseq2 0.6 + `omnilingual-asr` 0.2.0, une combinaison indiquée comme
compatible par fairseq2 et utilisée avec succès sur Colab (issue #11 du dépôt officiel).

- **Python 3.13 ou plus récent** (cas actuel de Colab) : tout est installé dans un Python 3.12 **séparé**
  (`/content/py312`), grâce à l'outil `uv`. Des messages simples s'affichent à chaque étape.
  **Pas de redémarrage** : continuez simplement (avec « Tout exécuter », la suite se lance toute seule).
- **Python 3.12 ou moins** : installation directe, puis **la session redémarre toute seule**
  (Colab peut afficher « La session a planté » : c'est voulu). Relancez alors **Exécution → Tout exécuter** :
  cette fois l'installation est sautée.

En cas d'échec, le message complet de l'erreur est affiché : copiez-le (à partir de « ÉCHEC ») et envoyez-le à l'ingénieur.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : installe le modèle de Meta et ses outils (une seule fois par session Colab).
# Durée : 5 à 10 minutes la première fois (estimation) ; quelques secondes ensuite.
import importlib, os, sys, time
if '/content' not in sys.path:
    sys.path.insert(0, '/content')
import transcrire_omnilingual as tro
importlib.reload(tro)   # au cas où l'étape 2 a été relancée

if tro.besoin_python_separe():
    print('Python', sys.version.split()[0], ": installation d'un Python 3.12 séparé pour le modèle.")
    debut = time.time()
    tro.installer_python_312()
    print('\nInstallation terminée en %.0f min. PAS besoin de redémarrer : passez à la suite.' % ((time.time() - debut) / 60))
elif tro.installation_directe_faite():
    print('Déjà installé dans ce Python -> on continue.')
else:
    print('Python', sys.version.split()[0], ': installation directe dans ce Python.')
    tro.installer_direct()
    print('\nInstallation terminée. La session va REDÉMARRER toute seule dans 3 secondes.')
    print('Ensuite : menu Exécution > Tout exécuter (une 2e fois).')
    time.sleep(3)
    os.kill(os.getpid(), 9)
'''))
    c.append(md('### Étape 4 – Relier Google Drive\nAutorisez **le compte Google qui reçoit les enregistrements**.'))
    c.append(code(MONTER_DRIVE))
    c.append(md('### Étape 5 – Lire la feuille de suivi\n2e autorisation (feuilles Google), même compte.'))
    c.append(code(LIRE_FEUILLE))
    c.append(md('### Étape 6 – Charger les outils (rien à modifier)'))
    c.append(code(cellule_outils("Ce que fait cette cellule : charge les fonctions de choix des enregistrements et de mesure de stabilité.")))
    c.append(md(VALIDER_PERSONNES_MD % '6 bis'))
    c.append(code(VALIDER_PERSONNES))
    c.append(md('### Étape 7 – Charger la liste des phrases françaises'))
    c.append(code(LIRE_PHRASES))
    c.append(md(r'''
### Étape 8 – Choisir jusqu'à 50 enregistrements
On garde seulement les prises **actives** de la piste **waci** (le statut de la feuille fait foi), de locuteurs ayant
donné leur accord et validés par vous (étape 6 bis). Priorité : phrases dites par plusieurs **personnes** (une personne = un code, même si elle a utilisé
PC et iPhone), puis phrases dites en plusieurs façons, puis phrases qui partagent un mot français avec d'autres
(environ 30 % des places leur sont gardées, pour pouvoir chercher les mots récurrents).
Chaque fichier choisi est contrôlé (silence, trop court, trop long pour le modèle, mauvais format) ; les fichiers
à problème sont remplacés. Les fichiers choisis sont copiés sur le disque de Colab (plus rapide que Drive).
'''))
    c.append(code(r'''
# Ce que fait cette cellule : choisit les enregistrements à tester et les copie sur le disque de Colab.
# Durée : environ 1 minute.
import os, shutil
NOMBRE_MAX = 50          # vous pouvez mettre moins (ex. 20) pour un essai plus rapide
MAX_PAR_PHRASE = 4       # au plus 4 enregistrements de la même phrase

accord = {l['code_locuteur'] for l in locuteurs_publics(lignes_vers_dicts(lignes_locuteurs))
          if l['consentement'].strip().lower() == 'oui'}
prises = [normaliser_prise(d) for d in prises_validees]   # seulement les personnes validées (étape 6 bis)
candidats = []
for p in prises:
    if p['statut'] != 'active' or p['piste'] != 'waci' or p['code_locuteur'] not in accord:
        continue
    p['chemin_drive'] = os.path.join(DOSSIER_SOURCE, p['code_locuteur'], p['nom_fichier'])
    if os.path.isfile(p['chemin_drive']):
        candidats.append(p)
# Une seule prise active par (locuteur, phrase, variante) : la plus récente.
uniques = {}
for p in candidats:
    k = (p['code_locuteur'], p['id_phrase'], p['variante'])
    if k not in uniques or p['cle'] > uniques[k]['cle']:
        uniques[k] = p
candidats = list(uniques.values())
print('Prises actives Waci disponibles :', len(candidats))

ecartes, choix = {}, []
for essai in range(5):
    choix = choisir_enregistrements([p for p in candidats if p['uid'] not in ecartes], phrases,
                                    n_max=NOMBRE_MAX, max_par_phrase=MAX_PAR_PHRASE)
    nouveaux_pb = 0
    for p in choix:
        if 'controle' not in p:
            p['controle'] = controler_wav(p['chemin_drive'])
        graves = [x for x in p['controle']['problemes'] if not x.startswith(('son très faible', 'saturé', 'anormalement long'))]
        if graves:
            ecartes[p['uid']] = graves
            nouveaux_pb += 1
    if not nouveaux_pb:
        break
for uid, pb in ecartes.items():
    print('Écarté :', uid, '->', ' ; '.join(pb))

DOSSIER_AUDIO = '/content/audio_test'
os.makedirs(DOSSIER_AUDIO, exist_ok=True)
for p in choix:
    p['chemin_local'] = os.path.join(DOSSIER_AUDIO, p['code_locuteur'] + '__' + p['nom_fichier'])
    if not os.path.exists(p['chemin_local']):
        shutil.copyfile(p['chemin_drive'], p['chemin_local'])
    p['duree_reelle'] = p['controle']['duree_s']
    p['phrase_francaise'] = phrases.get(p['id_phrase'], '(phrase inconnue)')

nb_pers = {}
for p in choix:
    nb_pers.setdefault(p['id_phrase'], set()).add(personne(p['code_locuteur']))
print('Enregistrements choisis :', len(choix), '| phrases différentes :', len(nb_pers),
      '| phrases dites par 2 personnes ou plus :', sum(1 for s in nb_pers.values() if len(s) >= 2),
      '| durée totale : %.1f min' % (sum(p['duree_reelle'] for p in choix) / 60))
if not choix:
    raise RuntimeError("Aucun enregistrement utilisable : lancez d'abord quelques enregistrements avec l'outil de collecte.")
'''))
    c.append(md(r'''
### Étape 9 – Charger le modèle et transcrire
Le modèle (8,5 Go) est téléchargé depuis les serveurs de Meta à chaque nouvelle session Colab, chargé sur le GPU,
puis il écoute chaque enregistrement et écrit ce qu'il entend, avec le code langue `wci_Latn`.
Avec Python 3.13 ou plus, tout cela se passe dans le Python 3.12 séparé : ses messages s'affichent ici, décalés.
Pendant le téléchargement, un message « ... en cours » apparaît chaque minute : c'est normal.

**Si la mémoire manque** :
- mémoire du GPU insuffisante : le programme passe tout seul au modèle plus petit `omniASR_LLM_300M_v2` ;
- avec Python 3.13 ou plus, si le programme est arrêté par manque de RAM, un 2e essai avec le 300M est fait tout seul ;
- avec Python 3.12 ou moins, si Colab affiche « Votre session a planté après avoir utilisé toute la RAM disponible » :
  remplacez `omniASR_LLM_1B_v2` par `omniASR_LLM_300M_v2` dans la ligne `MODELE = ...`, puis
  **Exécution → Tout exécuter**.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : charge le modèle Omnilingual ASR sur le GPU et transcrit les enregistrements choisis.
# Durée : 10 à 20 minutes (téléchargement de 8,5 Go + chargement + 3 à 10 min de calcul ; non mesurée sur T4).
import sys, time
MODELE = 'omniASR_LLM_1B_v2'
LANGUE = 'wci_Latn'
TAILLE_LOT = 4
resultats_llm = tro.transcrire_selon_python([p['chemin_local'] for p in choix], MODELE, LANGUE, TAILLE_LOT,
                                            sortie='/content/resultats_llm.json')
if resultats_llm['modele'] != MODELE:
    print('ATTENTION : modèle réellement utilisé :', resultats_llm['modele'], '(au lieu de', MODELE + ')')
MODELE = resultats_llm['modele']
for p in choix:
    p['transcription'] = resultats_llm['transcriptions'].get(p['chemin_local'], '')
duree_transcription = resultats_llm['duree_transcription_s']
audio_total = sum(p['duree_reelle'] for p in choix)
print('Terminé avec', MODELE, '(précision %s, GPU %s).' % (resultats_llm['precision'], resultats_llm['gpu']))
print('%.0f s de calcul pour %.0f s d\'audio (%.2f s de calcul par seconde d\'audio).'
      % (duree_transcription, audio_total, duree_transcription / max(audio_total, 1)))
'''))
    c.append(md('### Étape 10 – Tableau des résultats, enregistré dans le Drive\nFichier : **Mon Drive → '
                'MONIA_resultats → test_omnilingual.csv** (une copie datée est aussi gardée à chaque passage). '
                'La colonne `remarque_porteur` est vide : vous pouvez y noter vos impressions en écoutant.'))
    c.append(code(r'''
# Ce que fait cette cellule : construit le tableau (id, phrase française, locuteur, transcription) et l'écrit dans le Drive.
# Durée : quelques secondes.
import csv, datetime, os, shutil
import pandas as pd
DOSSIER_RESULTATS = os.path.join(MON_DRIVE, 'MONIA_resultats')
os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
COLONNES = ['id_phrase', 'phrase_francaise', 'code_locuteur', 'personne', 'variante', 'duree_s', 'transcription',
            'transcription_normalisee', 'modele', 'fichier_drive', 'uid', 'remarque_porteur']
tableau = []
for p in sorted(choix, key=lambda p: (p['id_phrase'], p['code_locuteur'], p['variante'])):
    tableau.append({'id_phrase': p['id_phrase'], 'phrase_francaise': p['phrase_francaise'],
                    'code_locuteur': p['code_locuteur'], 'personne': personne(p['code_locuteur']),
                    'variante': p['variante'], 'duree_s': round(p['duree_reelle'], 2),
                    'transcription': p.get('transcription', ''),
                    'transcription_normalisee': normaliser_transcription(p.get('transcription', '')),
                    'modele': MODELE, 'fichier_drive': 'MONIA_enregistrements/%s/%s' % (p['code_locuteur'], p['nom_fichier']),
                    'uid': p['uid'], 'remarque_porteur': '', 'chemin_local': p['chemin_local']})

def ecrire_csv(nom, lignes, colonnes):
    """Écrit MONIA_resultats/<nom>.csv (dernière version) + une copie datée (historique)."""
    chemin = os.path.join(DOSSIER_RESULTATS, nom + '.csv')
    with open(chemin, 'w', encoding='utf-8-sig', newline='') as f:   # utf-8-sig : accents OK dans Excel
        w = csv.DictWriter(f, fieldnames=colonnes, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        w.writerows(lignes)
    date = datetime.datetime.now().strftime('%Y%m%d_%H%M')
    shutil.copyfile(chemin, os.path.join(DOSSIER_RESULTATS, '%s_%s.csv' % (nom, date)))
    print('Écrit :', chemin)

ecrire_csv('test_omnilingual', tableau, COLONNES)
pd.set_option('display.max_colwidth', 80)
pd.DataFrame(tableau)[['id_phrase', 'phrase_francaise', 'code_locuteur', 'transcription']]
'''))
    c.append(md(r'''
### Étape 11 – Indicateurs de stabilité

**A. Même phrase, personnes différentes.** Pour chaque phrase dite par au moins 2 personnes, on compare les
transcriptions lettre par lettre (distance d'édition, ramenée entre 0 et 1) :
**1 = identiques, 0 = rien en commun.** On compare ce chiffre au **bruit de fond** : la similarité moyenne entre
transcriptions de phrases *différentes*. Une transcription stable donne un chiffre nettement au-dessus du bruit de fond.

**B. Mots récurrents.** Pour chaque mot français présent dans au moins 2 phrases testées (ex. « eau »), on cherche la
suite de lettres Waci qui revient dans ces phrases **et pas dans les autres**. Colonnes :
`presente_dans` = dans combien des phrases avec ce mot ; `presente_ailleurs` = dans combien des autres phrases.
`récurrente` = présente dans au moins 2/3 des phrases avec le mot et au plus 1/5 des autres.

Fichiers écrits : `MONIA_resultats/stabilite_phrases.csv` et `MONIA_resultats/mots_recurrents.csv`.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : calcule les indicateurs de stabilité et les écrit dans le Drive.
# Durée : quelques secondes.
from IPython.display import display
stab = stabilite_par_phrase(tableau, phrases)
reference = similarite_reference(tableau)
entre = [s['similarite_entre_personnes'] for s in stab if s['similarite_entre_personnes'] is not None]
meme = [s['similarite_meme_personne'] for s in stab if s['similarite_meme_personne'] is not None]
def _txt(x):
    return '%.2f' % x if x is not None else 'pas assez de données'
print('Bruit de fond (phrases différentes)             :', _txt(reference))
print('Même phrase, personnes différentes (moyenne)    :', _txt(sum(entre) / len(entre) if entre else None),
      '(sur %d phrases)' % len(entre))
print('Même phrase, même personne, autre façon (moy.)  :', _txt(sum(meme) / len(meme) if meme else None),
      '(sur %d phrases)' % len(meme))
for s in stab:
    for cle in ('similarite_entre_personnes', 'similarite_meme_personne'):
        s[cle] = round(s[cle], 3) if s[cle] is not None else ''
ecrire_csv('stabilite_phrases', stab, ['id_phrase', 'phrase_francaise', 'nb_enregistrements', 'nb_personnes',
                                       'similarite_entre_personnes', 'similarite_meme_personne', 'transcription_centrale'])
recur = mots_recurrents(tableau, phrases)
ecrire_csv('mots_recurrents', recur, ['mot_francais', 'nb_phrases', 'chaine_waci', 'presente_dans',
                                      'presente_ailleurs', 'score', 'verdict', 'ids'])
nb_mots = len({r['mot_francais'] for r in recur})
nb_ok = len({r['mot_francais'] for r in recur if r['verdict'] == 'récurrente'})
print('Mots français présents dans au moins 2 phrases :', nb_mots, '| avec une chaîne Waci récurrente :', nb_ok)
display(pd.DataFrame(stab))
display(pd.DataFrame([r for r in recur if r['verdict'] == 'récurrente'] or recur).head(40))
'''))
    c.append(md(r'''
### Étape 12 – Écouter un enregistrement à côté de sa transcription
Changez le numéro `NUMERO` (0 = première ligne du tableau de l'étape 10), puis relancez **seulement** cette cellule
(clic sur le bouton ▶ à gauche de la cellule).
'''))
    c.append(code(r'''
# Ce que fait cette cellule : affiche une ligne du tableau avec un lecteur audio.
# Durée : 1 seconde.
from IPython.display import Audio, HTML, display
NUMERO = 0
r = tableau[NUMERO]
display(HTML('<p><b>%s</b> – %s<br>Locuteur : %s (façon %s), %.1f s<br>Transcription : <code>%s</code></p>'
             % (r['id_phrase'], r['phrase_francaise'], r['code_locuteur'], r['variante'], r['duree_s'],
                r['transcription'] or '(vide)')))
display(Audio(r['chemin_local']))
'''))
    c.append(md('### Étape 13 – Écouter, phrase par phrase, toutes les personnes\nPour chaque phrase dite par '
                'plusieurs personnes ou en plusieurs façons : la phrase française, puis chaque voix avec sa transcription.'))
    c.append(code(r'''
# Ce que fait cette cellule : affiche, pour chaque phrase répétée, toutes les voix et leurs transcriptions
# (ou, s'il n'y a encore qu'une seule personne, tous les enregistrements testés).
# Durée : quelques secondes.
groupes = {}
for r in tableau:
    groupes.setdefault(r['id_phrase'], []).append(r)
repetees = {i: g for i, g in groupes.items() if len(g) >= 2}
if not repetees:
    # Une seule personne pour l'instant : on affiche tous les enregistrements, un par un.
    display(HTML('<p><b>Aucune phrase n\'est encore dite par plusieurs personnes : '
                 'voici tous les enregistrements testés, chacun avec sa transcription.</b></p>'))
    repetees = groupes
for i, g in repetees.items():
    display(HTML('<hr><h4>%s – %s</h4>' % (i, g[0]['phrase_francaise'])))
    for r in g:
        display(HTML('<p>%s (façon %s) : <code>%s</code></p>' % (r['code_locuteur'], r['variante'], r['transcription'])))
        display(Audio(r['chemin_local']))
if not groupes:
    print("Le tableau est vide : la transcription n'a pas eu lieu. Remontez la page et cherchez un message rouge.")
'''))
    c.append(md(r'''
### Étape 14 (facultative) – Comparer avec le modèle CTC 1B
Le modèle `omniASR_CTC_1B_v2` est plus rapide mais **n'utilise pas** le code langue (le dépôt indique que `lang`
est ignoré pour les modèles CTC). Comparer les deux montre si le code langue aide. Durée : 3 à 6 minutes.
Résultat : `MONIA_resultats/test_omnilingual_ctc.csv`. Vous pouvez sauter cette étape.
'''))
    c.append(code(r'''
# Ce que fait cette cellule (FACULTATIVE) : transcrit les mêmes fichiers avec le modèle CTC 1B et compare.
# Durée : 3 à 6 minutes (téléchargement de 3,7 Go + calcul).
FAIRE_COMPARAISON_CTC = True   # mettez False pour sauter
if FAIRE_COMPARAISON_CTC:
    # Même fonctionnement qu'à l'étape 9 (Python 3.12 séparé si Colab a Python 3.13 ou plus).
    # Pas de code langue : les modèles CTC l'ignorent.
    resultats_ctc = tro.transcrire_selon_python([r['chemin_local'] for r in tableau], 'omniASR_CTC_1B_v2', None, 8,
                                                sortie='/content/resultats_ctc.json')
    MODELE_CTC = resultats_ctc['modele']
    for r in tableau:
        t = resultats_ctc['transcriptions'].get(r['chemin_local'], '')
        r['transcription_ctc'] = t
        r['similarite_llm_ctc'] = round(similarite(r['transcription'], t), 3)
    ecrire_csv('test_omnilingual_ctc', tableau, ['id_phrase', 'phrase_francaise', 'code_locuteur', 'transcription',
                                                 'transcription_ctc', 'similarite_llm_ctc'])
    lignes_ctc = [dict(r, transcription=r['transcription_ctc']) for r in tableau]
    stab_ctc = stabilite_par_phrase(lignes_ctc, phrases)
    e_ctc = [s['similarite_entre_personnes'] for s in stab_ctc if s['similarite_entre_personnes'] is not None]
    print('CTC – bruit de fond :', _txt(similarite_reference(lignes_ctc)),
          '| même phrase, personnes différentes :', _txt(sum(e_ctc) / len(e_ctc) if e_ctc else None))
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_colwidth', None)
    display(pd.DataFrame(tableau)[['id_phrase', 'phrase_francaise', 'transcription', 'transcription_ctc',
                                   'code_locuteur', 'similarite_llm_ctc']])
'''))
    c.append(md(r'''
### Comment lire le résultat (à faire par le porteur)

1. **Écoutez** (étapes 12 et 13) : les lettres ressemblent-elles aux sons que vous entendez ?
   Pour une même phrase, les transcriptions de deux personnes se ressemblent-elles ?
2. **Chiffres** (étape 11). Repères **proposés par l'ingénieur, non tirés d'un article** :
   - « même phrase, personnes différentes » au moins **0,25 au-dessus du bruit de fond** → transcriptions plutôt stables :
     la piste « texte intermédiaire écrit par la machine » reste intéressante ;
   - écart inférieur à **0,10** → transcriptions instables : la piste s'affaiblit.
3. **Mots récurrents** : si plusieurs mots français (« eau », « marché »…) ont une chaîne Waci « récurrente »
   qui correspond à ce que vous entendez, c'est très bon signe.

Envoyez ensuite à l'ingénieur : le fichier `MONIA_resultats/test_omnilingual.csv` (et `stabilite_phrases.csv`,
`mots_recurrents.csv`), avec votre avis d'écoute.

**Si le résultat est mauvais avec le 1B** : seul le modèle 7B a un score publié sur le Waci. Il ne tient pas sur la T4
gratuite. On pourrait le tester en louant un GPU de 24 Go pendant environ 1 heure (estimation : moins de 1 dollar
US, voir `entrainement/LISEZMOI.md`) — **seulement avec votre accord**.
'''))
    return notebook(c, gpu=True)


# ======================================================================================
# Notebook 02 : pilote Waci parlé -> (Omnilingual ASR) -> Waci écrit -> (NLLB affiné) -> français écrit
# ======================================================================================

def cellule_ecrire_fichier(nom_fichier, explication):
    """Cellule %%writefile qui recopie un fichier .py du projet sur le disque de Colab."""
    with open(os.path.join(ICI, nom_fichier), encoding='utf-8') as f:
        programme = f.read()
    return code('%%%%writefile /content/%s\n# Ce que fait cette cellule : %s\n'
                '# Durée : moins d\'une seconde. Rien à modifier ici.\n' % (nom_fichier, explication) + programme)


def notebook_02():
    c = []
    c.append(md(r'''
# MONIA – 02 : pilote « Waci parlé → français écrit »

**Ce que fait ce notebook**, de haut en bas :

1. il lit la feuille `MONIA_suivi` (prises **actives**, piste **waci**, locuteurs dont le consentement est **oui** et
   présents dans votre liste `locuteurs_valides.txt` ; le surnom n'est jamais lu) et contrôle chaque fichier WAV du Drive (vide, trop court, silence, mauvais format) ;
2. il fait écrire chaque enregistrement Waci par **Omnilingual ASR** (code `wci_Latn`), **sans entraînement**.
   Les transcriptions sont gardées dans **Mon Drive → MONIA_resultats → transcriptions_waci.csv** : la fois
   suivante, seules les **nouvelles** prises sont transcrites ;
3. il nettoie un peu ce « Waci écrit par la machine » (minuscules, `ð`→`ɖ`, espaces) ;
4. il met de côté, **pour toujours**, environ 15 % des phrases (le **test**) : le modèle ne les voit jamais pendant
   l'apprentissage. Quand il y a au moins 3 personnes, une personne entière est aussi mise de côté ;
5. il mesure le traducteur **NLLB-200** de Meta tel quel (en faisant comme si le Waci était de l'éwé), puis
   l'**affine** (le règle) sur nos paires « Waci écrit par la machine → phrase française », puis le mesure à nouveau
   sur **le même test** ;
6. il affiche un tableau « phrase française attendue / traduction obtenue / audio » pour que **vous** écoutiez et jugiez ;
7. il range le modèle réglé dans **Mon Drive → MONIA_modeles**, avec un fichier d'information et de licence.

**Chaîne utilisée** : Waci parlé → *Omnilingual ASR* → Waci écrit (automatique) → *NLLB-200 affiné* → français écrit.

**Soyons honnêtes sur le résultat attendu.** Avec 100 à 300 phrases, le traducteur apprendra surtout les mots
fréquents (merci, riz, poisson, marché…) et des tournures proches de celles du corpus. Sur des phrases **nouvelles**
(le test), les traductions seront souvent approximatives ou fausses. Aucun résultat publié n'existe pour ce cas
précis (Waci, quelques centaines de phrases) : ce pilote sert à **mesurer le point de départ** et à vérifier que
toute la chaîne fonctionne, pas à obtenir un traducteur utilisable.

**Matériel** : Colab **gratuit**, GPU **T4**. **Coût : 0 €.**
**Durée totale estimée** (estimation, non mesurée) : **40 à 70 minutes** la 1re fois (installation et transcription
de toutes les prises) ; **15 à 25 minutes** les fois suivantes (les transcriptions sont déjà en cache).

**En cas d'erreur** (texte rouge) : ne fermez pas l'onglet ; menu **Fichier → Télécharger → Télécharger le
fichier .ipynb**, et envoyez ce fichier à l'ingénieur (il contient le message d'erreur).

**Comment l'utiliser** : vérifiez que le GPU T4 est choisi (**Exécution → Modifier le type d'exécution → T4 GPU**),
puis **Exécution → Tout exécuter**, et acceptez les deux autorisations Google (Drive, puis feuilles Google).

**Modèles et licences** (vérifiées le 7 décembre 2026)
- Omnilingual ASR `omniASR_LLM_1B_v2` (Meta) : Apache 2.0 — https://github.com/facebookresearch/omnilingual-asr
- NLLB-200 `facebook/nllb-200-distilled-600M` (Meta) : **CC-BY-NC 4.0** (usage non commercial ; le modèle réglé
  garde cette licence). `ewe_Latn` et `fra_Latn` font partie de ses langues ; entrées limitées à 512 jetons ;
  Meta le présente comme un modèle de recherche, « pas pour la production ».
  https://huggingface.co/facebook/nllb-200-distilled-600M
- Mode d'emploi NLLB (src_lang, forced_bos_token_id, text_target) : https://huggingface.co/docs/transformers/model_doc/nllb
- sacrebleu (scores BLEU et chrF) : Apache-2.0 — https://github.com/mjpost/sacrebleu
- transformers (Hugging Face) : Apache 2.0 ; PyTorch : BSD-3-Clause ; gspread : MIT ; uv : Apache 2.0 / MIT.
'''))
    c.append(md(r'''
### Étape 1 – Vérifier le GPU et préparer les messages d'erreur
Si le message dit « PAS DE GPU » : **Exécution → Modifier le type d'exécution → T4 GPU → Enregistrer**, puis relancez.
Cette cellule ajoute aussi un conseil en français sous chaque erreur.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : vérifie la carte graphique (GPU) et la version de Python, et ajoute un conseil
# en français sous chaque erreur. Durée : quelques secondes.
import subprocess, sys
from IPython import get_ipython

def _conseil_erreur(shell, etype, evalue, tb, tb_offset=None):
    shell.showtraceback((etype, evalue, tb), tb_offset=tb_offset)
    print('\n' + '=' * 78)
    print("UNE ERREUR S'EST PRODUITE dans cette cellule (texte rouge au-dessus).")
    print('Message :', evalue)
    print("Que faire : ne fermez pas l'onglet. Menu Fichier > Télécharger > Télécharger le fichier .ipynb,")
    print("puis envoyez ce fichier à l'ingénieur (il contient le message d'erreur).")
    print('=' * 78)
    return None
get_ipython().set_custom_exc((Exception,), _conseil_erreur)

try:
    r = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True)
    gpu = r.stdout.strip() if r.returncode == 0 else ''
except FileNotFoundError:
    gpu = ''
print('GPU :', gpu or "PAS DE GPU -> Exécution > Modifier le type d'exécution > T4 GPU, puis Enregistrer")
print('Python :', sys.version.split()[0])
if not gpu:
    raise RuntimeError("Pas de GPU : choisissez T4 GPU (Exécution > Modifier le type d'exécution), puis relancez tout.")
'''))
    c.append(md(r'''
### Étape 2 – Écrire les deux programmes du pilote sur le disque de Colab
- `transcrire_omnilingual.py` : installe et fait tourner Omnilingual ASR (même fichier que le notebook 01) ;
- `traduction_nllb.py` : charge NLLB, traduit, l'affine et le sauvegarde.

Rien à modifier ; les messages « Writing … » ou « Overwriting … » sont normaux.
'''))
    c.append(cellule_ecrire_fichier('transcrire_omnilingual.py', 'écrit le programme de transcription (Omnilingual ASR).'))
    c.append(cellule_ecrire_fichier('traduction_nllb.py', 'écrit le programme de traduction et d\'affinage (NLLB-200).'))
    c.append(md('### Étape 3 – Relier Google Drive\nAutorisez **le compte Google qui reçoit les enregistrements**.'))
    c.append(code(MONTER_DRIVE))
    c.append(md('### Étape 4 – Lire la feuille de suivi\n2e autorisation (feuilles Google), même compte. '
                'Le surnom (colonne privée) est oublié tout de suite.'))
    c.append(code(LIRE_FEUILLE))
    c.append(md('### Étape 5 – Charger les outils (rien à modifier)\nFonctions testées sur le PC : choix et contrôle '
                'des enregistrements, cache, nettoyage du Waci écrit, découpage entraînement / test.'))
    c.append(code(cellule_outils("Ce que fait cette cellule : charge les fonctions de contrôle, de cache, de nettoyage et de découpage.",
                                 modules=('importer_depuis_drive.py', 'pilote.py'))))
    c.append(md(VALIDER_PERSONNES_MD % '5 bis'))
    c.append(code(VALIDER_PERSONNES))
    c.append(md('### Étape 6 – Charger la liste des phrases françaises'))
    c.append(code(LIRE_PHRASES))
    c.append(md(r'''
### Étape 7 – Choisir et contrôler les enregistrements
On garde les prises **actives** de la piste **waci**, de locuteurs ayant dit **oui** au consentement (la feuille fait
foi) et validés par vous (étape 5 bis). Une seule prise par (locuteur, phrase, façon de dire) : la plus récente. Chaque fichier est contrôlé :
- **écartés** : fichier vide ou illisible, mauvais format, silence, trop court (< 0,8 s), trop long pour le modèle (≥ 40 s) ;
- **gardés mais signalés** : son très faible, saturé, anormalement long (30 à 40 s).

Le rapport est écrit dans **Mon Drive → MONIA_resultats → controle_donnees_pilote.md** (copie datée gardée).
'''))
    c.append(code(r'''
# Ce que fait cette cellule : choisit les enregistrements utilisables, contrôle chaque fichier et écrit le rapport.
# Durée : environ 1 seconde par fichier (lecture dans Google Drive), soit 3 à 10 minutes la 1re fois.
import os, shutil, datetime
from IPython.display import Markdown, display
DOSSIER_RESULTATS = os.path.join(MON_DRIVE, 'MONIA_resultats')
os.makedirs(DOSSIER_RESULTATS, exist_ok=True)
DATE = datetime.datetime.now().strftime('%Y%m%d_%H%M')

# prises_validees : seulement les personnes de locuteurs_valides.txt (étape 5 bis)
trouvees, manquantes = prises_utilisables(prises_validees, lignes_vers_dicts(lignes_locuteurs), DOSSIER_SOURCE)
print('Prises actives Waci (locuteurs d\'accord) trouvées :', len(trouvees), '| fichiers introuvables :', len(manquantes))
gardees, ecartees = trier_par_controle(trouvees)
rapport = rapport_controle_pilote(gardees, ecartees, manquantes, phrases)
chemin_rapport = os.path.join(DOSSIER_RESULTATS, 'controle_donnees_pilote.md')
with open(chemin_rapport, 'w', encoding='utf-8') as f:
    f.write(rapport + '\n')
shutil.copyfile(chemin_rapport, os.path.join(DOSSIER_RESULTATS, 'controle_donnees_pilote_%s.md' % DATE))
display(Markdown(rapport))
gardees = [p for p in gardees if p['id_phrase'] in phrases]   # il faut la phrase française
if not gardees:
    raise RuntimeError("Aucun enregistrement utilisable. Enregistrez des phrases avec l'outil de collecte, puis relancez.")
'''))
    c.append(md(r'''
### Étape 8 – Voir ce qui est déjà transcrit (cache)
Les transcriptions déjà faites sont relues dans `MONIA_resultats/transcriptions_waci.csv`. La 1re fois, celles du
notebook 01 (`test_omnilingual.csv`, même modèle) sont reprises. Seules les prises **nouvelles** seront transcrites.
Mettez `RETRANSCRIRE_TOUT = True` seulement si l'ingénieur le demande (l'ancien fichier est alors gardé avec une date).
'''))
    c.append(code(r'''
# Ce que fait cette cellule : relit le cache des transcriptions et liste les prises à transcrire.
# Durée : quelques secondes (+ environ 1 seconde par nouvelle prise copiée sur le disque de Colab).
MODELE_ASR = 'omniASR_LLM_1B_v2'
LANGUE_ASR = 'wci_Latn'
RETRANSCRIRE_TOUT = False
CHEMIN_CACHE = os.path.join(DOSSIER_RESULTATS, 'transcriptions_waci.csv')
if RETRANSCRIRE_TOUT and os.path.exists(CHEMIN_CACHE):
    os.rename(CHEMIN_CACHE, CHEMIN_CACHE.replace('.csv', '_ancien_%s.csv' % DATE))
cache = lire_cache(CHEMIN_CACHE)
if not cache:
    cache = reprendre_test_omnilingual(os.path.join(DOSSIER_RESULTATS, 'test_omnilingual.csv'), MODELE_ASR)
    if cache:
        print(len(cache), 'transcription(s) reprise(s) du notebook 01.')
        ecrire_cache(CHEMIN_CACHE, cache)
a_transcrire = prises_a_transcrire(gardees, cache)
print('Déjà transcrites :', len(gardees) - len(a_transcrire), '| à transcrire maintenant :', len(a_transcrire))
DOSSIER_AUDIO = '/content/audio_pilote'
os.makedirs(DOSSIER_AUDIO, exist_ok=True)
for p in a_transcrire:
    p['chemin_local'] = os.path.join(DOSSIER_AUDIO, p['code_locuteur'] + '__' + p['nom_fichier'])
    if not os.path.exists(p['chemin_local']):
        shutil.copyfile(p['chemin_drive'], p['chemin_local'])
'''))
    c.append(md(r'''
### Étape 9 – Installer Omnilingual ASR (seulement s'il y a des prises nouvelles)
Même installation que le notebook 01 : avec le Python actuel de Colab (3.13 ou plus), un Python 3.12 **séparé**
est installé dans `/content/py312` ; **pas de redémarrage**. Si tout est déjà en cache, cette étape est sautée.
Si Colab avait Python 3.12 ou moins : la session redémarre toute seule une fois, relancez alors **Tout exécuter**.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : installe Omnilingual ASR si des prises nouvelles doivent être transcrites.
# Durée : 5 à 10 minutes la 1re fois dans la session (estimation) ; 0 seconde si rien à transcrire.
import importlib, time
if '/content' not in sys.path:
    sys.path.insert(0, '/content')
import transcrire_omnilingual as tro
importlib.reload(tro)
if not a_transcrire:
    print('Rien de nouveau à transcrire : installation sautée.')
elif tro.besoin_python_separe():
    print('Python', sys.version.split()[0], ": installation d'un Python 3.12 séparé pour Omnilingual ASR.")
    debut = time.time()
    tro.installer_python_312()
    print('Installation terminée en %.0f min. Pas besoin de redémarrer.' % ((time.time() - debut) / 60))
elif tro.installation_directe_faite():
    print('Déjà installé dans ce Python -> on continue.')
else:
    tro.installer_direct()
    print('\nInstallation terminée. La session va REDÉMARRER toute seule dans 3 secondes.')
    print('Ensuite : menu Exécution > Tout exécuter (une 2e fois).')
    time.sleep(3)
    os.kill(os.getpid(), 9)
'''))
    c.append(md(r'''
### Étape 10 – Transcrire les prises nouvelles et les ajouter au cache
Le modèle (8,5 Go) est téléchargé, chargé sur le GPU, puis écrit chaque enregistrement en Waci (`wci_Latn`).
Si quelque chose s'arrête en route, les transcriptions déjà faites sont **quand même** gardées dans le cache.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : transcrit les prises nouvelles avec Omnilingual ASR et met à jour le cache.
# Durée : 0 seconde si rien de nouveau ; sinon 10 à 15 min (téléchargement + chargement) + environ 1 à 2 s par prise
# (estimation pour la T4, non mesurée).
SORTIE_ASR = '/content/resultats_pilote_asr.json'
if a_transcrire:
    par_chemin = {p['chemin_local']: p for p in a_transcrire}
    def _vers_cache(res):
        textes = {par_chemin[ch]['uid']: t for ch, t in (res.get('transcriptions') or {}).items() if ch in par_chemin}
        cache.update(lignes_cache(a_transcrire, textes, res.get('modele', MODELE_ASR), LANGUE_ASR))
        ecrire_cache(CHEMIN_CACHE, cache)
        return len(textes)
    try:
        res = tro.transcrire_selon_python(list(par_chemin), MODELE_ASR, LANGUE_ASR, 4, sortie=SORTIE_ASR)
    except Exception:
        if os.path.exists(SORTIE_ASR):
            print('Transcriptions sauvées avant l\'arrêt :', _vers_cache(tro.lire_json(SORTIE_ASR)))
        raise
    print('Nouvelles transcriptions ajoutées au cache :', _vers_cache(res), '(modèle %s)' % res['modele'])
    if res['modele'] != MODELE_ASR:
        print('ATTENTION : le modèle plus petit', res['modele'], 'a été utilisé (manque de mémoire).')
modeles_utilises = sorted({cache[p['uid']]['modele'] for p in gardees if p['uid'] in cache})
print('Prises transcrites disponibles :', sum(1 for p in gardees if p['uid'] in cache), '/', len(gardees),
      '| modèle(s) :', ', '.join(modeles_utilises))
'''))
    c.append(md(r'''
### Étape 11 – Nettoyer le Waci écrit et découper entraînement / validation / test
**Nettoyage** (fonction `normaliser_waci`) : minuscules ; `ð` et `đ` → `ɖ` (lettres étrangères vues au test n°1) ;
ponctuation enlevée ; espaces simplifiés. On **garde** les lettres `ɖ ɛ ɔ ŋ ƒ ɣ ʋ`, les accents (tons) et le tilde.
On **ne fusionne pas** `d` et `ɖ` : ce sont deux sons différents en éwé et en Waci, même si la machine les mélange parfois.

**Découpage par phrase** (numéro `id`), avec une graine fixe (2026) :
- **test** ≈ 15 % des phrases : **jamais** montrées au modèle pendant l'apprentissage. Toutes les voix d'une phrase
  de test restent dans le test. Une phrase entrée une fois dans le test y reste pour toujours (liste gardée dans
  `MONIA_resultats/decoupage_test.csv`) ;
- **validation** ≈ 10 % des autres phrases : sert seulement à décider quand arrêter l'apprentissage (arrêt précoce) ;
- **entraînement** : le reste.
- Avec **au moins 3 personnes**, une personne (jamais la voix principale) est mise entièrement de côté :
  ses enregistrements ne servent qu'au test (`test_locuteur` = voix jamais entendue).
'''))
    c.append(code(r'''
# Ce que fait cette cellule : nettoie les transcriptions, découpe en entraînement / validation / test et le vérifie.
# Durée : quelques secondes.
import pandas as pd
CHEMIN_DECOUPAGE = os.path.join(DOSSIER_RESULTATS, 'decoupage_test.csv')
lignes = []
for p in gardees:
    if p['uid'] in cache:
        d = dict(cache[p['uid']])
        d.update({'code_locuteur': p['code_locuteur'], 'id_phrase': p['id_phrase'], 'chemin_drive': p['chemin_drive']})
        lignes.append(d)
ids_test_deja, personne_deja = lire_decoupage(CHEMIN_DECOUPAGE)
affectation = decouper_ids([l['id_phrase'] for l in lignes], ids_test_deja=ids_test_deja)
PERSONNE_TEST = choisir_personne_test(lignes, deja=personne_deja)
ecrire_decoupage(CHEMIN_DECOUPAGE, affectation, PERSONNE_TEST, phrases, ids_test_deja=ids_test_deja)
paires = construire_paires(lignes, phrases, affectation, PERSONNE_TEST)
problemes = verifier_separation(paires)
if problemes:
    raise RuntimeError('Le test n\'est pas bien séparé : ' + ' ; '.join(problemes[:5]))
entrainement = [p for p in paires if p['ensemble'] == 'entrainement']
validation = [p for p in paires if p['ensemble'] == 'validation']
test = [p for p in paires if p['ensemble'] in ('test', 'test_locuteur')]
comptes = compter(paires)
print('Vérification : aucune phrase de test et aucune personne mise de côté dans l\'entraînement. OK.')
print('Personne mise de côté pour le test :', PERSONNE_TEST or 'aucune (il faut au moins 3 personnes)')
display(pd.DataFrame([{'ensemble': k, 'enregistrements': v[0], 'phrases différentes': v[1]}
                      for k, v in sorted(comptes.items())]))
n_phrases_appr = comptes.get('entrainement', (0, 0))[1]
if n_phrases_appr < 40 or not validation or not test:
    raise RuntimeError('Trop peu de phrases pour un essai (%d phrases d\'entraînement). Il en faut au moins 40, '
                       'et 150 ou plus sont conseillées. Enregistrez davantage, puis relancez.' % n_phrases_appr)
if n_phrases_appr < 150:
    print('ATTENTION : seulement %d phrases d\'entraînement. Les scores seront très instables ; '
          'on conseille au moins 150 phrases (idéalement les 300 du corpus).' % n_phrases_appr)
pd.set_option('display.max_colwidth', 80)
display(pd.DataFrame(entrainement)[['id_phrase', 'code_locuteur', 'waci', 'francais']].head(10))
'''))
    c.append(md(r'''
### Étape 12 – Charger le traducteur NLLB-200
Téléchargement de `facebook/nllb-200-distilled-600M` (2,5 Go) depuis Hugging Face, chargement sur le GPU.
Le Waci n'existe pas dans NLLB : on lui donne le code de l'**éwé** (`ewe_Latn`), langue gbe voisine que NLLB connaît.
Le chiffre « morceaux inconnus » doit être proche de 0 % : il vérifie que les lettres `ɖ ɛ ɔ ŋ`… sont bien lues.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : installe sacrebleu (calcul des scores) et charge NLLB-200 sur le GPU.
# Durée : 2 à 5 minutes (téléchargement de 2,5 Go).
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'sacrebleu>=2.4,<3'], check=True)
import traduction_nllb as tn
importlib.reload(tn)
modele, tok, DEVICE = tn.charger_nllb()
print('Morceaux inconnus dans le Waci écrit : %.2f %%' % (100 * tn.part_inconnus(tok, [p['waci'] for p in paires])))
'''))
    c.append(md(r'''
### Étape 13 – Mesure AVANT affinage (NLLB tel quel)
On traduit les enregistrements du **test** et on compare à la phrase française attendue, avec deux scores
(de 0 à 100, plus haut = mieux) :
- **BLEU** compte les mots et groupes de mots identiques à la phrase attendue. Très sévère : un synonyme compte
  comme une erreur. Sur des phrases courtes et peu nombreuses, il varie beaucoup.
- **chrF** compare des morceaux de lettres : plus indulgent (« mangé » et « manger » se ressemblent).
  C'est le score principal du pilote.

Repères **approximatifs** (avis de l'ingénieur, pas une règle publiée) : en dessous de 10, la traduction est
presque toujours fausse ; 20 à 40 : on reconnaît souvent des mots ; au-dessus de 50 : souvent compréhensible.
Seule **votre écoute** (étape 16) dit si le sens est juste.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : traduit le test avec NLLB tel quel et calcule BLEU et chrF.
# Durée : 1 à 3 minutes.
def mesurer(nom_colonne):
    for p, t in zip(test, tn.traduire(modele, tok, [p['waci'] for p in test], DEVICE)):
        p[nom_colonne] = t
    res = {'tout le test': test,
           'phrases jamais vues': [p for p in test if p['ensemble'] == 'test'],
           'voix jamais entendue (phrases vues)': [p for p in test if p['ensemble'] == 'test_locuteur']}
    return {k: tn.scores([p[nom_colonne] for p in v], [p['francais'] for p in v]) for k, v in res.items() if v}
scores_avant = mesurer('traduction_avant')
for k, s in scores_avant.items():
    print('AVANT – %-38s : BLEU %5s | chrF %5s | %d enregistrements' % (k, s['bleu'], s['chrf'], s['n']))
'''))
    c.append(md(r'''
### Étape 14 – Affiner NLLB sur nos paires
Réglages choisis pour **peu de données** (pour éviter d'apprendre par cœur) :
- au plus `EPOQUES_MAX` passages sur les données ; après chaque passage, on traduit la **validation** ;
- **arrêt précoce** : on s'arrête si le chrF de validation ne progresse plus pendant `PATIENCE` passages, et on
  garde le **meilleur** passage (même le modèle de départ, si rien n'a fait mieux) ;
- vitesse d'apprentissage modérée, « lissage » des réponses, et le tableau des mots du modèle (40 % des nombres)
  est **gelé** (non modifié).
Vous pouvez laisser ces valeurs.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : affine NLLB (Waci écrit par la machine -> français) avec arrêt précoce.
# Durée : 3 à 10 minutes pour 100 à 300 phrases (estimation pour la T4).
EPOQUES_MAX = 12
PATIENCE = 3
TAUX = 1e-4
TAILLE_LOT = 8
LISSAGE = 0.1
GELER_PLONGEMENTS = True
debut_affinage = time.time()
historique = tn.affiner(modele, tok, DEVICE, entrainement, validation, epoques_max=EPOQUES_MAX, patience=PATIENCE,
                        taux=TAUX, taille_lot=TAILLE_LOT, lissage=LISSAGE, geler_plongements=GELER_PLONGEMENTS,
                        graine=GRAINE, arret_precoce=arret_precoce)
duree_affinage = time.time() - debut_affinage
print('Affinage terminé en %.1f min.' % (duree_affinage / 60))
display(pd.DataFrame(historique))
'''))
    c.append(md('### Étape 15 – Mesure APRÈS affinage, sur le même test\nLes résultats sont ajoutés à '
                '`MONIA_resultats/pilote_scores.csv` (historique de tous les passages).'))
    c.append(code(r'''
# Ce que fait cette cellule : traduit le même test avec le modèle affiné, compare AVANT / APRÈS et enregistre.
# Durée : 1 à 3 minutes.
import csv
scores_apres = mesurer('traduction_apres')
tableau_scores = []
for k in scores_avant:
    a, b = scores_avant[k], scores_apres[k]
    tableau_scores.append({'date': DATE, 'ensemble': k, 'enregistrements': a['n'],
                           'bleu_avant': a['bleu'], 'bleu_apres': b['bleu'], 'chrf_avant': a['chrf'], 'chrf_apres': b['chrf'],
                           'phrases_entrainement': comptes.get('entrainement', (0, 0))[1],
                           'enregistrements_entrainement': len(entrainement),
                           'meilleure_epoque': max(historique, key=lambda h: h['chrf_validation'])['epoque'],
                           'modele_asr': ', '.join(modeles_utilises), 'modele_traduction': tn.MODELE_BASE})
display(pd.DataFrame(tableau_scores))
chemin_scores = os.path.join(DOSSIER_RESULTATS, 'pilote_scores.csv')
nouveau = not os.path.exists(chemin_scores)
with open(chemin_scores, 'a', encoding='utf-8-sig' if nouveau else 'utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(tableau_scores[0]), lineterminator='\n')
    if nouveau:
        w.writeheader()
    w.writerows(tableau_scores)
from sacrebleu.metrics import CHRF
_chrf = CHRF()
for p in test:
    p['chrf_phrase_apres'] = round(_chrf.sentence_score(p['traduction_apres'], [p['francais']]).score, 1)
    p['jugement_porteur'] = ''
COLONNES_TRAD = ['id_phrase', 'ensemble', 'code_locuteur', 'francais', 'waci', 'traduction_avant', 'traduction_apres',
                 'chrf_phrase_apres', 'jugement_porteur', 'uid']
chemin_trad = os.path.join(DOSSIER_RESULTATS, 'pilote_traductions_%s.csv' % DATE)
with open(chemin_trad, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=COLONNES_TRAD, extrasaction='ignore', lineterminator='\n')
    w.writeheader()
    w.writerows(sorted(test, key=lambda p: (p['id_phrase'], p['code_locuteur'])))
print('Écrit :', chemin_scores)
print('Écrit :', chemin_trad, '(colonne jugement_porteur à remplir si vous voulez)')
'''))
    c.append(md(r'''
### Étape 16 – Écouter et juger (à faire par le porteur)
Pour chaque enregistrement du test : la phrase française **attendue**, ce que la machine a **écrit en Waci**, la
traduction **avant** et **après** affinage, et l'audio. Demandez-vous : « la traduction après affinage a-t-elle le
**même sens** que la phrase attendue ? » Notez vos impressions (par exemple « juste », « à moitié », « faux ») dans
la colonne `jugement_porteur` du fichier `pilote_traductions_<date>.csv` (Drive → MONIA_resultats → ouvrir avec
Google Sheets).
'''))
    c.append(code(r'''
# Ce que fait cette cellule : affiche le tableau d'écoute du test (phrase attendue, traductions, audio).
# Durée : quelques secondes (+ 1 s par audio lu dans le Drive).
from IPython.display import Audio, HTML
import html
MAX_ECOUTE = 60   # nombre maximal de lignes affichées
for p in sorted(test, key=lambda p: (p['id_phrase'], p['code_locuteur']))[:MAX_ECOUTE]:
    display(HTML('<hr><p><b>%s</b> (%s, %s)<br>Attendu : <b>%s</b><br>Waci écrit par la machine : <code>%s</code>'
                 '<br>Avant : %s<br>Après : <b>%s</b> (chrF %.0f)</p>'
                 % (p['id_phrase'], p['code_locuteur'], 'phrase jamais vue' if p['ensemble'] == 'test' else
                    'voix jamais entendue', html.escape(p['francais']), html.escape(p['waci']),
                    html.escape(p['traduction_avant']), html.escape(p['traduction_apres']), p['chrf_phrase_apres'])))
    display(Audio(filename=p['chemin_drive']))
if len(test) > MAX_ECOUTE:
    print('... %d autres lignes dans le fichier pilote_traductions.' % (len(test) - MAX_ECOUTE))
'''))
    c.append(md(r'''
### Étape 17 – Ranger le modèle affiné dans le Drive
Dossier **Mon Drive → MONIA_modeles → nllb600M_waci_fr_<date>** (un nouveau dossier à chaque passage, rien n'est
écrasé), avec le fichier `INFO_MODELE.md` (modèle de départ, **licence CC-BY-NC 4.0**, données, réglages, scores).
Taille : environ 1,2 Go (poids enregistrés en demi-précision). Pensez à supprimer vous-même les anciens dossiers
inutiles si votre Drive (15 Go gratuits) se remplit.
Mettez `SAUVER_MODELE = False` si le résultat ne vaut pas la place.
'''))
    c.append(code(r'''
# Ce que fait cette cellule : enregistre le modèle affiné + INFO_MODELE.md dans Mon Drive/MONIA_modeles.
# Durée : 2 à 5 minutes (écriture de 1,2 Go dans le Drive).
SAUVER_MODELE = True
if SAUVER_MODELE:
    dossier_modele = os.path.join(MON_DRIVE, 'MONIA_modeles', 'nllb600M_waci_fr_%s' % DATE)
    lignes_scores = '\n'.join('| %s | %s | %s | %s | %s | %d |' % (t['ensemble'], t['bleu_avant'], t['bleu_apres'],
                              t['chrf_avant'], t['chrf_apres'], t['enregistrements']) for t in tableau_scores)
    info = """# Modèle MONIA : Waci écrit (automatique) -> français

- Date : %s
- Modèle de départ : %s (Meta), https://huggingface.co/%s
- **Licence : CC-BY-NC 4.0** (héritée du modèle de départ) : usage NON commercial, avec mention de Meta / NLLB.
  Meta présente NLLB-200 comme un modèle de recherche, non destiné à la production.
- Langue source déclarée : `ewe_Latn` (éwé), utilisée pour le Waci écrit par Omnilingual ASR (%s, `wci_Latn`).
  Langue cible : `fra_Latn`.
- Texte d'entrée attendu : sortie d'Omnilingual ASR passée par `normaliser_waci` (entrainement/pilote.py) :
  minuscules, ð/đ -> ɖ, sans ponctuation, espaces simplifiés.
- Données : %d enregistrements d'entraînement (%d phrases), %d de validation ; projet MONIA, CC BY-NC 4.0.
- Test (jamais vu) : liste dans MONIA_resultats/decoupage_test.csv ; personne mise de côté : %s.
- Réglages : époques max %d, patience %d, taux %g, lot %d, lissage %g, plongements gelés : %s ;
  meilleure époque : %d ; durée : %.1f min ; poids enregistrés en float16.

## Scores sur le test (sacrebleu, BLEU et chrF)

| Ensemble | BLEU avant | BLEU après | chrF avant | chrF après | Enregistrements |
|---|---|---|---|---|---|
%s

## Utilisation

```python
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained(DOSSIER, src_lang='ewe_Latn', tgt_lang='fra_Latn')
modele = AutoModelForSeq2SeqLM.from_pretrained(DOSSIER)
```
""" % (DATE, tn.MODELE_BASE, tn.MODELE_BASE, ', '.join(modeles_utilises), len(entrainement),
       comptes.get('entrainement', (0, 0))[1], len(validation), PERSONNE_TEST or 'aucune', EPOQUES_MAX, PATIENCE,
       TAUX, TAILLE_LOT, LISSAGE, GELER_PLONGEMENTS, tableau_scores[0]['meilleure_epoque'], duree_affinage / 60,
       lignes_scores)
    tmp = '/content/modele_affine_%s' % DATE
    tn.sauvegarder(modele, tok, tmp, info)
    os.makedirs(os.path.dirname(dossier_modele), exist_ok=True)
    shutil.copytree(tmp, dossier_modele)   # erreur si le dossier existe déjà : on n'écrase jamais
    print('Modèle enregistré dans :', dossier_modele)
    print('Contenu :', ', '.join(sorted(os.listdir(dossier_modele))))
else:
    print('Modèle non enregistré (SAUVER_MODELE = False).')
'''))
    c.append(md(r'''
### C'est fini – que regarder et quoi envoyer

1. **Étape 15** : le chrF **après** est-il nettement au-dessus du chrF **avant** ? Si oui, le traducteur a appris
   quelque chose de nos données. Si l'écart est faible (moins de 5 points), il faut surtout **plus de phrases**.
2. **Étape 16** : votre écoute. Combien de traductions « après » ont **le bon sens** ?
3. Envoyez à l'ingénieur : `MONIA_resultats/pilote_scores.csv`, le dernier `pilote_traductions_<date>.csv` (avec
   vos jugements si possible) et `controle_donnees_pilote.md`.

**Limites à garder en tête** : le test est petit (quelques dizaines d'enregistrements), donc les scores bougent
beaucoup d'un passage à l'autre ; les erreurs d'Omnilingual ASR s'ajoutent à celles du traducteur ; NLLB n'a
jamais vu de Waci, seulement de l'éwé.
'''))
    return notebook(c, gpu=True)

# ======================================================================================
# Vérifications
# ======================================================================================

def verifier(chemin):
    with open(chemin, encoding='utf-8') as f:
        nb = json.load(f)  # JSON valide ?
    erreurs = 0
    for n, cel in enumerate(nb['cells']):
        if cel['cell_type'] != 'code':
            continue
        src = ''.join(cel['source'])
        explication = src
        if src.startswith('%%writefile'):  # cellule qui écrit un fichier : l'explication est en 2e ligne
            explication = src.split('\n', 1)[1]
        if not explication.lstrip().startswith('# Ce que fait cette cellule'):
            print('  cellule %d : ne commence pas par le commentaire d\'explication' % n)
            erreurs += 1
        lignes = [('pass  # ' + l.strip()) if l.startswith(('!', '%')) else l for l in src.split('\n')]
        try:
            compile('\n'.join(lignes), '%s[cellule %d]' % (os.path.basename(chemin), n), 'exec')
        except SyntaxError as e:
            print('  ERREUR de syntaxe :', e)
            erreurs += 1
    print('%s : %d cellules, %d erreur(s)' % (os.path.basename(chemin), len(nb['cells']), erreurs))
    return erreurs


def main():
    sorties = {'00_ranger_les_enregistrements.ipynb': notebook_00(),
               '01_test_omnilingual_waci.ipynb': notebook_01(),
               '02_pilote_waci_vers_francais.ipynb': notebook_02()}
    total = 0
    for nom, nb in sorties.items():
        chemin = os.path.join(ICI, nom)
        with open(chemin, 'w', encoding='utf-8') as f:
            json.dump(nb, f, ensure_ascii=False, indent=1)
            f.write('\n')
        total += verifier(chemin)
    return 1 if total else 0


if __name__ == '__main__':
    sys.exit(main())
