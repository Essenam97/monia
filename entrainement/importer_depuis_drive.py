# -*- coding: utf-8 -*-
r"""
MONIA - rangement des enregistrements reçus dans Google Drive.

Ce fichier sert à DEUX endroits :

1. Dans Google Colab (notebook 00_ranger_les_enregistrements.ipynb) : le notebook contient une copie
   de la partie « OUTILS » ci-dessous. Il lit la feuille MONIA_suivi, range les fichiers du dossier
   Drive MONIA_enregistrements dans MONIA_donnees/enregistrements/ et écrit un rapport de contrôle.

2. Sur le PC Windows (Python 3.10 ou plus récent, AUCUNE bibliothèque à installer) :
       python entrainement\importer_depuis_drive.py "C:\Users\HP\Downloads\MONIA_donnees-xxxx.zip"
   copie le dossier MONIA_donnees téléchargé depuis Drive dans MONIA\enregistrements\ et écrit
   docs\controle_donnees.md.

Règles respectées partout :
  - on ne supprime jamais un fichier et on n'écrase jamais un fichier existant (ouverture « xb ») ;
  - le statut de la feuille « prises » fait foi : une prise « rejetee » va dans _rejetes/ ;
  - le surnom (colonne privée de l'onglet « locuteurs ») n'est jamais recopié : locuteurs.csv ne
    contient que code_locuteur,sexe,tranche_age,region,consentement.

Bibliothèque standard Python uniquement (pas de numpy/pandas), pour tourner aussi sur le PC.
"""
import array
import csv
import datetime
import hashlib
import math
import os
import re
import shutil
import sys
import unicodedata
import wave

# ======================================================================================
# OUTILS (cette partie est recopiée telle quelle dans les notebooks Colab)
# ======================================================================================

COLONNES_LOCUTEURS_PUBLIQUES = ['code_locuteur', 'sexe', 'tranche_age', 'region', 'consentement']
COLONNES_JOURNAL = ['date', 'action', 'fichier', 'ancien_fichier', 'uid', 'sha1']
COLONNES_PROBLEMES = ['type', 'code_locuteur', 'id_phrase', 'uid', 'detail']

# Mêmes seuils que l'application de collecte (app_collecte/outils.js, SEUILS) + limite d'Omnilingual ASR.
SEUIL_DUREE_MIN = 0.8        # secondes : en dessous = trop court
SEUIL_DUREE_MAX = 30.0       # secondes : au-dessus = anormalement long
SEUIL_DUREE_OMNI = 40.0      # secondes : Omnilingual ASR (CTC/LLM) refuse l'audio de 40 s ou plus
SEUIL_PIC_SILENCE = 0.01     # pic sous ce seuil = silence total
SEUIL_PIC_FAIBLE = 0.05      # pic sous ce seuil = son très faible
SEUIL_SATURATION = 0.99      # échantillon considéré saturé au-dessus
SEUIL_PART_SATUREE = 0.01    # plus de 1 % d'échantillons saturés = son saturé


def code_locuteur_de(code, appareil):
    """Même règle que Code.gs (nomDossierLocuteur_) : <code>_<4 premiers caractères de l'appareil>."""
    return '%s_%s' % (str(code).strip(), str(appareil).strip()[:4])


def normaliser_id(valeur):
    """La feuille Google transforme souvent '00012' en 12 : on remet les 5 chiffres."""
    s = str(valeur).strip()
    if s.endswith('.0') and s[:-2].isdigit():
        s = s[:-2]
    if s.isdigit():
        s = s.zfill(5)
    return s


def nombre(valeur, defaut=None):
    """Lit un nombre écrit à la française ('3,52') ou à l'anglaise ('3.52')."""
    s = str(valeur).strip()
    for c in ('\u202f', '\xa0', ' '):
        s = s.replace(c, '')
    s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return defaut


def cle_de_uid(uid):
    """Le uid finit par la clé locale de l'appareil (nombre croissant) : sert à savoir quelle prise est la plus récente."""
    dernier = str(uid).rsplit('_', 1)[-1]
    return int(dernier) if dernier.isdigit() else -1


