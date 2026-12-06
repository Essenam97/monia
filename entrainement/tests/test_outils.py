# -*- coding: utf-8 -*-
r"""Tests sur le PC, sans Internet ni Google : faux fichiers WAV dans un dossier temporaire.
Lancer :  python entrainement\tests\test_outils.py
"""
import array
import csv
import math
import os
import shutil
import sys
import tempfile
import unittest
import wave
import zipfile

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
import importer_depuis_drive as imp  # noqa: E402
import stabilite as st  # noqa: E402


def ecrire_wav(chemin, duree=2.0, amplitude=0.3, freq=16000, canaux=1, hz=220.0):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    n = int(duree * freq)
    ech = array.array('h', (int(amplitude * 32767 * math.sin(2 * math.pi * hz * k / freq)) for k in range(n)))
    if canaux == 2:
        ech = array.array('h', (x for x in ech for _ in range(2)))
    with wave.open(chemin, 'wb') as w:
        w.setnchannels(canaux)
        w.setsampwidth(2)
        w.setframerate(freq)
        w.writeframes(ech.tobytes())


ENTETE_PRISES = ['uid', 'code', 'appareil', 'id_phrase', 'variante', 'piste', 'statut', 'motif', 'duree_s', 'date',
                 'fichier_drive_id', 'nom_fichier', 'version_app']
ENTETE_LOCS = ['code', 'appareil', 'surnom', 'sexe', 'tranche_age', 'region', 'consentement', 'date', 'dossier',
               'version_app']


def ligne_prise(id_, v, piste, appareil, cle, statut='active', code='P01', id_feuille=None):
    uid = '%s_v%d%s_%s_%d' % (id_, v, '_fr' if piste == 'fr' else '', appareil, cle)
    # La feuille transforme souvent '00001' en '1' et 2.5 en '2,5' : on le simule.
    return [uid, code, appareil, id_feuille if id_feuille is not None else id_, str(v), piste, statut, '', '2,5',
            '2026-12-05', 'x', uid + '.wav', '1.3'], uid


