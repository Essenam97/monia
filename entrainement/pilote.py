# -*- coding: utf-8 -*-
"""
MONIA - outils du pilote « Waci parlé -> français écrit » (notebook 02_pilote_waci_vers_francais.ipynb).

La partie « OUTILS » est recopiée telle quelle dans le notebook par construire_notebooks.py.
Bibliothèque standard uniquement : testable sur le PC sans rien installer
(python -m unittest discover -s entrainement\\tests).

Contenu :
  - choix des prises utilisables (actives, piste waci, locuteur d'accord) + contrôle des fichiers ;
  - cache des transcriptions automatiques (MONIA_resultats/transcriptions_waci.csv) ;
  - normalisation simple du Waci écrit par la machine ;
  - découpage entraînement / validation / test PAR PHRASE, fixe et reproductible ;
  - mise à l'écart d'un locuteur entier quand il y a au moins 3 personnes ;
  - règle d'arrêt précoce.
"""
import csv
import datetime
import hashlib
import os
import unicodedata

try:  # sur le PC (tests). Dans Colab ces fonctions sont déjà définies plus haut dans le notebook.
    from importer_depuis_drive import controler_wav, locuteurs_publics, normaliser_prise
except ImportError:
    pass

# ======================================================================================
# OUTILS (cette partie est recopiée telle quelle dans le notebook Colab)
# ======================================================================================

GRAINE = 2026                 # graine du découpage : NE PAS CHANGER (sinon le jeu de test change)
PART_TEST = 0.15              # environ 15 % des phrases (id) vont dans le test
PART_VALIDATION = 0.10        # environ 10 % des phrases restantes servent à l'arrêt précoce
MIN_PERSONNES_POUR_TEST_LOCUTEUR = 3   # il faut au moins 3 personnes pour en mettre une de côté
MIN_PRISES_PERSONNE_TEST = 10          # une personne mise de côté doit avoir au moins 10 prises

# Remplacements de lettres (après passage en minuscules). Observés au test n°1 (2026-12-06) :
#   « ð » (lettre islandaise) apparaît à la place de « ɖ » ; « đ » (vietnamien) est ajouté par prudence.
# On NE fusionne PAS « d » et « ɖ » : ce sont deux sons différents dans les langues gbe (éwé, Waci...),
# même si la machine les confond parfois.
REMPLACEMENTS_WACI = {'ð': 'ɖ', 'đ': 'ɖ'}

COLONNES_CACHE = ['uid', 'code_locuteur', 'id_phrase', 'variante', 'nom_fichier', 'duree_s',
                  'modele', 'langue', 'transcription', 'date']
COLONNES_DECOUPAGE = ['type', 'valeur', 'francais']

# Problèmes de fichier qui n'empêchent PAS d'utiliser l'enregistrement (on les signale seulement).
PROBLEMES_TOLERES = ('son très faible', 'saturé', 'anormalement long')


def personne_de(code_locuteur):
    """code_locuteur = <code>_<appareil4> ; une même personne peut utiliser PC et iPhone -> on garde <code>."""
    return code_locuteur.rsplit('_', 1)[0] if '_' in code_locuteur else code_locuteur


def normaliser_waci(texte):
    """Normalisation simple du Waci écrit par Omnilingual ASR :
    1. forme Unicode NFC (une lettre accentuée = un seul caractère quand c'est possible) ;
    2. minuscules ;
    3. ð et đ -> ɖ ;
    4. ponctuation et symboles -> espace ;
    5. espaces multiples -> un seul espace, pas d'espace au début ni à la fin.
    Les lettres spéciales (ɖ ɛ ɔ ŋ ƒ ɣ ʋ), les accents (tons) et le tilde (voyelles nasales) sont GARDÉS."""
    t = unicodedata.normalize('NFC', str(texte or '')).lower()
    t = ''.join(REMPLACEMENTS_WACI.get(ch, ch) for ch in t)
    t = ''.join(' ' if unicodedata.category(ch).startswith(('P', 'S', 'Z', 'C')) else ch for ch in t)
    return unicodedata.normalize('NFC', ' '.join(t.split()))