def lignes_vers_dicts(lignes):
    """Liste de lignes (1re ligne = en-têtes), comme renvoyée par gspread get_all_values(), vers liste de dict."""
    if not lignes:
        return []
    entete = [str(c).strip() for c in lignes[0]]
    sortie = []
    for ligne in lignes[1:]:
        valeurs = [str(x) for x in ligne]
        if not any(v.strip() for v in valeurs):
            continue
        valeurs += [''] * (len(entete) - len(valeurs))
        sortie.append(dict(zip(entete, valeurs)))
    return sortie


def lire_csv(chemin):
    with open(chemin, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def lire_phrases(chemin):
    """corpus/phrases.csv -> {id: phrase française}."""
    return {normaliser_id(l['id']): l['francais'] for l in lire_csv(chemin)}


def normaliser_prise(d):
    """Une ligne de l'onglet « prises » -> dict propre (types corrigés)."""
    uid = str(d.get('uid', '')).strip()
    code = str(d.get('code', '')).strip()
    appareil = str(d.get('appareil', '')).strip()
    v = nombre(d.get('variante', ''), 1) or 1
    variante = max(1, int(v))
    nom = str(d.get('nom_fichier', '')).strip() or (uid + '.wav')
    return {
        'uid': uid,
        'code': code,
        'appareil': appareil,
        'code_locuteur': code_locuteur_de(code, appareil),
        'id_phrase': normaliser_id(d.get('id_phrase', '')),
        'variante': variante,
        'piste': str(d.get('piste', '')).strip().lower(),
        'statut': str(d.get('statut', '')).strip().lower(),
        'motif': str(d.get('motif', '')).strip(),
        'duree_s': nombre(d.get('duree_s', '')),
        'date': str(d.get('date', '')).strip(),
        'nom_fichier': nom,
        'cle': cle_de_uid(uid),
    }


def locuteurs_publics(lignes_locuteurs):
    """Onglet « locuteurs » -> UNIQUEMENT les 5 colonnes publiques. Le surnom n'est jamais lu ni recopié."""
    sortie = []
    for d in lignes_locuteurs:
        code = str(d.get('code', '')).strip()
        appareil = str(d.get('appareil', '')).strip()
        if not code:
            continue
        sortie.append({
            'code_locuteur': code_locuteur_de(code, appareil),
            'sexe': str(d.get('sexe', '')).strip(),
            'tranche_age': str(d.get('tranche_age', '')).strip(),
            'region': str(d.get('region', '')).strip(),
            'consentement': str(d.get('consentement', '')).strip(),
        })
    return sortie


def nom_cible(prise):
    """Nom du fichier rangé : <id>.wav (variante 1), <id>_v<n>.wav, <id>_fr.wav (piste française)."""
    base = prise['id_phrase']
    if prise['piste'] == 'fr':
        base += '_fr'
    if prise['variante'] >= 2:
        base += '_v%d' % prise['variante']
    return base + '.wav'


def chemin_cible(prise):
    """Chemin relatif (avec /) dans enregistrements/ selon le statut, qui fait foi."""
    if prise['statut'] == 'active':
        return '%s/%s' % (prise['code_locuteur'], nom_cible(prise))
    return '_rejetes/%s/%s.wav' % (prise['code_locuteur'], prise['uid'])


def sha1_fichier(chemin):
    h = hashlib.sha1()
    with open(chemin, 'rb') as f:
        for bloc in iter(lambda: f.read(1 << 20), b''):
            h.update(bloc)
    return h.hexdigest()


def copier_sans_ecraser(source, destination):
    """Copie octet par octet. 'xb' = échec si la destination existe déjà : rien n'est jamais écrasé."""
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    h = hashlib.sha1()
    cree = False
    try:
        with open(source, 'rb') as f, open(destination, 'xb') as g:
            cree = True
            for bloc in iter(lambda: f.read(1 << 20), b''):
                h.update(bloc)
                g.write(bloc)
    except BaseException:
        if cree and os.path.exists(destination):
            os.remove(destination)  # on n'enlève que la copie incomplète que l'on vient de créer
        raise
    return h.hexdigest()


def deplacer_sans_ecraser(source, destination):
    if os.path.exists(destination):
        raise FileExistsError(destination)
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    shutil.move(source, destination)


def chemin_local(racine, rel):
    return os.path.join(racine, *rel.split('/'))


def lire_journal(dossier_enregistrements):
    chemin = os.path.join(dossier_enregistrements, 'journal_rangement.csv')
    return lire_csv(chemin) if os.path.exists(chemin) else []


def proprietaires(journal):
    """Pour chaque fichier rangé : (uid, sha1) de la prise qui s'y trouve, d'après le journal."""
    proprio = {}
    for l in journal:
        if l['action'] in ('copie', 'deja_present', 'deplacement'):
            proprio[l['fichier']] = (l['uid'], l['sha1'])
        if l['action'] == 'deplacement' and l.get('ancien_fichier'):
            proprio.pop(l['ancien_fichier'], None)
    return proprio


def ajouter_lignes_csv(chemin, colonnes, lignes):
    """Ajoute des lignes à la fin d'un CSV (crée l'en-tête si le fichier n'existe pas). N'efface rien."""
    if not lignes:
        return
    nouveau = not os.path.exists(chemin)
    os.makedirs(os.path.dirname(chemin) or '.', exist_ok=True)
    with open(chemin, 'a', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=colonnes, extrasaction='ignore', lineterminator='\n')
        if nouveau:
            w.writeheader()
        for l in lignes:
            w.writerow(l)


def ajouter_locuteurs(dossier_enregistrements, locs_publics):
    """Ajoute à locuteurs.csv les locuteurs absents. Les lignes existantes ne sont jamais modifiées."""
    chemin = os.path.join(dossier_enregistrements, 'locuteurs.csv')
    existants = {l['code_locuteur']: l for l in (lire_csv(chemin) if os.path.exists(chemin) else [])}
    nouveaux, differents = [], []
    for l in locs_publics:
        ancien = existants.get(l['code_locuteur'])
        if ancien is None:
            nouveaux.append(l)
            existants[l['code_locuteur']] = l
        elif any(ancien.get(c, '') != l[c] for c in COLONNES_LOCUTEURS_PUBLIQUES):
            differents.append(l['code_locuteur'])
    ajouter_lignes_csv(chemin, COLONNES_LOCUTEURS_PUBLIQUES, nouveaux)
    return nouveaux, differents


def ranger(prises_brutes, locuteurs_bruts, dossier_source, dossier_enregistrements, ids_phrases=None, date=None):
    """
    Range les fichiers de MONIA_enregistrements/<code_locuteur>/<uid>.wav vers
    enregistrements/<code_locuteur>/<id>[_v<n>].wav (prises actives) ou
    enregistrements/_rejetes/<code_locuteur>/<uid>.wav (prises rejetées).
    Retourne un bilan (dict). Ne supprime et n'écrase jamais rien.
    """
    date = date or datetime.datetime.now().isoformat(timespec='seconds')
    prises = [normaliser_prise(d) for d in prises_brutes if str(d.get('uid', '')).strip()]
    bilan = {'copies': [], 'deplacements': [], 'deja_la': [], 'problemes': [], 'nouveaux_locuteurs': []}
    journal_ajouts = []

    def probleme(type_, p, detail):
        bilan['problemes'].append({'type': type_, 'code_locuteur': p.get('code_locuteur', ''),
                                   'id_phrase': p.get('id_phrase', ''), 'uid': p.get('uid', ''), 'detail': detail})

    # 1. Vérifications ligne par ligne + choix d'UNE prise active par fichier cible.
    par_uid = {}
    choisies = {}          # chemin relatif -> prise
    rejetees = []
    for p in prises:
        if p['uid'] in par_uid:
            continue  # ligne en double dans la feuille (ne devrait pas arriver)
        par_uid[p['uid']] = p
        if p['statut'] not in ('active', 'rejetee'):
            probleme('statut_inconnu', p, 'statut « %s »' % p['statut'])
            continue
        if p['piste'] == 'accord':
            continue  # accord vocal du locuteur : donnée privée, jamais rangée avec les données publiables
        if p['piste'] not in ('waci', 'fr'):
            probleme('piste_inconnue', p, 'piste « %s »' % p['piste'])
            continue
        if ids_phrases is not None and p['id_phrase'] not in ids_phrases:
            probleme('id_inconnu', p, "id_phrase absent de corpus/phrases.csv")
        source = chemin_local(dossier_source, p['code_locuteur'] + '/' + p['nom_fichier'])
        if not os.path.isfile(source):
            probleme('fichier_manquant', p, 'absent de Drive : %s/%s' % (p['code_locuteur'], p['nom_fichier']))
            continue
        p['source'] = source
        if p['statut'] == 'rejetee':
            rejetees.append(p)
            continue
        rel = chemin_cible(p)
        autre = choisies.get(rel)
        if autre is None or p['cle'] > autre['cle']:
            if autre is not None:
                probleme('doublon_actif', autre, 'deux prises actives pour %s ; la plus récente (%s) est gardée, '
                         'celle-ci attend sa mise à jour de statut' % (rel, p['uid']))
            choisies[rel] = p
        else:
            probleme('doublon_actif', p, 'deux prises actives pour %s ; la plus récente (%s) est gardée, '
                     'celle-ci attend sa mise à jour de statut' % (rel, autre['uid']))

    # 2. Fichiers déjà rangés dont la prise est devenue « rejetee » : on les DÉPLACE dans _rejetes/.
    proprio = proprietaires(lire_journal(dossier_enregistrements))
    for rel, (uid, sha) in sorted(proprio.items()):
        p = par_uid.get(uid)
        if rel.startswith('_rejetes/') or p is None or p['statut'] != 'rejetee':
            continue
        actuel = chemin_local(dossier_enregistrements, rel)
        if not os.path.isfile(actuel):
            continue
        nouveau_rel = chemin_cible(p)
        nouveau = chemin_local(dossier_enregistrements, nouveau_rel)
        if os.path.exists(nouveau) or sha1_fichier(actuel) != sha:
            probleme('conflit', p, '%s devrait aller dans _rejetes mais la place est prise ou le fichier a changé ; '
                     'rien n\'a été touché' % rel)
            continue
        deplacer_sans_ecraser(actuel, nouveau)
        bilan['deplacements'].append((rel, nouveau_rel))
        journal_ajouts.append({'date': date, 'action': 'deplacement', 'fichier': nouveau_rel,
                               'ancien_fichier': rel, 'uid': uid, 'sha1': sha})
        proprio[nouveau_rel] = (uid, sha)
        proprio.pop(rel, None)

    # 3. Copie des prises actives puis rejetées (jamais par-dessus un fichier existant).
    a_copier = sorted(choisies.items()) + sorted((chemin_cible(p), p) for p in rejetees)
    for rel, p in a_copier:
        dest = chemin_local(dossier_enregistrements, rel)
        if os.path.exists(dest):
            if proprio.get(rel, ('',))[0] == p['uid']:
                bilan['deja_la'].append(rel)
                continue
            sha_src = sha1_fichier(p['source'])
            if sha1_fichier(dest) == sha_src:
                bilan['deja_la'].append(rel)
                journal_ajouts.append({'date': date, 'action': 'deja_present', 'fichier': rel,
                                       'ancien_fichier': '', 'uid': p['uid'], 'sha1': sha_src})
                proprio[rel] = (p['uid'], sha_src)
            else:
                ancien = proprio.get(rel, ('inconnu',))[0]
                probleme('conflit', p, '%s existe déjà avec un autre son (prise %s) ; rien n\'a été écrasé. '
                         'Vérifier le statut de cette prise dans la feuille.' % (rel, ancien))
            continue
        sha = copier_sans_ecraser(p['source'], dest)
        bilan['copies'].append(rel)
        journal_ajouts.append({'date': date, 'action': 'copie', 'fichier': rel, 'ancien_fichier': '',
                               'uid': p['uid'], 'sha1': sha})
        proprio[rel] = (p['uid'], sha)

    # 4. Fichiers présents dans Drive mais sans ligne dans la feuille (envoi peut-être en cours).
    connus = {(p['code_locuteur'], p['nom_fichier']) for p in prises}
    if os.path.isdir(dossier_source):
        for dossier in sorted(os.listdir(dossier_source)):
            chemin = os.path.join(dossier_source, dossier)
            if not os.path.isdir(chemin):
                continue
            for nom in sorted(os.listdir(chemin)):
                if nom.lower().endswith('.wav') and (dossier, nom) not in connus:
                    bilan['problemes'].append({'type': 'fichier_sans_ligne', 'code_locuteur': dossier, 'id_phrase': '',
                                               'uid': nom[:-4], 'detail': 'fichier dans Drive sans ligne dans « prises »'})

    ajouter_lignes_csv(os.path.join(dossier_enregistrements, 'journal_rangement.csv'), COLONNES_JOURNAL, journal_ajouts)
    nouveaux, differents = ajouter_locuteurs(dossier_enregistrements, locuteurs_publics(locuteurs_bruts))
    bilan['nouveaux_locuteurs'] = [l['code_locuteur'] for l in nouveaux]
    for c in differents:
        bilan['problemes'].append({'type': 'locuteur_modifie', 'code_locuteur': c, 'id_phrase': '', 'uid': '',
                                   'detail': 'fiche modifiée dans la feuille ; locuteurs.csv n\'a pas été changé'})
    return bilan


# ---------------------------------------------------------------- contrôle des fichiers audio

def controler_wav(chemin):
    """Contrôle un WAV : format (mono, 16 kHz, 16 bits), durée, silence, son faible, saturation."""
    r = {'fichier': chemin, 'duree_s': 0.0, 'pic': 0.0, 'rms_dbfs': None, 'part_saturee': 0.0, 'problemes': []}
    try:
        if os.path.getsize(chemin) == 0:
            r['problemes'].append('fichier vide (0 octet)')
            return r
        with wave.open(chemin, 'rb') as w:
            canaux, largeur, freq, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            brut = w.readframes(n)
    except (wave.Error, EOFError, OSError) as e:
        r['problemes'].append('mauvais format : illisible comme WAV (%s)' % e)
        return r
    r.update({'canaux': canaux, 'frequence': freq, 'bits': largeur * 8})
    r['duree_s'] = n / float(freq) if freq else 0.0
    if canaux != 1:
        r['problemes'].append('mauvais format : %d canaux (mono attendu)' % canaux)
    if freq != 16000:
        r['problemes'].append('mauvais format : %d Hz (16000 attendu)' % freq)
    if largeur != 2:
        r['problemes'].append('mauvais format : %d bits (16 attendus)' % (largeur * 8))
        return r
    if n == 0:
        r['problemes'].append('fichier vide (aucun son)')
        return r
    ech = array.array('h')
    ech.frombytes(brut[: len(brut) - len(brut) % 2])
    if sys.byteorder == 'big':
        ech.byteswap()
    pic = max(abs(min(ech)), abs(max(ech))) / 32768.0
    somme = 0
    satures = 0
    limite = SEUIL_SATURATION * 32768
    for x in ech:
        somme += x * x
        if abs(x) >= limite:
            satures += 1
    rms = math.sqrt(somme / len(ech)) / 32768.0
    r['pic'] = pic
    r['rms_dbfs'] = 20 * math.log10(rms) if rms > 0 else -120.0
    r['part_saturee'] = satures / float(len(ech))
    if r['duree_s'] < SEUIL_DUREE_MIN:
        r['problemes'].append('trop court (%.2f s)' % r['duree_s'])
    if r['duree_s'] >= SEUIL_DUREE_OMNI:
        r['problemes'].append('trop long pour Omnilingual ASR (%.1f s, limite 40 s)' % r['duree_s'])
    elif r['duree_s'] > SEUIL_DUREE_MAX:
        r['problemes'].append('anormalement long (%.1f s)' % r['duree_s'])
    if pic < SEUIL_PIC_SILENCE:
        r['problemes'].append('silence (pic %.3f)' % pic)
    elif pic < SEUIL_PIC_FAIBLE:
        r['problemes'].append('son très faible (pic %.3f)' % pic)
    if r['part_saturee'] > SEUIL_PART_SATUREE:
        r['problemes'].append('saturé (%.1f %% des échantillons)' % (100 * r['part_saturee']))
    return r


_NOM_RANGE = re.compile(r'^(\d{5})(_fr)?(?:_v(\d+))?\.wav$')


def controler_dossier(dossier_enregistrements, phrases=None):
    """Contrôle tous les WAV actifs rangés (hors _rejetes). Retourne une liste de dicts."""
    resultats = []
    if not os.path.isdir(dossier_enregistrements):
        return resultats
    for loc in sorted(os.listdir(dossier_enregistrements)):
        d = os.path.join(dossier_enregistrements, loc)
        if loc.startswith('_') or not os.path.isdir(d):
            continue
        for nom in sorted(os.listdir(d)):
            if not nom.lower().endswith('.wav'):
                continue
            r = controler_wav(os.path.join(d, nom))
            m = _NOM_RANGE.match(nom)
            r['code_locuteur'] = loc
            r['nom'] = nom
            r['id_phrase'] = m.group(1) if m else ''
            r['piste'] = 'fr' if (m and m.group(2)) else 'waci'
            r['variante'] = int(m.group(3)) if (m and m.group(3)) else 1
            if not m:
                r['problemes'].append('nom de fichier inattendu')
            elif phrases is not None and r['id_phrase'] not in phrases:
                r['problemes'].append('id_phrase absent de corpus/phrases.csv')
            resultats.append(r)
    return resultats


def _personne(code_locuteur):
    """code_locuteur = <code>_<appareil4> : la personne = <code> (une même personne peut utiliser PC et iPhone)."""
    return code_locuteur.rsplit('_', 1)[0] if '_' in code_locuteur else code_locuteur


def rapport_controle(dossier_enregistrements, resultats, problemes_rangement=None, phrases=None, origine=''):
    """Rapport en Markdown (français simple). Aucune donnée privée : seulement des codes."""
    problemes_rangement = problemes_rangement or []
    maintenant = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    waci = [r for r in resultats if r['piste'] == 'waci']
    fr = [r for r in resultats if r['piste'] == 'fr']
    bons = [r for r in waci if not r['problemes']]
    nb_rejetes = 0
    rej = os.path.join(dossier_enregistrements, '_rejetes')
    if os.path.isdir(rej):
        for racine, _, fichiers in os.walk(rej):
            nb_rejetes += sum(1 for f in fichiers if f.lower().endswith('.wav'))
    L = ['# Contrôle des données MONIA', '',
         'Rapport produit automatiquement le %s%s.' % (maintenant, (' (' + origine + ')') if origine else ''), '',
         '## En bref', '',
         '| Élément | Nombre |', '|---|---|',
         '| Enregistrements Waci actifs | %d |' % len(waci),
         '| dont sans aucun problème détecté | %d |' % len(bons),
         '| Enregistrements français (piste fr) | %d |' % len(fr),
         '| Fichiers dans _rejetes | %d |' % nb_rejetes,
         '| Durée totale Waci sans problème | %.1f min |' % (sum(r['duree_s'] for r in bons) / 60.0),
         '| Phrases différentes enregistrées en Waci | %d |' % len({r['id_phrase'] for r in waci if r['id_phrase']}),
         ]
    par_phrase = {}
    for r in waci:
        par_phrase.setdefault(r['id_phrase'], set()).add(_personne(r['code_locuteur']))
    L.append('| Phrases dites par au moins 2 personnes | %d |' % sum(1 for s in par_phrase.values() if len(s) >= 2))
    if phrases is not None:
        L.append('| Phrases du corpus encore sans enregistrement Waci | %d sur %d |'
                 % (len(set(phrases) - set(par_phrase)), len(phrases)))
    L += ['', '## Par locuteur', '', '| code_locuteur | Waci actifs | sans problème | durée (min) | durée moyenne (s) |',
          '|---|---|---|---|---|']
    locs = sorted({r['code_locuteur'] for r in resultats})
    for c in locs:
        a = [r for r in waci if r['code_locuteur'] == c]
        b = [r for r in a if not r['problemes']]
        d = sum(r['duree_s'] for r in a)
        L.append('| %s | %d | %d | %.1f | %.1f |' % (c, len(a), len(b), d / 60.0, d / len(a) if a else 0))
    L += ['', '## Problèmes dans les fichiers audio', '']
    pb = [r for r in resultats if r['problemes']]
    if not pb:
        L.append('Aucun problème détecté.')
    else:
        L += ['Ces fichiers ne seront pas utilisés pour l\'entraînement tant que le porteur ne les a pas réécoutés. '
              'Rien n\'a été supprimé ni déplacé.', '', '| fichier | durée (s) | problème(s) |', '|---|---|---|']
        for r in pb:
            L.append('| %s/%s | %.2f | %s |' % (r['code_locuteur'], r['nom'], r['duree_s'], ' ; '.join(r['problemes'])))
    L += ['', '## Problèmes entre la feuille « prises » et les fichiers Drive', '']
    if not problemes_rangement:
        L.append('Aucun problème signalé (ou rangement non fourni).')
    else:
        L += ['| type | code_locuteur | id_phrase | uid | détail |', '|---|---|---|---|---|']
        for p in problemes_rangement:
            L.append('| %s | %s | %s | %s | %s |' % (p['type'], p['code_locuteur'], p['id_phrase'], p['uid'],
                                                     p['detail'].replace('|', '/')))
    L += ['', '## Explication des types de problèmes', '',
          '- **fichier_manquant** : la feuille parle d\'une prise mais le fichier n\'est pas dans Drive.',
          '- **fichier_sans_ligne** : un fichier est dans Drive mais pas dans la feuille (envoi peut-être en cours).',
          '- **doublon_actif** : deux prises actives pour la même phrase et la même variante ; la plus récente est gardée.',
          '- **conflit** : la place est déjà prise par un autre son ; rien n\'a été écrasé, à regarder à la main.',
          '- **trop court / silence / son très faible / saturé / mauvais format** : à réécouter.',
          '']
    return '\n'.join(L)


# ======================================================================================
# FIN DES OUTILS (la suite ne sert que sur le PC)
# ======================================================================================

def _trouver_dossier(racine, nom):
    """Cherche un dossier appelé `nom` sous `racine` (le plus haut trouvé)."""
    for chemin, dossiers, _ in os.walk(racine):
        if os.path.basename(chemin) == nom:
            return chemin
    return None


def _extraire_zip(chemin_zip, dossier_temp):
    import zipfile
    base = os.path.realpath(dossier_temp)
    with zipfile.ZipFile(chemin_zip) as z:
        for info in z.infolist():
            cible = os.path.realpath(os.path.join(dossier_temp, info.filename))
            if not cible.startswith(base + os.sep) and cible != base:
                raise ValueError('chemin suspect dans le zip : %s' % info.filename)
        z.extractall(dossier_temp)


def fusionner_vers_pc(source_enreg, dest_enreg):
    """
    Copie l'arborescence enregistrements/ venue de Drive dans celle du PC.
    - rejoue d'abord les déplacements vers _rejetes notés dans le journal ;
    - copie les fichiers absents ; un fichier présent identique est ignoré ; différent = conflit (non touché) ;
    - CSV (locuteurs.csv, journal_rangement.csv) : ajoute seulement les lignes nouvelles.
    """
    bilan = {'copies': 0, 'identiques': 0, 'deplaces': 0, 'conflits': [], 'lignes_csv': 0}
    for l in lire_journal(source_enreg):
        if l['action'] != 'deplacement' or not l.get('ancien_fichier'):
            continue
        ancien = chemin_local(dest_enreg, l['ancien_fichier'])
        nouveau = chemin_local(dest_enreg, l['fichier'])
        if os.path.isfile(ancien) and not os.path.exists(nouveau) and sha1_fichier(ancien) == l['sha1']:
            deplacer_sans_ecraser(ancien, nouveau)
            bilan['deplaces'] += 1
    for racine, _, fichiers in os.walk(source_enreg):
        for nom in sorted(fichiers):
            src = os.path.join(racine, nom)
            rel = os.path.relpath(src, source_enreg)
            dst = os.path.join(dest_enreg, rel)
            if nom.lower().endswith('.csv'):
                bilan['lignes_csv'] += _fusionner_csv(src, dst)
            elif not os.path.exists(dst):
                copier_sans_ecraser(src, dst)
                bilan['copies'] += 1
            elif sha1_fichier(dst) == sha1_fichier(src):
                bilan['identiques'] += 1
            else:
                bilan['conflits'].append(rel)
    return bilan


def _fusionner_csv(src, dst):
    with open(src, encoding='utf-8-sig', newline='') as f:
        lignes_src = [l.rstrip('\r\n') for l in f if l.strip()]
    if not lignes_src:
        return 0
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'x', encoding='utf-8', newline='') as g:
            g.write('\n'.join(lignes_src) + '\n')
        return len(lignes_src) - 1
    with open(dst, encoding='utf-8-sig', newline='') as f:
        contenu = f.read()
    deja = {l.rstrip('\r') for l in contenu.split('\n')}
    nouvelles = [l for l in lignes_src[1:] if l not in deja]
    if nouvelles:
        with open(dst, 'a', encoding='utf-8', newline='') as g:
            if contenu and not contenu.endswith('\n'):
                g.write('\n')
            g.write('\n'.join(nouvelles) + '\n')
    return len(nouvelles)


