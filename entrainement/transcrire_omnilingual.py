# -*- coding: utf-8 -*-
r"""
Transcription Omnilingual ASR pour MONIA (utilisé par le notebook 01, copié tel quel dans Colab).

Pourquoi ce fichier ?
Omnilingual ASR 0.2.0 et fairseq2 n'existent que pour Python 3.10 à 3.12. Si Colab a un Python plus récent
(3.13 ou plus), le notebook installe un Python 3.12 SÉPARÉ (dans /content/py312, avec l'outil « uv ») et lance
ce fichier avec ce Python 3.12, comme un programme indépendant :

    /content/py312/bin/python -s -u transcrire_omnilingual.py --entree liste.json --sortie resultats.json \
        --modele omniASR_LLM_1B_v2 --langue wci_Latn --taille-lot 4

Il lit la liste des fichiers WAV (liste.json), transcrit, et écrit resultats.json, que le notebook relit.
Si Colab a Python 3.12 ou moins, le notebook installe tout dans son propre Python et appelle executer() directement.

Ce fichier n'importe torch et omnilingual_asr qu'à l'intérieur des fonctions qui en ont besoin :
le notebook peut donc l'importer même dans un Python où ces paquets n'existent pas.
Sources des commandes uv (vérifiées le 6 décembre 2026) : https://docs.astral.sh/uv/pip/environments/
et https://docs.astral.sh/uv/reference/cli/ (uv venv --python/--seed/--clear, uv pip install --python).
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
import traceback

DOSSIER_PY312 = '/content/py312'
PYTHON_312 = DOSSIER_PY312 + '/bin/python'
INDEX_TORCH = 'https://download.pytorch.org/whl/cu126'
INDEX_FAIRSEQ2 = 'https://fair.pkg.atmeta.com/fairseq2/whl/pt2.8.0/cu126'
PAQUETS_TORCH = ['torch==2.8.0', 'torchaudio==2.8.0']
PAQUET_FAIRSEQ2 = 'fairseq2[arrow]>=0.5.2,<=0.6.0'
PAQUET_OMNI = 'omnilingual-asr==0.2.0'
PAQUET_PYARROW = 'pyarrow==18.1.0'  # accepte NumPy 1.x et 2.x
SCRIPT = os.path.abspath(__file__)


# --------------------------------------------------------------------------------------
# Petits outils (Python standard uniquement)
# --------------------------------------------------------------------------------------

def besoin_python_separe(version=None):
    """True si le Python actuel est trop récent pour Omnilingual ASR 0.2.0 (3.13 ou plus)."""
    return tuple((version or sys.version_info)[:2]) >= (3, 13)


def env_propre(env_supp=None):
    """Variables d'environnement pour lancer l'autre Python sans mélanger les deux installations.
    Colab définit PYTHONPATH (paquets du Python principal) : on l'enlève, ainsi que les réglages pip/uv."""
    env = {k: v for k, v in os.environ.items()
           if k not in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'VIRTUAL_ENV')
           and not k.startswith(('UV_', 'PIP_'))}
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUNBUFFERED'] = '1'
    if env_supp:
        env.update(env_supp)
    return env


def ecrire_json(chemin, donnees):
    """Écrit un JSON en passant par un fichier temporaire (jamais de fichier à moitié écrit)."""
    tmp = chemin + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(donnees, f, ensure_ascii=False, indent=1)
    os.replace(tmp, chemin)


def lire_json(chemin):
    with open(chemin, encoding='utf-8') as f:
        return json.load(f)


def executer_etape(titre, cmd, env=None, afficher=print, montrer_sortie=False):
    """Lance une commande d'installation. Message simple si tout va bien ; sortie complète si échec."""
    afficher('... ' + titre)
    debut = time.time()
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding='utf-8', errors='replace', env=env)
        code, sortie = r.returncode, r.stdout
    except OSError as e:
        code, sortie = -1, repr(e)
    if code != 0:
        afficher('ÉCHEC de cette étape (code %s). Commande :' % code)
        afficher('    ' + ' '.join(cmd))
        afficher('----- sortie complète de la commande -----')
        afficher(sortie or '(rien)')
        afficher('----- fin de la sortie -----')
        return False
    afficher('    OK (%.0f s)' % (time.time() - debut))
    if montrer_sortie and sortie.strip():
        afficher('    ' + sortie.strip())
    return True


