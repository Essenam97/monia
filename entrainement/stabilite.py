# -*- coding: utf-8 -*-
"""
MONIA - choix des enregistrements à tester et indicateurs de stabilité des transcriptions automatiques.

Utilisé par le notebook 01_test_omnilingual_waci.ipynb (copie de la partie « OUTILS »).
Bibliothèque standard uniquement : testable sur le PC sans rien installer.

Idée : personne ne sait écrire le Waci, donc on ne peut pas dire si une transcription est « juste ».
On peut seulement vérifier si elle est STABLE :
  - la même phrase dite par deux personnes donne-t-elle à peu près les mêmes lettres ?
  - un même mot français (« eau », « marché »...) fait-il apparaître la même suite de lettres Waci
    dans des phrases différentes ?
"""
import itertools
import re
import unicodedata

# ======================================================================================
# OUTILS (cette partie est recopiée telle quelle dans le notebook Colab)
# ======================================================================================

# Petits mots français sans intérêt pour la recherche de mots récurrents.
MOTS_VIDES = set("""
a à au aux avec ce ces cet cette c ça d de des du dans elle elles en est et être il ils j je l la le les leur
leurs lui m ma mais me mes moi mon n ne nous on ou où par pas pour qu que qui s sa se ses si son sont sur t ta
te tes toi ton tu un une vos votre vous y suis es sommes êtes ai as avons avez ont était plus très bien aussi
comme tout tous toute toutes faire fait va vais vas allons allez vont peut peux veux veut dit cela ici là
oui non quel quelle quels quelles est-ce combien comment quand pourquoi
""".split())


def personne(code_locuteur):
    """code_locuteur = <code>_<appareil4>. Une même personne peut enregistrer sur PC et iPhone :
    pour « personnes différentes » on compare donc le <code>, sans l'appareil."""
    return code_locuteur.rsplit('_', 1)[0] if '_' in code_locuteur else code_locuteur


def mots_francais(phrase):
    """'Je bois de l'eau au marché.' -> {'bois', 'eau', 'marché'}"""
    p = unicodedata.normalize('NFC', phrase.lower()).replace('’', "'")
    mots = re.findall(r"[a-zàâäçéèêëîïôöùûüÿœæ]+", p)
    return {m for m in mots if len(m) >= 3 and m not in MOTS_VIDES}


def choisir_enregistrements(candidats, phrases, n_max=50, max_par_phrase=4, part_simples=0.3):
    """
    candidats : liste de dict avec au moins id_phrase, code_locuteur, variante, cle.
    phrases   : {id_phrase: phrase française}.
    Priorité 1 : phrases dites par plusieurs PERSONNES (le plus de personnes d'abord).
    Priorité 2 : phrases dites en plusieurs variantes par une seule personne.
    Priorité 3 : phrases qui partagent un mot français avec d'autres phrases enregistrées.
    Puis le reste, par numéro. Au plus `max_par_phrase` prises par phrase, en alternant les personnes.
    Environ `part_simples` des places sont gardées pour les priorités 3 et suivantes (s'il y en a).
    """
    par_id = {}
    for c in candidats:
        par_id.setdefault(c['id_phrase'], []).append(c)
    mots = {i: mots_francais(phrases.get(i, '')) for i in par_id}
    compte_mot = {}
    for i, ms in mots.items():
        for m in ms:
            compte_mot[m] = compte_mot.get(m, 0) + 1

    def rang(i):
        prises = par_id[i]
        nb_pers = len({personne(p['code_locuteur']) for p in prises})
        partage = sum(1 for m in mots[i] if compte_mot[m] >= 2)
        if nb_pers >= 2:
            return (0, -nb_pers, -len(prises), i)
        if len(prises) >= 2:
            return (1, -len(prises), 0, i)
        if partage:
            return (2, -partage, 0, i)
        return (3, 0, 0, i)

    def ordre_prises(i):
        # alterner les personnes : 1re prise de chacun, puis 2e prise de chacun, etc.
        groupes = {}
        for p in sorted(par_id[i], key=lambda p: (p['code_locuteur'], p['variante'], p['cle'])):
            groupes.setdefault(personne(p['code_locuteur']), []).append(p)
        return [p for tour in itertools.zip_longest(*groupes.values()) for p in tour if p is not None]

    tries = sorted(par_id, key=rang)
    multiples = [i for i in tries if rang(i)[0] <= 1]
    simples = [i for i in tries if rang(i)[0] >= 2]
    # On garde environ 30 % des places pour des phrases simples (utile pour les « mots récurrents »).
    reserve = min(len(simples), int(round(n_max * part_simples)))
    choisis, pris = [], set()

    def ajouter_multiples(limite):
        for i in multiples:
            if i in pris:
                continue
            place = min(max_par_phrase, limite - len(choisis))
            if place < 2:
                continue  # une seule prise d'une phrase « multiple » ne sert à rien pour la comparaison
            choisis.extend(ordre_prises(i)[:place])
            pris.add(i)

    ajouter_multiples(n_max - reserve)
    for i in simples:
        if len(choisis) >= n_max:
            break
        choisis.extend(ordre_prises(i)[:1])
        pris.add(i)
    ajouter_multiples(n_max)  # s'il reste de la place
    return choisis