class TestRangement(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='monia_test_')
        self.src = os.path.join(self.tmp, 'MONIA_enregistrements')
        self.dest = os.path.join(self.tmp, 'MONIA_donnees', 'enregistrements')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_rangement_complet(self):
        lignes = [ENTETE_PRISES]
        specs = [('00001', 1, 'waci', 'abcd1234', 1, 'active', 'P01', '1'),
                 ('00001', 2, 'waci', 'abcd1234', 2, 'active', 'P01'),
                 ('00001', 1, 'fr', 'abcd1234', 3, 'active', 'P01'),
                 ('00002', 1, 'waci', 'abcd1234', 4, 'rejetee', 'P01'),
                 ('00002', 1, 'waci', 'abcd1234', 5, 'active', 'P01'),
                 ('00003', 1, 'waci', 'ffff9999', 1, 'active', 'P02'),
                 ('00004', 1, 'waci', 'ffff9999', 2, 'active', 'P02')]
        uids = []
        for i, s in enumerate(specs):
            l, uid = ligne_prise(*s)
            lignes.append(l)
            uids.append(uid)
            if s[0] != '00004':  # 00004 : fichier manquant dans Drive
                ecrire_wav(os.path.join(self.src, imp.code_locuteur_de(l[1], l[2]), uid + '.wav'), hz=200 + 30 * i)
        ecrire_wav(os.path.join(self.src, 'P02_ffff', 'orphelin.wav'))
        locs = [ENTETE_LOCS, ['P01', 'abcd1234', 'Tonton SECRET', 'H', '30-44', 'Mono', 'oui', 'd', 'P01_abcd', '1.3'],
                ['P02', 'ffff9999', 'Mamie SECRET', 'F', '60+', 'Couffo', 'oui', 'd', 'P02_ffff', '1.3']]
        bilan = imp.ranger(imp.lignes_vers_dicts(lignes), imp.lignes_vers_dicts(locs), self.src, self.dest,
                           ids_phrases={'00001', '00002', '00003', '00004'})
        attendus = ['P01_abcd/00001.wav', 'P01_abcd/00001_v2.wav', 'P01_abcd/00001_fr.wav', 'P01_abcd/00002.wav',
                    'P02_ffff/00003.wav', '_rejetes/P01_abcd/%s.wav' % uids[3]]
        for rel in attendus:
            self.assertTrue(os.path.isfile(os.path.join(self.dest, *rel.split('/'))), rel)
        self.assertFalse(os.path.exists(os.path.join(self.dest, 'P02_ffff', '00004.wav')))
        types = sorted(p['type'] for p in bilan['problemes'])
        self.assertEqual(types, ['fichier_manquant', 'fichier_sans_ligne'])
        # locuteurs.csv : 5 colonnes, jamais le surnom
        with open(os.path.join(self.dest, 'locuteurs.csv'), encoding='utf-8') as f:
            texte = f.read()
        self.assertNotIn('SECRET', texte)
        self.assertNotIn('surnom', texte)
        self.assertEqual(texte.splitlines()[0], 'code_locuteur,sexe,tranche_age,region,consentement')
        self.assertIn('P01_abcd,H,30-44,Mono,oui', texte)

        # 2e passage identique : rien de nouveau, rien d'écrasé
        bilan2 = imp.ranger(imp.lignes_vers_dicts(lignes), imp.lignes_vers_dicts(locs), self.src, self.dest)
        self.assertEqual(bilan2['copies'], [])
        self.assertEqual(len(bilan2['deja_la']), 6)
        with open(os.path.join(self.dest, 'locuteurs.csv'), encoding='utf-8') as f:
            self.assertEqual(len(f.read().strip().splitlines()), 3)

        # 3e passage : 00003 de P02 est rejetée -> le fichier rangé est DÉPLACÉ dans _rejetes (pas supprimé)
        lignes[6][6] = 'rejetee'
        bilan3 = imp.ranger(imp.lignes_vers_dicts(lignes), imp.lignes_vers_dicts(locs), self.src, self.dest)
        self.assertEqual(len(bilan3['deplacements']), 1)
        self.assertFalse(os.path.exists(os.path.join(self.dest, 'P02_ffff', '00003.wav')))
        self.assertTrue(os.path.isfile(os.path.join(self.dest, '_rejetes', 'P02_ffff', uids[5] + '.wav')))
        # la source Drive n'est jamais touchée
        self.assertTrue(os.path.isfile(os.path.join(self.src, 'P02_ffff', uids[5] + '.wav')))

    def test_doublon_actif_et_conflit(self):
        lignes = [ENTETE_PRISES]
        for cle in (1, 7):
            l, uid = ligne_prise('00010', 1, 'waci', 'abcd1234', cle)
            lignes.append(l)
            ecrire_wav(os.path.join(self.src, 'P01_abcd', uid + '.wav'), hz=100 + cle * 50)
        # un fichier « étranger » déjà présent à la place cible ne doit pas être écrasé
        ecrire_wav(os.path.join(self.dest, 'P01_abcd', '00010.wav'), hz=999)
        avant = imp.sha1_fichier(os.path.join(self.dest, 'P01_abcd', '00010.wav'))
        bilan = imp.ranger(imp.lignes_vers_dicts(lignes), [], self.src, self.dest)
        types = sorted(p['type'] for p in bilan['problemes'])
        self.assertEqual(types, ['conflit', 'doublon_actif'])
        doublon = [p for p in bilan['problemes'] if p['type'] == 'doublon_actif'][0]
        self.assertTrue(doublon['uid'].endswith('_1'))  # la plus ancienne est mise de côté
        self.assertEqual(imp.sha1_fichier(os.path.join(self.dest, 'P01_abcd', '00010.wav')), avant)

    def test_controle_wav(self):
        d = os.path.join(self.tmp, 'c')
        ecrire_wav(os.path.join(d, 'bon.wav'))
        ecrire_wav(os.path.join(d, 'court.wav'), duree=0.3)
        ecrire_wav(os.path.join(d, 'silence.wav'), amplitude=0.0)
        ecrire_wav(os.path.join(d, 'faible.wav'), amplitude=0.02)
        ecrire_wav(os.path.join(d, 'sature.wav'), amplitude=1.2 / 1.2)
        ecrire_wav(os.path.join(d, 'stereo.wav'), canaux=2)
        ecrire_wav(os.path.join(d, '44k.wav'), freq=44100)
        ecrire_wav(os.path.join(d, 'long.wav'), duree=41, freq=16000)
        open(os.path.join(d, 'vide.wav'), 'wb').close()
        with open(os.path.join(d, 'texte.wav'), 'w') as f:
            f.write('pas un wav')
        r = {n: imp.controler_wav(os.path.join(d, n))['problemes'] for n in os.listdir(d)}
        self.assertEqual(r['bon.wav'], [])
        self.assertTrue(any('trop court' in p for p in r['court.wav']))
        self.assertTrue(any('silence' in p for p in r['silence.wav']))
        self.assertTrue(any('faible' in p for p in r['faible.wav']))
        self.assertTrue(any('saturé' in p for p in r['sature.wav']))
        self.assertTrue(any('canaux' in p for p in r['stereo.wav']))
        self.assertTrue(any('44100' in p for p in r['44k.wav']))
        self.assertTrue(any('40 s' in p for p in r['long.wav']))
        self.assertTrue(any('vide' in p for p in r['vide.wav']))
        self.assertTrue(any('mauvais format' in p for p in r['texte.wav']))

    def test_fusion_pc_et_rapport(self):
        # côté Drive
        lignes = [ENTETE_PRISES]
        l, uid = ligne_prise('00001', 1, 'waci', 'abcd1234', 1)
        lignes.append(l)
        ecrire_wav(os.path.join(self.src, 'P01_abcd', uid + '.wav'))
        imp.ranger(imp.lignes_vers_dicts(lignes), [], self.src, self.dest)
        # zip comme Google Drive : MONIA_donnees/enregistrements/...
        z = os.path.join(self.tmp, 'MONIA_donnees-20261205.zip')
        racine = os.path.join(self.tmp, 'MONIA_donnees')
        with zipfile.ZipFile(z, 'w') as zf:
            for r, _, fs in os.walk(racine):
                for f in fs:
                    p = os.path.join(r, f)
                    zf.write(p, os.path.relpath(p, self.tmp))
        extrait = os.path.join(self.tmp, 'x')
        imp._extraire_zip(z, extrait)
        source = imp._trouver_dossier(extrait, 'enregistrements')
        pc = os.path.join(self.tmp, 'pc', 'enregistrements')
        b1 = imp.fusionner_vers_pc(source, pc)
        self.assertEqual(b1['copies'], 1)
        b2 = imp.fusionner_vers_pc(source, pc)
        self.assertEqual((b2['copies'], b2['identiques'], b2['lignes_csv']), (0, 1, 0))
        # Drive rejette ensuite la prise : le PC rejoue le déplacement
        lignes[1][6] = 'rejetee'
        imp.ranger(imp.lignes_vers_dicts(lignes), [], self.src, self.dest)
        shutil.rmtree(extrait)
        os.remove(z)
        with zipfile.ZipFile(z, 'w') as zf:
            for r, _, fs in os.walk(racine):
                for f in fs:
                    p = os.path.join(r, f)
                    zf.write(p, os.path.relpath(p, self.tmp))
        imp._extraire_zip(z, extrait)
        b3 = imp.fusionner_vers_pc(imp._trouver_dossier(extrait, 'enregistrements'), pc)
        self.assertEqual(b3['deplaces'], 1)
        self.assertFalse(os.path.exists(os.path.join(pc, 'P01_abcd', '00001.wav')))
        self.assertTrue(os.path.isfile(os.path.join(pc, '_rejetes', 'P01_abcd', uid + '.wav')))
        res = imp.controler_dossier(pc, {'00001': 'Bonjour.'})
        texte = imp.rapport_controle(pc, res, [], {'00001': 'Bonjour.'})
        self.assertIn('Fichiers dans _rejetes | 1', texte)

    def test_zip_suspect(self):
        z = os.path.join(self.tmp, 'mauvais.zip')
        with zipfile.ZipFile(z, 'w') as zf:
            zf.writestr('../evasion.txt', 'x')
        with self.assertRaises(ValueError):
            imp._extraire_zip(z, os.path.join(self.tmp, 'y'))