def nom_repli_petit(modele):
    """Modèle plus petit à essayer si la mémoire manque (1B -> 300M), sinon None."""
    return modele.replace('_1B', '_300M') if '_1B' in modele else None


# --------------------------------------------------------------------------------------
# Installation
# --------------------------------------------------------------------------------------

def python_312_pret(python=PYTHON_312):
    """True si le Python 3.12 séparé existe et sait importer torch, fairseq2 et omnilingual_asr."""
    if not os.path.exists(python):
        return False
    r = subprocess.run([python, '-s', '-c', 'import torch, fairseq2, omnilingual_asr'],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env_propre())
    return r.returncode == 0


def installer_python_312(dossier=DOSSIER_PY312, afficher=print):
    """Installe un Python 3.12 séparé + torch 2.8.0 (CUDA 12.6) + fairseq2 0.6 + omnilingual-asr 0.2.0.
    Renvoie le chemin du Python 3.12. Lève RuntimeError en cas d'échec (après avoir affiché l'erreur complète)."""
    python = os.path.join(dossier, 'bin', 'python')
    if python_312_pret(python):
        afficher('Déjà installé dans ' + dossier + ' -> on continue.')
        return python
    env = env_propre()
    uv = [sys.executable, '-m', 'uv']
    uv_pip = uv + ['pip', 'install', '--python', python]
    etapes = [
        ("Installation de l'outil « uv » (quelques secondes)", [sys.executable, '-m', 'pip', 'install', '-q', 'uv']),
        ('Installation de la bibliothèque audio libsndfile (quelques secondes)',
         ['apt-get', '-qq', 'install', '-y', 'libsndfile1']),
        ('Téléchargement d\'un Python 3.12 séparé dans %s (environ 30 secondes)' % dossier,
         uv + ['venv', '--clear', '--seed', '--python', '3.12', dossier]),
        ('Installation de PyTorch 2.8.0 pour GPU (gros téléchargement : 2 à 5 minutes)',
         uv_pip + PAQUETS_TORCH + ['--index-url', INDEX_TORCH]),
        ('Installation de fairseq2 0.6 (environ 1 minute)',
         uv_pip + [PAQUET_FAIRSEQ2, '--extra-index-url', INDEX_FAIRSEQ2]),
    ]
    for titre, cmd in etapes:
        if not executer_etape(titre, cmd, env=env, afficher=afficher):
            raise RuntimeError("L'installation a échoué (voir le message complet au-dessus). "
                               "Copiez tout le texte à partir de « ÉCHEC » et envoyez-le à l'ingénieur.")
    titre = 'Installation de omnilingual-asr 0.2.0 (1 à 3 minutes, dont la compilation de kenlm)'
    ok = executer_etape(titre, uv_pip + [PAQUET_OMNI, '--extra-index-url', INDEX_FAIRSEQ2], env=env, afficher=afficher)
    if not ok:
        # Secours : pip du Python 3.12, qui sait ignorer « Requires-Python <=3.12 ».
        afficher('Deuxième essai avec pip (--ignore-requires-python)...')
        ok = executer_etape(titre, [python, '-m', 'pip', 'install', '-q', '--ignore-requires-python', PAQUET_OMNI,
                                    '--extra-index-url', INDEX_FAIRSEQ2], env=env, afficher=afficher)
    if not ok:
        raise RuntimeError("L'installation de omnilingual-asr a échoué (voir le message complet au-dessus). "
                           "Copiez tout le texte à partir de « ÉCHEC » et envoyez-le à l'ingénieur.")
    # Les pyarrow récents exigent NumPy >= 2, alors que l'installation garde NumPy 1.26 (erreur vue sur Colab).
    if not executer_etape('Ajustement de pyarrow (compatible NumPy 1.x)', uv_pip + [PAQUET_PYARROW], env=env,
                          afficher=afficher):
        raise RuntimeError("L'installation a échoué (voir le message complet au-dessus). "
                           "Copiez tout le texte à partir de « ÉCHEC » et envoyez-le à l'ingénieur.")
    verif = ('import importlib.metadata as md, torch, fairseq2, omnilingual_asr; '
             'print("torch", md.version("torch"), "| fairseq2", md.version("fairseq2"), '
             '"| omnilingual-asr", md.version("omnilingual-asr"), "| GPU visible :", torch.cuda.is_available())')
    if not executer_etape('Vérification de l\'installation', [python, '-s', '-c', verif], env=env, afficher=afficher,
                          montrer_sortie=True):
        raise RuntimeError("Le Python 3.12 est installé mais n'arrive pas à charger le modèle (voir au-dessus). "
                           "Envoyez ce message à l'ingénieur.")
    return python


