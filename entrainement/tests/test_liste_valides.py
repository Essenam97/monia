# -*- coding: utf-8 -*-
r"""Liste des personnes validées (liste blanche, audit de sécurité n°1 du 2026-12-08).
Lancer depuis entrainement :  python -m unittest discover -s tests
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
sys.path.insert(0, ICI)
import importer_depuis_drive as imp  # noqa: E402
import pilote as pil  # noqa: E402
from test_outils import ENTETE_LOCS, ENTETE_PRISES, ecrire_wav, ligne_prise  # noqa: E402


def feuille(specs):
    """specs : (id, piste, appareil, cle, code, date) -> lignes brutes de l'onglet « prises » (dicts)."""
    lignes = [ENTETE_PRISES]
    for id_, piste, appareil, cle, code, date in specs:
        l, _ = ligne_prise(id_, 1, piste, appareil, cle, code=code)
        l[9] = date
        lignes.append(l)
    return imp.lignes_vers_dicts(lignes)


SPECS = [('00001', 'waci', 'abcd1234', 1, 'L3VFQ', '2026-12-03T10:00:00.000Z'),
         ('00002', 'waci', 'abcd1234', 2, 'L3VFQ', '2026-12-01T09:00:00.000Z'),
         ('00003', 'waci', 'eeee5555', 1, 'L3VFQ', '2026-12-04T09:00:00.000Z'),   # même personne, autre appareil
         ('ACCORD', 'accord', 'abcd1234', 3, 'L3VFQ', '2026-11-30T08:00:00.000Z'),
         ('00001', 'waci', 'ffff9999', 1, 'LRZ28', '2026-12-07T12:00:00.000Z'),
         ('00001', 'waci', '99990000', 1, 'FAUX1', '2026-12-08T01:00:00.000Z'),
         ('00002', 'waci', '99990000', 2, 'FAUX1', '2026-12-08T01:05:00.000Z')]