class TestStabilite(unittest.TestCase):
    PHRASES = {'00001': "Je bois de l'eau.", '00002': "L'eau est froide.", '00003': 'Je vais au marché.',
               '00004': 'Le marché est loin.', '00005': 'Bonjour tout le monde.', '00006': 'Il pleut beaucoup.'}

    def test_choix(self):
        c = []
        def p(i, loc, v=1, cle=1):
            c.append({'id_phrase': i, 'code_locuteur': loc, 'variante': v, 'cle': cle})
        p('00005', 'A_1111'); p('00005', 'B_2222'); p('00005', 'C_3333')
        p('00001', 'A_1111'); p('00001', 'B_2222')
        p('00002', 'A_1111', 1, 1); p('00002', 'A_1111', 2, 2)
        p('00003', 'A_1111'); p('00004', 'A_1111'); p('00006', 'A_1111')
        p('00001', 'A_9999')  # même personne A sur un autre appareil : pas une nouvelle personne
        choix = st.choisir_enregistrements(c, self.PHRASES, n_max=50)
        ordre = []
        for x in choix:
            if x['id_phrase'] not in ordre:
                ordre.append(x['id_phrase'])
        self.assertEqual(ordre[:2], ['00005', '00001'])
        self.assertEqual(ordre[2], '00002')
        self.assertEqual(ordre[-1], '00006')  # ne partage aucun mot
        self.assertEqual(len(choix), len(c))
        petit = st.choisir_enregistrements(c, self.PHRASES, n_max=4)
        self.assertEqual([x['id_phrase'] for x in petit], ['00005'] * 3 + ['00003'])  # phrases multiples sans 2 places : sautées
        self.assertEqual(st.personne('A_9999'), 'A')

    def test_mesures(self):
        self.assertEqual(st.distance_edition('kitten', 'sitting'), 3)
        self.assertAlmostEqual(st.similarite('Ɖe nyo!', 'ɖe nyo'), 1.0)
        self.assertAlmostEqual(st.similarite('abcd', 'abce'), 0.75)
        self.assertEqual(st.mots_francais("Je bois de l'eau au marché."), {'bois', 'eau', 'marché'})
        lignes = [
            {'id_phrase': '00001', 'code_locuteur': 'A_1', 'transcription': 'nye no tsi'},
            {'id_phrase': '00001', 'code_locuteur': 'B_2', 'transcription': 'nye no tsii'},
            {'id_phrase': '00002', 'code_locuteur': 'A_1', 'transcription': 'tsi fa ŋutɔ'},
            {'id_phrase': '00003', 'code_locuteur': 'A_1', 'transcription': 'meyi asi me'},
            {'id_phrase': '00004', 'code_locuteur': 'A_1', 'transcription': 'asi le didi'},
            {'id_phrase': '00005', 'code_locuteur': 'A_1', 'transcription': 'ŋdi na mi'},
            {'id_phrase': '00006', 'code_locuteur': 'A_1', 'transcription': 'tsi dza gbɔ'},
        ]
        s = st.stabilite_par_phrase(lignes, self.PHRASES)
        self.assertEqual(len(s), 1)
        self.assertGreater(s[0]['similarite_entre_personnes'], 0.8)
        self.assertIsNone(s[0]['similarite_meme_personne'])
        self.assertLess(st.similarite_reference(lignes), 0.6)
        r = st.mots_recurrents(lignes, self.PHRASES)
        eau = [x for x in r if x['mot_francais'] == 'eau']
        self.assertEqual(eau[0]['chaine_waci'], 'tsi')
        marche = [x for x in r if x['mot_francais'] == 'marché']
        self.assertEqual(marche[0]['chaine_waci'], 'asi')
        self.assertEqual(marche[0]['verdict'], 'récurrente')


if __name__ == '__main__':
    unittest.main(verbosity=2)
