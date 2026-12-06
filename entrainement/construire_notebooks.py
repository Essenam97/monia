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


def cellule_outils(titre):
    imports, corps = [], []
    for m in ('importer_depuis_drive.py', 'stabilite.py'):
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

1. il lit la feuille Google `MONIA_suivi` (onglet « prises ») : **le statut fait foi** ;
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
               DOSSIER_SOURCE, DOSSIER_ENREG, ids_phrases=set(phrases))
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
'''))
    c.append(md('### Étape 6 – Contrôler les fichiers et écrire le rapport'))
    c.append(code(r'''
# Ce que fait cette cellule : vérifie chaque enregistrement rangé et écrit MONIA_donnees/controle_donnees.md.
# Durée : environ 1 seconde par fichier.
from IPython.display import Markdown, display
resultats = controler_dossier(DOSSIER_ENREG, phrases)
texte = rapport_controle(DOSSIER_ENREG, resultats, bilan['problemes'], phrases, origine='notebook Colab 00')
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
    c.append(md('### Étape 7 – Charger la liste des phrases françaises'))
    c.append(code(LIRE_PHRASES))
    c.append(md(r'''
### Étape 8 – Choisir jusqu'à 50 enregistrements
On garde seulement les prises **actives** de la piste **waci** (le statut de la feuille fait foi), de locuteurs ayant
donné leur accord. Priorité : phrases dites par plusieurs **personnes** (une personne = un code, même si elle a utilisé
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
prises = [normaliser_prise(d) for d in lignes_vers_dicts(lignes_prises)]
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
               '01_test_omnilingual_waci.ipynb': notebook_01()}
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