def installation_directe_faite():
    """Mode Python <= 3.12 : True si torch 2.8.0, fairseq2 et omnilingual-asr sont déjà dans ce Python."""
    import importlib.metadata as md

    def version(paquet):
        try:
            return md.version(paquet)
        except md.PackageNotFoundError:
            return None
    return bool(version('omnilingual-asr') and (version('torch') or '').startswith('2.8.0') and version('fairseq2'))


def installer_direct(afficher=print):
    """Mode Python <= 3.12 : installation dans le Python de Colab (il faudra redémarrer la session ensuite)."""
    pip = [sys.executable, '-m', 'pip', 'install', '-q']
    etapes = [
        ('Installation de la bibliothèque audio libsndfile', ['apt-get', '-qq', 'install', '-y', 'libsndfile1']),
        ('Installation de PyTorch 2.8.0 pour GPU (2 à 5 minutes)', pip + PAQUETS_TORCH + ['--index-url', INDEX_TORCH]),
        ('Installation de fairseq2 0.6', pip + [PAQUET_FAIRSEQ2, '--extra-index-url', INDEX_FAIRSEQ2]),
        # --ignore-requires-python : le paquet indique « Python <=3.12 », ce que pip refuse pour 3.12.x (ex. 3.12.11).
        ('Installation de omnilingual-asr 0.2.0', pip + ['--ignore-requires-python', PAQUET_OMNI]),
        ('Ajustement de pyarrow (compatible NumPy 1.x)', pip + [PAQUET_PYARROW]),
    ]
    for titre, cmd in etapes:
        if not executer_etape(titre, cmd, afficher=afficher):
            raise RuntimeError("L'installation a échoué (voir le message complet au-dessus). "
                               "Copiez tout le texte à partir de « ÉCHEC » et envoyez-le à l'ingénieur.")


# --------------------------------------------------------------------------------------
# Modèle (s'exécute là où torch et omnilingual_asr sont installés)
# --------------------------------------------------------------------------------------

def _manque_memoire(e):
    import torch
    classe = getattr(torch.cuda, 'OutOfMemoryError', None)
    return (classe is not None and isinstance(e, classe)) or 'out of memory' in str(e).lower()