# ---------------------------------------------------------------- choix des prises + contrôle

def prises_utilisables(prises_brutes, locuteurs_bruts, dossier_source, existe=os.path.isfile):
    """Prises ACTIVES de la piste WACI de locuteurs dont le consentement est « oui ».
    Une seule prise par (locuteur, phrase, variante) : la plus récente.
    Renvoie (prises_trouvees, prises_manquantes). Le surnom n'est jamais lu (locuteurs_publics)."""
    accord = {l['code_locuteur'] for l in locuteurs_publics(locuteurs_bruts)
              if l['consentement'].strip().lower() == 'oui'}
    uniques = {}
    for d in prises_brutes:
        p = normaliser_prise(d)
        if p['statut'] != 'active' or p['piste'] != 'waci' or p['code_locuteur'] not in accord:
            continue
        k = (p['code_locuteur'], p['id_phrase'], p['variante'])
        if k not in uniques or p['cle'] > uniques[k]['cle']:
            uniques[k] = p
    trouvees, manquantes = [], []
    for k in sorted(uniques):
        p = uniques[k]
        p['chemin_drive'] = os.path.join(dossier_source, p['code_locuteur'], p['nom_fichier'])
        (trouvees if existe(p['chemin_drive']) else manquantes).append(p)
    return trouvees, manquantes


def trier_par_controle(prises, controler=None):
    """Contrôle chaque fichier (controler_wav). Renvoie (gardees, ecartees).
    Écartés : vide, illisible, mauvais format, silence, trop court, trop long pour Omnilingual (40 s).
    Gardés mais signalés : son très faible, saturé, anormalement long (30 à 40 s)."""
    controler = controler or controler_wav
    gardees, ecartees = [], []
    for p in prises:
        c = controler(p['chemin_drive'])
        p['duree_reelle'] = c.get('duree_s', 0.0)
        p['avertissements'] = [x for x in c['problemes'] if x.startswith(PROBLEMES_TOLERES)]
        p['problemes_graves'] = [x for x in c['problemes'] if not x.startswith(PROBLEMES_TOLERES)]
        (ecartees if p['problemes_graves'] else gardees).append(p)
    return gardees, ecartees


def rapport_controle_pilote(gardees, ecartees, manquantes, phrases, date=None):
    """Rapport Markdown en français simple. Aucune donnée privée : seulement codes et numéros de phrase."""
    date = date or datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    l = ['# Contrôle des données – pilote Waci → français', '',
         'Date : %s. Produit par le notebook 02 (Colab).' % date, '',
         '## Résumé', '',
         '| | Nombre |', '|---|---|',
         '| Prises actives Waci (locuteurs d\'accord) trouvées dans le Drive | %d |' % (len(gardees) + len(ecartees)),
         '| Prises utilisées | %d |' % len(gardees),
         '| Prises écartées (fichier à problème) | %d |' % len(ecartees),
         '| Prises actives dont le fichier est introuvable | %d |' % len(manquantes),
         '| Phrases différentes utilisées | %d |' % len({p['id_phrase'] for p in gardees}),
         '| Personnes différentes | %d |' % len({personne_de(p['code_locuteur']) for p in gardees}),
         '| Durée totale utilisée | %.1f min |' % (sum(p.get('duree_reelle', 0.0) for p in gardees) / 60.0), '']
    par_loc = {}
    for p in gardees:
        par_loc.setdefault(p['code_locuteur'], []).append(p)
    if par_loc:
        l += ['## Par locuteur', '', '| Locuteur | Prises utilisées | Durée |', '|---|---|---|']
        for c in sorted(par_loc):
            l.append('| %s | %d | %.1f min |' % (c, len(par_loc[c]), sum(p.get('duree_reelle', 0.0) for p in par_loc[c]) / 60.0))
        l.append('')
    inconnues = sorted({p['id_phrase'] for p in gardees if p['id_phrase'] not in phrases})
    if inconnues:
        l += ['## Numéros de phrase absents de la liste des phrases', '',
              'Ces prises ne peuvent pas servir (pas de phrase française) : ' + ', '.join(inconnues), '']
    if ecartees:
        l += ['## Fichiers écartés', '', '| Locuteur | Phrase | Fichier | Problème |', '|---|---|---|---|']
        for p in ecartees:
            l.append('| %s | %s | %s | %s |' % (p['code_locuteur'], p['id_phrase'], p['nom_fichier'],
                                                  ' ; '.join(p['problemes_graves'])))
        l.append('')
    signales = [p for p in gardees if p.get('avertissements')]
    if signales:
        l += ['## Fichiers gardés mais à réécouter', '', '| Locuteur | Phrase | Fichier | Remarque |', '|---|---|---|---|']
        for p in signales:
            l.append('| %s | %s | %s | %s |' % (p['code_locuteur'], p['id_phrase'], p['nom_fichier'],
                                                  ' ; '.join(p['avertissements'])))
        l.append('')
    if manquantes:
        l += ['## Fichiers introuvables', '',
              'Prises « active » dans la feuille MONIA_suivi, mais fichier absent du dossier MONIA_enregistrements :', '',
              '| Locuteur | Phrase | Fichier attendu |', '|---|---|---|']
        for p in manquantes:
            l.append('| %s | %s | %s |' % (p['code_locuteur'], p['id_phrase'], p['nom_fichier']))
        l.append('')
    return '\n'.join(l)