class TestListeValides(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='monia_liste_')
        self.liste = os.path.join(self.tmp, 'MONIA_resultats', imp.NOM_LISTE_VALIDES)
        self.sortie = []

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def ecrire_liste(self, texte, encodage='utf-8'):
        os.makedirs(os.path.dirname(self.liste), exist_ok=True)
        with open(self.liste, 'w', encoding=encodage, newline='') as f:
            f.write(texte)

    def test_liste_absente_creation_puis_arret(self):
        prises = feuille(SPECS)
        with self.assertRaises(imp.ListeValidesAbsente) as ctx:
            imp.appliquer_liste_valides(prises, self.liste, afficher=self.sortie.append)
        self.assertIn('ARRÊT VOULU', str(ctx.exception))
        self.assertTrue(os.path.isfile(self.liste))
        with open(self.liste, encoding='utf-8') as f:
            texte = f.read()
        self.assertIn('enlevez le signe #', texte)
        # chaque code personne actuel est présent, désactivé, avec son nombre de prises et sa 1re date
        self.assertIn('# L3VFQ      (3 prises, 1re le 2026-11-30)', texte)   # accord compté pour la date, pas le nombre
        self.assertIn('# LRZ28      (1 prises, 1re le 2026-12-07)', texte)
        self.assertIn('# FAUX1', texte)
        self.assertNotIn('abcd', texte)              # code personne, sans l'appareil
        # brouillon tel quel = aucune personne validée
        self.assertEqual(imp.lire_liste_valides(self.liste), set())
        # 2e passage : le fichier existe, il n'est ni recréé ni écrasé
        avant = os.path.getmtime(self.liste)
        gardees, valides, inconnus = imp.appliquer_liste_valides(prises, self.liste, afficher=self.sortie.append)
        self.assertEqual((gardees, valides), ([], set()))
        self.assertEqual(sorted(inconnus), ['FAUX1', 'L3VFQ', 'LRZ28'])
        self.assertEqual(os.path.getmtime(self.liste), avant)

    def test_porteur_enleve_les_dieses(self):
        prises = feuille(SPECS)
        with self.assertRaises(imp.ListeValidesAbsente):
            imp.appliquer_liste_valides(prises, self.liste, afficher=self.sortie.append)
        with open(self.liste, encoding='utf-8') as f:
            texte = f.read()
        texte = texte.replace('# L3VFQ', 'L3VFQ').replace('# LRZ28', 'LRZ28')   # ce que fait le porteur
        self.ecrire_liste(texte)
        self.assertEqual(imp.lire_liste_valides(self.liste), {'L3VFQ', 'LRZ28'})

    def test_codes_inconnus_ignores_et_affiches(self):
        self.ecrire_liste('L3VFQ\nLRZ28\n')
        prises = feuille(SPECS)
        gardees, valides, inconnus = imp.appliquer_liste_valides(prises, self.liste, afficher=self.sortie.append)
        self.assertEqual(valides, {'L3VFQ', 'LRZ28'})
        self.assertEqual(set(inconnus), {'FAUX1'})
        self.assertEqual(inconnus['FAUX1'], {'nb': 2, 'premiere': '2026-12-08'})
        self.assertEqual(len(gardees), 5)          # 4 de L3VFQ (2 appareils, accord compris) + 1 de LRZ28
        self.assertFalse([d for d in gardees if d['code'] == 'FAUX1'])
        texte = '\n'.join(self.sortie)
        self.assertIn('FAUX1 : 2 prise(s), 1re le 2026-12-08', texte)
        self.assertIn('IGNORÉES', texte)

    def test_commentaires_lignes_vides_et_formats(self):
        self.ecrire_liste('﻿# en-tête\n\n   \n  l3vfq   (304 prises, 1re le 2026-12-01)\n'
                          '# LRZ28 pas encore\nABC12  # ma tante\n   # XYZ99\n#AAA11\r\nBBB22\r\n')
        self.assertEqual(imp.lire_liste_valides(self.liste), {'L3VFQ', 'ABC12', 'BBB22'})
        # fichier réenregistré en ANSI (Windows) avec des accents dans les commentaires
        self.ecrire_liste('# personnes validées\nL3VFQ # é\n', encodage='cp1252')
        self.assertEqual(imp.lire_liste_valides(self.liste), {'L3VFQ'})
        # fichier absent
        self.assertIsNone(imp.lire_liste_valides(os.path.join(self.tmp, 'absent.txt')))
        # personne = code sans l'appareil, quelle que soit la casse
        self.assertTrue(imp.est_valide('L3VFQ_abcd', {'L3VFQ'}))
        self.assertTrue(imp.est_valide('l3vfq_eeee', {'L3VFQ'}))
        self.assertFalse(imp.est_valide('FAUX1_9999', {'L3VFQ'}))

    def test_pilote_garde_seulement_les_valides_sans_accord(self):
        self.ecrire_liste('L3VFQ\n')
        src = os.path.join(self.tmp, 'MONIA_enregistrements')
        prises = feuille(SPECS)
        for d in prises:
            p = imp.normaliser_prise(d)
            ecrire_wav(os.path.join(src, p['code_locuteur'], p['nom_fichier']))
        locs = imp.lignes_vers_dicts([ENTETE_LOCS] + [[c, a, 'SURNOM', 'H', '30-44', 'Mono', 'oui', '', '', '']
                                                      for c, a in (('L3VFQ', 'abcd1234'), ('L3VFQ', 'eeee5555'),
                                                                   ('LRZ28', 'ffff9999'), ('FAUX1', '99990000'))])
        gardees, _, _ = imp.appliquer_liste_valides(prises, self.liste, afficher=self.sortie.append)
        trouvees, manquantes = pil.prises_utilisables(gardees, locs, src)
        self.assertEqual(manquantes, [])
        self.assertEqual(sorted((p['code_locuteur'], p['id_phrase']) for p in trouvees),
                         [('L3VFQ_abcd', '00001'), ('L3VFQ_abcd', '00002'), ('L3VFQ_eeee', '00003')])

    def test_rangement_ignore_les_inconnus(self):
        src = os.path.join(self.tmp, 'MONIA_enregistrements')
        dest = os.path.join(self.tmp, 'MONIA_donnees', 'enregistrements')
        prises = feuille(SPECS)
        for d in prises:
            p = imp.normaliser_prise(d)
            ecrire_wav(os.path.join(src, p['code_locuteur'], p['nom_fichier']))
        ecrire_wav(os.path.join(src, 'FAUX1_9999', 'orphelin.wav'))
        locs = imp.lignes_vers_dicts([ENTETE_LOCS, ['L3VFQ', 'abcd1234', 'S', 'H', '30-44', 'Mono', 'oui', '', '', ''],
                                      ['FAUX1', '99990000', 'S', 'F', '18-29', 'X', 'oui', '', '', '']])
        bilan = imp.ranger(prises, locs, src, dest, personnes_valides={'L3VFQ'})
        self.assertEqual(sorted(bilan['copies']), ['L3VFQ_abcd/00001.wav', 'L3VFQ_abcd/00002.wav',
                                                   'L3VFQ_eeee/00003.wav'])
        self.assertEqual(bilan['problemes'], [])     # pas de « fichier_sans_ligne » pour les inconnus
        self.assertFalse(os.path.exists(os.path.join(dest, 'FAUX1_9999')))
        self.assertFalse(os.path.exists(os.path.join(dest, 'L3VFQ_abcd', 'ACCORD.wav')))
        with open(os.path.join(dest, 'locuteurs.csv'), encoding='utf-8') as f:
            texte = f.read()
        self.assertIn('L3VFQ_abcd', texte)
        self.assertNotIn('FAUX1', texte)
        # un dossier rangé AVANT la liste est ignoré par le contrôle et signalé dans le rapport
        ecrire_wav(os.path.join(dest, 'FAUX1_9999', '00001.wav'))
        res = imp.controler_dossier(dest, None, {'L3VFQ'})
        self.assertEqual({r['code_locuteur'] for r in res}, {'L3VFQ_abcd', 'L3VFQ_eeee'})
        rapport = imp.rapport_controle(dest, res, [], None, personnes_valides={'L3VFQ'})
        self.assertIn('IGNORÉS (personne absente de la liste) : FAUX1_9999', rapport)