def normaliser_transcription(t):
    """Minuscules, ponctuation enlevée, espaces simplifiés. Les lettres spéciales (ɖ ɛ ɔ ŋ ...) et les accents
    (tons) sont gardés."""
    t = unicodedata.normalize('NFC', str(t or '').lower())
    t = ''.join(ch if not unicodedata.category(ch).startswith(('P', 'S')) else ' ' for ch in t)
    return ' '.join(t.split())


def distance_edition(a, b):
    """Nombre minimal de lettres à ajouter, enlever ou changer pour passer de a à b (Levenshtein)."""
    if len(a) < len(b):
        a, b = b, a
    precedente = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        courante = [i]
        for j, cb in enumerate(b, 1):
            courante.append(min(precedente[j] + 1, courante[j - 1] + 1, precedente[j - 1] + (ca != cb)))
        precedente = courante
    return precedente[-1]


def similarite(a, b):
    """1 = identiques, 0 = tout différent. 1 - distance d'édition / longueur de la plus longue."""
    a, b = normaliser_transcription(a), normaliser_transcription(b)
    if not a and not b:
        return 1.0
    return 1.0 - distance_edition(a, b) / float(max(len(a), len(b)))


def _moyenne(valeurs):
    return sum(valeurs) / len(valeurs) if valeurs else None


def stabilite_par_phrase(lignes, phrases):
    """
    lignes : dict avec id_phrase, code_locuteur, variante, transcription.
    Pour chaque phrase avec au moins 2 transcriptions : similarité moyenne entre PERSONNES différentes,
    et entre variantes d'une MÊME personne. Donne aussi la transcription « centrale » (la plus proche des autres).
    """
    par_id = {}
    for l in lignes:
        if normaliser_transcription(l.get('transcription', '')):
            par_id.setdefault(l['id_phrase'], []).append(l)
    sortie = []
    for i in sorted(par_id):
        g = par_id[i]
        if len(g) < 2:
            continue
        entre, meme = [], []
        for x, y in itertools.combinations(g, 2):
            s = similarite(x['transcription'], y['transcription'])
            (entre if personne(x['code_locuteur']) != personne(y['code_locuteur']) else meme).append(s)
        centrale = max(g, key=lambda x: sum(similarite(x['transcription'], y['transcription']) for y in g))
        sortie.append({
            'id_phrase': i,
            'phrase_francaise': phrases.get(i, ''),
            'nb_enregistrements': len(g),
            'nb_personnes': len({personne(x['code_locuteur']) for x in g}),
            'similarite_entre_personnes': _moyenne(entre),
            'similarite_meme_personne': _moyenne(meme),
            'transcription_centrale': normaliser_transcription(centrale['transcription']),
        })
    return sortie