# ---------------------------------------------------------------- cache des transcriptions

def lire_cache(chemin):
    """MONIA_resultats/transcriptions_waci.csv -> {uid: ligne}. Fichier absent -> {}."""
    if not os.path.exists(chemin):
        return {}
    with open(chemin, encoding='utf-8-sig', newline='') as f:
        return {l['uid']: dict(l) for l in csv.DictReader(f) if l.get('uid')}


def ecrire_cache(chemin, cache):
    """Écrit le cache trié (par phrase, locuteur, variante) en passant par un fichier temporaire."""
    lignes = sorted(cache.values(), key=lambda l: (l.get('id_phrase', ''), l.get('code_locuteur', ''),
                                                    str(l.get('variante', '')), l.get('uid', '')))
    tmp = chemin + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:  # utf-8-sig : accents OK dans Excel
        w = csv.DictWriter(f, fieldnames=COLONNES_CACHE, extrasaction='ignore', lineterminator='\n')
        w.writeheader()
        for l in lignes:
            w.writerow({c: l.get(c, '') for c in COLONNES_CACHE})
    os.replace(tmp, chemin)


def prises_a_transcrire(prises, cache):
    """Les prises dont le uid n'est pas encore dans le cache (les autres ne sont PAS retranscrites)."""
    return [p for p in prises if p['uid'] not in cache]


def lignes_cache(prises, transcriptions, modele, langue, date=None):
    """Fabrique les lignes du cache pour des prises qui viennent d'être transcrites.
    transcriptions : {uid: texte}. Une prise absente de `transcriptions` n'est pas ajoutée."""
    date = date or datetime.datetime.now().strftime('%Y-%m-%d')
    sortie = {}
    for p in prises:
        if p['uid'] not in transcriptions:
            continue
        sortie[p['uid']] = {'uid': p['uid'], 'code_locuteur': p['code_locuteur'], 'id_phrase': p['id_phrase'],
                            'variante': str(p['variante']), 'nom_fichier': p['nom_fichier'],
                            'duree_s': '%.2f' % (p.get('duree_reelle') or 0.0), 'modele': modele,
                            'langue': langue, 'transcription': transcriptions[p['uid']], 'date': date}
    return sortie