def main(arguments):
    import tempfile
    try:
        sys.stdout.reconfigure(errors='replace')
    except AttributeError:
        pass
    projet = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dest = os.path.join(projet, 'enregistrements')
    if not arguments:
        print('Utilisation : python entrainement\\importer_depuis_drive.py <fichier .zip téléchargé depuis Drive> '
              '[<autre .zip> ...]')
        print('   ou       : python entrainement\\importer_depuis_drive.py --controle-seul')
        return 1
    origine = 'contrôle sur le PC'
    problemes = []
    if arguments != ['--controle-seul']:
        # Dossier de travail temporaire (copie extraite du zip), effacé à la fin : ce n'est qu'une copie.
        temp = tempfile.mkdtemp(prefix='monia_import_')
        try:
            for a in arguments:
                if os.path.isdir(a):
                    shutil.copytree(a, os.path.join(temp, os.path.basename(os.path.abspath(a))), dirs_exist_ok=True)
                elif a.lower().endswith('.zip') and os.path.isfile(a):
                    print('Ouverture de %s ...' % a)
                    _extraire_zip(a, temp)
                else:
                    print('ERREUR : %s n\'est ni un fichier .zip ni un dossier.' % a)
                    return 1
            source = _trouver_dossier(temp, 'enregistrements')
            if not source:
                print('ERREUR : aucun dossier « enregistrements » dans ce que vous avez donné. '
                      'Téléchargez bien le dossier MONIA_donnees depuis Google Drive.')
                return 1
            bilan = fusionner_vers_pc(source, dest)
            print('Fichiers copiés : %d ; déjà présents : %d ; déplacés vers _rejetes : %d ; lignes CSV ajoutées : %d'
                  % (bilan['copies'], bilan['identiques'], bilan['deplaces'], bilan['lignes_csv']))
            for c in bilan['conflits']:
                print('  CONFLIT (rien n\'a été écrasé) : %s' % c)
            pb = os.path.join(os.path.dirname(source), 'problemes_rangement.csv')
            if os.path.exists(pb):
                problemes = lire_csv(pb)
        finally:
            shutil.rmtree(temp, ignore_errors=True)
        origine = 'import sur le PC depuis Google Drive'
    phrases_csv = os.path.join(projet, 'corpus', 'phrases.csv')
    phrases = lire_phrases(phrases_csv) if os.path.exists(phrases_csv) else None
    resultats = controler_dossier(dest, phrases)
    texte = rapport_controle(dest, resultats, problemes, phrases, origine)
    rapport = os.path.join(projet, 'docs', 'controle_donnees.md')
    os.makedirs(os.path.dirname(rapport), exist_ok=True)
    with open(rapport, 'w', encoding='utf-8') as f:
        f.write(texte + '\n')
    print('Contrôle terminé : %d fichiers vérifiés, %d avec un problème. Rapport : %s'
          % (len(resultats), sum(1 for r in resultats if r['problemes']), rapport))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