def _signe_de_vie(message, afficher, toutes_les=60):
    """Affiche un message toutes les 60 s pendant une longue attente (téléchargement du modèle)."""
    arret = threading.Event()
    debut = time.time()

    def boucle():
        while not arret.wait(toutes_les):
            afficher('    ... %s (%d min écoulées)' % (message, (time.time() - debut) // 60))
    threading.Thread(target=boucle, daemon=True).start()
    return arret


def charger_avec_repli(modele, afficher=print):
    """Charge le modèle sur le GPU (bfloat16 si le GPU le gère bien, sinon float32 comme sur T4).
    Mémoire insuffisante -> essaie la version 300M. Nom inconnu (« _v2 ») -> essaie le nom sans « _v2 ».
    Renvoie (pipeline, nom_du_modele_chargé, précision)."""
    import gc
    import torch
    from omnilingual_asr.models.inference.pipeline import ASRInferencePipeline
    if not torch.cuda.is_available():
        raise RuntimeError("Pas de GPU visible. Menu Exécution > Modifier le type d'exécution > T4 GPU.")
    majeur, _ = torch.cuda.get_device_capability()
    # La T4 (génération 7.5) ne calcule pas efficacement en bfloat16 : float32 (plus de mémoire, mais sûr).
    precision = torch.bfloat16 if majeur >= 8 else torch.float32
    afficher('GPU : %s | précision choisie : %s' % (torch.cuda.get_device_name(), str(precision).replace('torch.', '')))
    candidats = [modele]
    while True:
        carte = candidats.pop(0)
        afficher('Chargement du modèle %s (le 1er téléchargement peut prendre 5 à 10 minutes)...' % carte)
        debut = time.time()
        arret = _signe_de_vie('téléchargement / chargement en cours', afficher)
        try:
            pipe = ASRInferencePipeline(model_card=carte, device='cuda', dtype=precision)
        except Exception as e:
            arret.set()
            afficher('Échec du chargement de %s : %s' % (carte, repr(e)[:300]))
            gc.collect()
            torch.cuda.empty_cache()
            petit = nom_repli_petit(carte)
            if _manque_memoire(e) and petit:
                afficher('Mémoire GPU insuffisante : on essaie le modèle plus petit ' + petit)
                candidats.insert(0, petit)
            elif carte.endswith('_v2'):
                # La version installée ne connaît peut-être pas encore les noms « _v2 ».
                afficher('Nouvel essai avec le nom de la 1re version : ' + carte[:-3])
                candidats.insert(0, carte[:-3])
            else:
                raise
            continue
        arret.set()
        afficher('Modèle %s chargé en %.0f s ; mémoire GPU utilisée : %.1f Go'
                 % (carte, time.time() - debut, torch.cuda.memory_allocated() / 1e9))
        return pipe, carte, precision


def transcrire_tout(pipe, chemins, langue, taille_lot, afficher=print, apres_lot=None):
    """Transcrit par petits lots ; si la mémoire GPU manque pour un lot, refait ce lot fichier par fichier."""
    import torch
    textes = []
    debut = time.time()
    for k in range(0, len(chemins), taille_lot):
        lot = list(chemins[k:k + taille_lot])

        def options(n):
            o = {'batch_size': n}
            if langue:  # les modèles CTC ignorent la langue : on ne la passe pas
                o['lang'] = [langue] * n
            return o
        try:
            t = pipe.transcribe(lot, **options(len(lot)))
        except Exception as e:
            if not _manque_memoire(e):
                raise
            torch.cuda.empty_cache()
            t = [pipe.transcribe([ch], **options(1))[0] for ch in lot]
        textes += [str(x) for x in t]
        afficher('%d/%d transcrits (%.0f s)' % (len(textes), len(chemins), time.time() - debut))
        if apres_lot:
            apres_lot(textes)
    return textes


def executer(chemins, modele, langue, taille_lot=4, sortie=None, afficher=print):
    """Charge le modèle, transcrit, libère la mémoire GPU. Renvoie un dict (et l'écrit dans « sortie » si donné)."""
    import gc
    import torch
    if langue:
        from omnilingual_asr.models.wav2vec2_llama.lang_ids import supported_langs
        if langue not in supported_langs:
            raise RuntimeError(langue + ' absent de la liste des langues du modèle !')
        afficher('%s fait bien partie des %d langues prises en charge.' % (langue, len(supported_langs)))
    debut = time.time()
    pipe, carte, precision = charger_avec_repli(modele, afficher=afficher)
    resultat = {'modele_demande': modele, 'modele': carte, 'langue': langue or '',
                'precision': str(precision).replace('torch.', ''), 'gpu': torch.cuda.get_device_name(),
                'duree_chargement_s': round(time.time() - debut, 1), 'duree_transcription_s': None,
                'nb_total': len(chemins), 'transcriptions': {}, 'termine': False}

    def sauver(textes):
        resultat['transcriptions'] = dict(zip(chemins, textes))
        if sortie:
            ecrire_json(sortie, resultat)
    debut = time.time()
    textes = transcrire_tout(pipe, chemins, langue, taille_lot, afficher=afficher, apres_lot=sauver)
    resultat['duree_transcription_s'] = round(time.time() - debut, 1)
    resultat['termine'] = True
    sauver(textes)
    del pipe
    gc.collect()
    torch.cuda.empty_cache()
    return resultat


# --------------------------------------------------------------------------------------
# Lancement depuis le notebook (Python principal de Colab)
# --------------------------------------------------------------------------------------

def _tue_par_le_systeme(code):
    """Code de retour d'un programme arrêté de force (signal), le plus souvent par manque de RAM."""
    return code < 0 or code == 137


def lancer_transcription(python, chemins, sortie, modele, langue, taille_lot=4, repli_auto=True,
                         env_supp=None, afficher=print, script=None):
    """Lance ce fichier avec un autre Python (le 3.12 séparé), affiche sa progression et relit ses résultats.
    En cas d'échec : affiche la sortie d'erreur complète, puis lève RuntimeError.
    Si le programme est tué (RAM) avant toute transcription : un essai automatique avec le modèle 300M."""
    script = script or SCRIPT
    entree = os.path.splitext(sortie)[0] + '_entree.json'
    erreurs = os.path.splitext(sortie)[0] + '_erreurs.txt'
    ecrire_json(entree, list(chemins))
    if os.path.exists(sortie):
        os.remove(sortie)
    cmd = [python, '-s', '-u', script, '--entree', entree, '--sortie', sortie, '--modele', modele,
           '--taille-lot', str(taille_lot)] + (['--langue', langue] if langue else [])
    afficher('Lancement de la transcription avec le Python séparé (modèle %s, %d fichiers)...' % (modele, len(chemins)))
    with open(erreurs, 'w', encoding='utf-8') as ferr:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=ferr, text=True, encoding='utf-8',
                              errors='replace', env=env_propre(env_supp)) as p:
            for ligne in p.stdout:
                afficher('   ' + ligne.rstrip())
            code = p.wait()
    res = lire_json(sortie) if os.path.exists(sortie) else None
    if code == 0 and res and res.get('termine'):
        return res
    with open(erreurs, encoding='utf-8', errors='replace') as f:
        texte_erreur = f.read()
    afficher('ÉCHEC de la transcription (code de sortie %s).' % code)
    afficher('----- sortie d\'erreur complète du programme -----')
    afficher(texte_erreur.strip() or '(vide)')
    afficher('----- fin de la sortie d\'erreur -----')
    deja = len((res or {}).get('transcriptions') or {})
    if _tue_par_le_systeme(code):
        afficher('Le programme a été arrêté de force, le plus souvent par manque de mémoire (RAM).')
        petit = nom_repli_petit(modele)
        if repli_auto and petit and not deja:
            afficher('Nouvel essai automatique avec le modèle plus petit : ' + petit)
            return lancer_transcription(python, chemins, sortie, petit, langue, taille_lot, repli_auto=False,
                                        env_supp=env_supp, afficher=afficher, script=script)
    raise RuntimeError("La transcription a échoué (%d fichier(s) transcrit(s) sur %d avant l'arrêt). "
                       "Copiez tout le texte à partir de « ÉCHEC » et envoyez-le à l'ingénieur." % (deja, len(chemins)))


def transcrire_selon_python(chemins, modele, langue, taille_lot, sortie, afficher=print):
    """Choisit le bon chemin : Python séparé si Colab a Python 3.13+, sinon directement dans ce Python."""
    if besoin_python_separe():
        return lancer_transcription(PYTHON_312, chemins, sortie, modele, langue, taille_lot, afficher=afficher)
    return executer(chemins, modele, langue, taille_lot, sortie=sortie, afficher=afficher)


# --------------------------------------------------------------------------------------
# Programme (lancé par le Python 3.12 séparé)
# --------------------------------------------------------------------------------------

def main(argv=None):
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding='utf-8', line_buffering=True)
        except AttributeError:
            pass
    a = argparse.ArgumentParser(description='Transcription Omnilingual ASR (MONIA)')
    a.add_argument('--entree', required=True, help='JSON : liste des chemins WAV')
    a.add_argument('--sortie', required=True, help='JSON écrit par ce programme')
    a.add_argument('--modele', required=True)
    a.add_argument('--langue', default='', help='ex. wci_Latn (vide pour les modèles CTC)')
    a.add_argument('--taille-lot', type=int, default=4)
    args = a.parse_args(argv)
    print('Python %s : démarrage.' % sys.version.split()[0])
    try:
        chemins = lire_json(args.entree)
        executer(chemins, args.modele, args.langue or None, args.taille_lot, sortie=args.sortie)
    except Exception:
        traceback.print_exc()
        print('Erreur : voir la sortie d\'erreur.')
        return 1
    print('Terminé : résultats écrits dans', args.sortie)
    return 0


if __name__ == '__main__':
    sys.exit(main())