def reprendre_test_omnilingual(chemin, modele_voulu):
    """Récupère les transcriptions déjà faites par le notebook 01 (MONIA_resultats/test_omnilingual.csv),
    seulement si elles viennent du même modèle. Renvoie {uid: ligne du cache}."""
    if not os.path.exists(chemin):
        return {}
    sortie = {}
    with open(chemin, encoding='utf-8-sig', newline='') as f:
        for l in csv.DictReader(f):
            if l.get('uid') and l.get('modele') == modele_voulu:
                sortie[l['uid']] = {'uid': l['uid'], 'code_locuteur': l.get('code_locuteur', ''),
                                    'id_phrase': l.get('id_phrase', ''), 'variante': l.get('variante', ''),
                                    'nom_fichier': os.path.basename(l.get('fichier_drive', '')),
                                    'duree_s': l.get('duree_s', ''), 'modele': modele_voulu, 'langue': 'wci_Latn',
                                    'transcription': l.get('transcription', ''), 'date': 'notebook 01'}
    return sortie


# ---------------------------------------------------------------- découpage entraînement / validation / test

def _tirage(sel, id_phrase, graine):
    """Nombre « au hasard » entre 0 et 1, toujours le même pour un même id et une même graine."""
    h = hashlib.sha1(('%s:%s:%s' % (graine, sel, id_phrase)).encode('utf-8')).hexdigest()
    return int(h[:12], 16) / float(16 ** 12)


def decouper_ids(ids, ids_test_deja=(), graine=GRAINE, part_test=PART_TEST, part_validation=PART_VALIDATION):
    """{id_phrase: 'test' | 'validation' | 'entrainement'}.
    - Chaque id est tiré au sort SEUL (avec la graine) : ajouter de nouvelles phrases ne change pas la place
      des anciennes. Une phrase du test le reste donc pour toujours.
    - Les id déjà dans le test d'une fois précédente (ids_test_deja) restent dans le test.
    - S'il y a au moins 7 phrases et que le tirage n'en met aucune en test (ou en validation), on prend
      celle qui a le plus petit tirage (pour avoir toujours un test non vide)."""
    ids = sorted(set(ids))
    deja = set(ids_test_deja)
    aff = {}
    for i in ids:
        if i in deja or _tirage('test', i, graine) < part_test:
            aff[i] = 'test'
        elif _tirage('validation', i, graine) < part_validation:
            aff[i] = 'validation'
        else:
            aff[i] = 'entrainement'
    if len(ids) >= 7:
        for nom, sel in (('test', 'test'), ('validation', 'validation')):
            if nom not in aff.values():
                libres = [i for i in ids if aff[i] == 'entrainement']
                if libres:
                    aff[min(libres, key=lambda i: _tirage(sel, i, graine))] = nom
    return aff


def choisir_personne_test(prises, deja=None, min_personnes=MIN_PERSONNES_POUR_TEST_LOCUTEUR,
                          min_prises=MIN_PRISES_PERSONNE_TEST):
    """Personne (code sans appareil) mise entièrement de côté pour le test, ou None.
    - Il faut au moins `min_personnes` personnes ; la voix principale (celle qui a le plus de prises) n'est
      jamais mise de côté.
    - Si une personne avait déjà été choisie (`deja`) et a toujours des prises, on la garde.
    - Sinon : parmi les autres personnes ayant au moins `min_prises` prises, celle qui en a le MOINS
      (on retire ainsi le moins possible de données à l'entraînement)."""
    compte = {}
    for p in prises:
        k = personne_de(p['code_locuteur'])
        compte[k] = compte.get(k, 0) + 1
    if len(compte) < min_personnes:
        return None
    principale = max(sorted(compte), key=lambda k: compte[k])
    if deja and deja in compte and deja != principale:
        return deja
    autres = [k for k in sorted(compte) if k != principale and compte[k] >= min_prises]
    if not autres:
        return None
    return min(autres, key=lambda k: (compte[k], k))