class TestImportPC(unittest.TestCase):
    """importer_depuis_drive.py sur le PC (dossier MONIA_donnees déjà extrait, comme après le zip)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='monia_pc_')
        self.donnees = os.path.join(self.tmp, 'MONIA_donnees')
        enreg = os.path.join(self.donnees, 'enregistrements')
        ecrire_wav(os.path.join(enreg, 'L3VFQ_abcd', '00001.wav'))
        ecrire_wav(os.path.join(enreg, 'FAUX1_9999', '00001.wav'))
        ecrire_wav(os.path.join(enreg, '_rejetes', 'FAUX1_9999', 'x.wav'))
        with open(os.path.join(enreg, 'locuteurs.csv'), 'w', encoding='utf-8') as f:
            f.write('code_locuteur,sexe,tranche_age,region,consentement\nL3VFQ_abcd,H,30-44,Mono,oui\n'
                    'FAUX1_9999,F,18-29,X,oui\n')
        self.projet = os.path.join(self.tmp, 'projet')
        self.pc = os.path.join(self.projet, 'enregistrements')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def lancer(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = imp.main(list(args), projet=self.projet)
        return code, out.getvalue()

    def test_sans_liste_brouillon_et_arret(self):
        code, texte = self.lancer(self.donnees)
        self.assertEqual(code, 2)
        self.assertIn('ARRÊT VOULU', texte)
        with open(os.path.join(self.pc, imp.NOM_LISTE_VALIDES), encoding='utf-8') as f:
            brouillon = f.read()
        self.assertIn('# L3VFQ', brouillon)
        self.assertIn('# FAUX1', brouillon)
        self.assertFalse(os.path.exists(os.path.join(self.pc, 'L3VFQ_abcd')))   # rien copié

    def test_liste_venue_de_drive(self):
        with open(os.path.join(self.donnees, imp.NOM_LISTE_VALIDES), 'w', encoding='utf-8') as f:
            f.write('# en-tête\nL3VFQ\n# FAUX1\n')
        code, texte = self.lancer(self.donnees)
        self.assertEqual(code, 0)
        self.assertIn('FAUX1 : 1 fichier(s)', texte)
        self.assertTrue(os.path.isfile(os.path.join(self.pc, 'L3VFQ_abcd', '00001.wav')))
        self.assertFalse(os.path.exists(os.path.join(self.pc, 'FAUX1_9999')))
        self.assertFalse(os.path.exists(os.path.join(self.pc, '_rejetes', 'FAUX1_9999')))
        with open(os.path.join(self.pc, 'locuteurs.csv'), encoding='utf-8') as f:
            self.assertNotIn('FAUX1', f.read())
        self.assertEqual(imp.lire_liste_valides(os.path.join(self.pc, imp.NOM_LISTE_VALIDES)), {'L3VFQ'})
        with open(os.path.join(self.projet, 'docs', 'controle_donnees.md'), encoding='utf-8') as f:
            self.assertIn('Personnes validées : L3VFQ', f.read())
        # --controle-seul relit la copie du PC
        code, _ = self.lancer('--controle-seul')
        self.assertEqual(code, 0)


class TestNotebooks(unittest.TestCase):
    def test_cellule_liste_dans_les_trois_notebooks(self):
        for nom in ('00_ranger_les_enregistrements.ipynb', '01_test_omnilingual_waci.ipynb',
                    '02_pilote_waci_vers_francais.ipynb'):
            with open(os.path.join(os.path.dirname(ICI), nom), encoding='utf-8') as f:
                nb = json.load(f)
            sources = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
            tout = '\n'.join(sources)
            self.assertIn('appliquer_liste_valides(', tout, nom)
            if nom.startswith('00'):
                self.assertIn('personnes_valides=PERSONNES_VALIDES)', tout)
                self.assertIn('controler_dossier(DOSSIER_ENREG, phrases, PERSONNES_VALIDES)', tout)
            else:   # les prises utilisées sont celles filtrées par la liste
                self.assertGreaterEqual(tout.count('prises_validees'), 2, nom)


if __name__ == '__main__':
    unittest.main()