def similarite_reference(lignes, max_paires=2000):
    """Similarité moyenne entre transcriptions de phrases DIFFÉRENTES : c'est le « bruit de fond ».
    Une phrase n'est stable que si sa similarité est nettement au-dessus de ce chiffre."""
    ok = [l for l in lignes if normaliser_transcription(l.get('transcription', ''))]
    valeurs = []
    for x, y in itertools.combinations(ok, 2):
        if x['id_phrase'] != y['id_phrase']:
            valeurs.append(similarite(x['transcription'], y['transcription']))
            if len(valeurs) >= max_paires:
                break
    return _moyenne(valeurs)


def chaines_waci(transcription, n_min=3, n_max=6):
    """Tous les mots de la transcription + toutes les suites de n_min à n_max lettres (espaces enlevés,
    car la machine coupe les mots Waci un peu au hasard)."""
    t = normaliser_transcription(transcription)
    s = set(m for m in t.split() if len(m) >= n_min)
    colle = t.replace(' ', '')
    for n in range(n_min, n_max + 1):
        for k in range(len(colle) - n + 1):
            s.add(colle[k:k + n])
    return s


def mots_recurrents(lignes, phrases, min_phrases=2, top=3):
    """
    Pour chaque mot français présent dans au moins `min_phrases` phrases testées, cherche les suites de lettres
    Waci qui reviennent dans ces phrases-là et PAS (ou peu) dans les autres.
    Une suite compte pour une phrase si elle apparaît dans au moins la moitié des transcriptions de la phrase.
    """
    par_id = {}
    for l in lignes:
        if normaliser_transcription(l.get('transcription', '')):
            par_id.setdefault(l['id_phrase'], []).append(chaines_waci(l['transcription']))
    chaines_phrase = {}
    for i, ensembles in par_id.items():
        compte = {}
        for e in ensembles:
            for c in e:
                compte[c] = compte.get(c, 0) + 1
        chaines_phrase[i] = {c for c, k in compte.items() if k * 2 >= len(ensembles)}
    ids = sorted(chaines_phrase)
    mot_ids = {}
    for i in ids:
        for m in mots_francais(phrases.get(i, '')):
            mot_ids.setdefault(m, []).append(i)
    sortie = []
    for m in sorted(mot_ids):
        avec = mot_ids[m]
        if len(avec) < min_phrases:
            continue
        sans = [i for i in ids if i not in avec]
        candidates = set().union(*(chaines_phrase[i] for i in avec))
        notes = []
        for c in candidates:
            k_in = sum(1 for i in avec if c in chaines_phrase[i])
            if k_in < 2:
                continue
            k_out = sum(1 for i in sans if c in chaines_phrase[i])
            score = k_in / float(len(avec)) - (k_out / float(len(sans)) if sans else 0.0)
            notes.append((score, len(c), c, k_in, k_out))
        notes.sort(key=lambda x: (-x[0], -x[1], x[2]))
        # éviter de lister 3 morceaux du même mot : on saute une chaîne contenue dans une chaîne déjà retenue
        retenues = []
        for n in notes:
            if any(n[2] in r[2] or r[2] in n[2] for r in retenues):
                continue
            retenues.append(n)
            if len(retenues) >= top:
                break
        if not retenues:
            sortie.append({'mot_francais': m, 'nb_phrases': len(avec), 'chaine_waci': '', 'presente_dans': '0/%d' % len(avec),
                           'presente_ailleurs': '', 'score': 0.0, 'verdict': 'aucune chaîne commune',
                           'ids': ' '.join(avec)})
            continue
        for score, _, c, k_in, k_out in retenues:
            recurrent = k_in / float(len(avec)) >= 0.66 and (not sans or k_out / float(len(sans)) <= 0.2) and len(c) >= 3
            sortie.append({'mot_francais': m, 'nb_phrases': len(avec), 'chaine_waci': c,
                           'presente_dans': '%d/%d' % (k_in, len(avec)),
                           'presente_ailleurs': '%d/%d' % (k_out, len(sans)),
                           'score': round(score, 2),
                           'verdict': 'récurrente' if recurrent else 'faible',
                           'ids': ' '.join(avec)})
    return sortie

# ======================================================================================
# FIN DES OUTILS
# ======================================================================================