def lire_decoupage(chemin):
    """MONIA_resultats/decoupage_test.csv -> (ids_test, personne_test ou None)."""
    if not os.path.exists(chemin):
        return set(), None
    ids, pers = set(), None
    with open(chemin, encoding='utf-8-sig', newline='') as f:
        for l in csv.DictReader(f):
            if l.get('type') == 'phrase':
                ids.add(l['valeur'])
            elif l.get('type') == 'personne' and l.get('valeur'):
                pers = l['valeur']
    return ids, pers


def ecrire_decoupage(chemin, affectation, personne_test, phrases, ids_test_deja=()):
    """Écrit la liste des id de test (+ la personne mise de côté). Les anciens id de test sont gardés."""
    ids = sorted({i for i, e in affectation.items() if e == 'test'} | set(ids_test_deja))
    with open(chemin, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLONNES_DECOUPAGE, lineterminator='\n')
        w.writeheader()
        for i in ids:
            w.writerow({'type': 'phrase', 'valeur': i, 'francais': phrases.get(i, '')})
        if personne_test:
            w.writerow({'type': 'personne', 'valeur': personne_test, 'francais': ''})
    return ids


def construire_paires(lignes, phrases, affectation, personne_test=None):
    """lignes : dict avec uid, code_locuteur, id_phrase, transcription (texte brut de la machine).
    Renvoie des paires {..., 'waci', 'francais', 'ensemble'} ; ensemble =
      'entrainement' | 'validation' | 'test' (phrase jamais vue) |
      'test_locuteur' (voix jamais entendue, mais phrase vue à l'entraînement dite par d'autres).
    Sont ignorées : les transcriptions vides après normalisation et les phrases sans texte français."""
    paires = []
    for l in lignes:
        waci = normaliser_waci(l.get('transcription', ''))
        fr = phrases.get(l['id_phrase'], '').strip()
        if not waci or not fr or l['id_phrase'] not in affectation:
            continue
        ens = affectation[l['id_phrase']]
        if personne_test and personne_de(l['code_locuteur']) == personne_test and ens != 'test':
            ens = 'test_locuteur'
        d = dict(l)
        d.update({'waci': waci, 'francais': fr, 'ensemble': ens})
        paires.append(d)
    return paires


def verifier_separation(paires):
    """Liste des problèmes (vide = tout va bien) : une phrase de test ou une personne mise de côté
    ne doit JAMAIS apparaître dans l'entraînement ni dans la validation."""
    appr = [p for p in paires if p['ensemble'] in ('entrainement', 'validation')]
    test_ids = {p['id_phrase'] for p in paires if p['ensemble'] == 'test'}
    pers_test = {personne_de(p['code_locuteur']) for p in paires if p['ensemble'] == 'test_locuteur'}
    pb = []
    for p in appr:
        if p['id_phrase'] in test_ids:
            pb.append('phrase de test %s présente en %s' % (p['id_phrase'], p['ensemble']))
        if personne_de(p['code_locuteur']) in pers_test:
            pb.append('personne mise de côté présente en %s (%s)' % (p['ensemble'], p['uid']))
    return pb


def compter(paires):
    """{ensemble: (nb paires, nb phrases différentes)}."""
    c = {}
    for p in paires:
        n, ids = c.get(p['ensemble'], (0, set()))
        c[p['ensemble']] = (n + 1, ids | {p['id_phrase']})
    return {k: (n, len(ids)) for k, (n, ids) in c.items()}


# ---------------------------------------------------------------- arrêt précoce

def arret_precoce(scores, patience):
    """scores : score de validation après chaque époque (plus haut = mieux).
    Renvoie (numéro de la meilleure époque, faut-il arrêter ?).
    On arrête quand le meilleur score n'a pas été battu depuis `patience` époques."""
    if not scores:
        return None, False
    meilleur = max(range(len(scores)), key=lambda k: (scores[k], -k))  # en cas d'égalité : la plus ancienne
    return meilleur, (len(scores) - 1 - meilleur) >= patience

# ======================================================================================
# FIN DES OUTILS
# ======================================================================================
