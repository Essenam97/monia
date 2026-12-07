# -*- coding: utf-8 -*-
r"""Tests sur le PC de pilote.py (normalisation, découpage reproductible, cache, choix des prises).
Lancer :  python -m unittest discover -s entrainement\tests
"""
import array
import os
import shutil
import sys
import tempfile
import unittest
import wave

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
import pilote as pl  # noqa: E402


def ecrire_wav(chemin, secondes=2.0, amplitude=8000, freq=16000):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    n = int(secondes * freq)
    ech = array.array('h', [amplitude if (k // 20) % 2 else -amplitude for k in range(n)])
    with wave.open(chemin, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(freq)
        w.writeframes(ech.tobytes())


class TestNormalisation(unittest.TestCase):
    def test_remplacements_et_espaces(self):
        self.assertEqual(pl.normaliser_waci('  Ye ðo  la. '), 'ye ɖo la')
        self.assertEqual(pl.normaliser_waci('Ðe nyo!'), 'ɖe nyo')          # majuscule Ð -> ð -> ɖ
        self.assertEqual(pl.normaliser_waci('đo'), 'ɖo')
        self.assertEqual(pl.normaliser_waci('Xɔlɔ̃,\tnye\nleke?'), 'xɔlɔ̃ nye leke')
        self.assertEqual(pl.normaliser_waci(None), '')
        self.assertEqual(pl.normaliser_waci('...'), '')

    def test_garde_lettres_speciales_tons_et_d(self):
        self.assertEqual(pl.normaliser_waci('ƑƐƆŊ ɣʋ'), 'ƒɛɔŋ ɣʋ')
        self.assertEqual(pl.normaliser_waci('do ɖo'), 'do ɖo')               # d et ɖ ne sont PAS fusionnés
        self.assertEqual(pl.normaliser_waci('ètɔ́'), 'ètɔ́')                 # tons gardés
        # forme décomposée (e + accent séparé) -> même résultat que la forme composée (NFC)
        self.assertEqual(pl.normaliser_waci('è'), 'è')
        self.assertEqual(pl.normaliser_waci('lãvi'), pl.normaliser_waci('lãvi'))


class TestDecoupage(unittest.TestCase):
    IDS = ['%05d' % i for i in range(1, 301)]

    def test_reproductible_et_proportion(self):
        a = pl.decouper_ids(self.IDS)
        b = pl.decouper_ids(list(reversed(self.IDS)))
        self.assertEqual(a, b)
        n_test = sum(1 for e in a.values() if e == 'test')
        n_val = sum(1 for e in a.values() if e == 'validation')
        self.assertTrue(25 <= n_test <= 65, n_test)    # ≈ 15 % de 300 = 45
        self.assertTrue(10 <= n_val <= 45, n_val)      # ≈ 10 % de 255
        self.assertNotEqual(a, pl.decouper_ids(self.IDS, graine=1))  # la graine compte

    def test_stable_quand_on_ajoute_des_phrases(self):
        petit = pl.decouper_ids(self.IDS[:100])
        grand = pl.decouper_ids(self.IDS)
        for i, e in petit.items():
            self.assertEqual(grand[i], e)

    def test_anciens_tests_restent_en_test(self):
        a = pl.decouper_ids(self.IDS[:50])
        train = [i for i, e in a.items() if e == 'entrainement'][:3]
        b = pl.decouper_ids(self.IDS[:50], ids_test_deja=train)
        for i in train:
            self.assertEqual(b[i], 'test')

    def test_jamais_vide_avec_7_phrases(self):
        for depart in range(0, 200, 7):
            a = pl.decouper_ids(self.IDS[depart:depart + 7])
            self.assertIn('test', a.values())
            self.assertIn('validation', a.values())

    def test_fichier_decoupage(self):
        d = tempfile.mkdtemp()
        try:
            chemin = os.path.join(d, 'decoupage_test.csv')
            self.assertEqual(pl.lire_decoupage(chemin), (set(), None))
            aff = {'00001': 'test', '00002': 'entrainement', '00003': 'validation'}
            ids = pl.ecrire_decoupage(chemin, aff, 'B', {'00001': 'Bonjour.'}, ids_test_deja={'00009'})
            self.assertEqual(ids, ['00001', '00009'])
            self.assertEqual(pl.lire_decoupage(chemin), ({'00001', '00009'}, 'B'))
        finally:
            shutil.rmtree(d)


class TestLocuteurEtPaires(unittest.TestCase):
    def prises(self):
        p = []
        for i in range(30):
            p.append({'code_locuteur': 'A_iPho', 'id_phrase': '%05d' % i})
        for i in range(15):
            p.append({'code_locuteur': 'B_Win3', 'id_phrase': '%05d' % i})
        for i in range(12):
            p.append({'code_locuteur': 'C_iPho', 'id_phrase': '%05d' % i})
        return p

    def test_choix_personne(self):
        p = self.prises()
        self.assertIsNone(pl.choisir_personne_test(p[:45]))          # 2 personnes seulement
        self.assertEqual(pl.choisir_personne_test(p), 'C')            # la moins fournie (>= 10 prises), pas A
        self.assertEqual(pl.choisir_personne_test(p, deja='B'), 'B')  # choix précédent gardé
        self.assertEqual(pl.choisir_personne_test(p, deja='A'), 'C')  # jamais la voix principale
        self.assertEqual(pl.choisir_personne_test(p[:45] + p[45:50]), 'B')  # C a moins de 10 prises -> B
        self.assertIsNone(pl.choisir_personne_test(p[:30] + p[30:35] + p[45:50]))  # B et C trop petits

    def test_paires_et_separation(self):
        phrases = {'00001': 'Bonjour.', '00002': 'Merci.', '00003': 'Le riz.'}
        aff = {'00001': 'test', '00002': 'entrainement', '00003': 'validation'}
        lignes = [
            {'uid': 'u1', 'code_locuteur': 'A_iPho', 'id_phrase': '00001', 'transcription': 'Ðe nyo'},
            {'uid': 'u2', 'code_locuteur': 'A_iPho', 'id_phrase': '00002', 'transcription': 'akpe'},
            {'uid': 'u3', 'code_locuteur': 'C_iPho', 'id_phrase': '00002', 'transcription': 'akpe o'},
            {'uid': 'u4', 'code_locuteur': 'C_Win3', 'id_phrase': '00001', 'transcription': 'ɖe nyo'},
            {'uid': 'u5', 'code_locuteur': 'A_iPho', 'id_phrase': '00003', 'transcription': ' . '},  # vide
            {'uid': 'u6', 'code_locuteur': 'A_iPho', 'id_phrase': '00099', 'transcription': 'xx'},   # pas de fr
        ]
        paires = pl.construire_paires(lignes, phrases, aff, personne_test='C')
        ens = {p['uid']: p['ensemble'] for p in paires}
        self.assertEqual(ens, {'u1': 'test', 'u2': 'entrainement', 'u3': 'test_locuteur', 'u4': 'test'})
        self.assertEqual([p['waci'] for p in paires if p['uid'] == 'u1'], ['ɖe nyo'])
        self.assertEqual(pl.verifier_separation(paires), [])
        self.assertEqual(pl.compter(paires)['test'], (2, 1))
        # une fuite volontaire est bien détectée
        fuite = paires + [dict(paires[0], ensemble='entrainement', uid='u7')]
        self.assertTrue(pl.verifier_separation(fuite))


class TestCache(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_cache_ajoute_seulement_les_nouvelles(self):
        chemin = os.path.join(self.d, 'transcriptions_waci.csv')
        prises = [{'uid': 'A_%d' % k, 'code_locuteur': 'A_iPho', 'id_phrase': '%05d' % k, 'variante': 1,
                   'nom_fichier': 'A_%d.wav' % k, 'duree_reelle': 2.0} for k in range(1, 5)]
        cache = pl.lire_cache(chemin)
        self.assertEqual(cache, {})
        a_faire = pl.prises_a_transcrire(prises[:2], cache)
        self.assertEqual(len(a_faire), 2)
        cache.update(pl.lignes_cache(a_faire, {'A_1': 'ɖe nyo', 'A_2': 'akpe'}, 'omniASR_LLM_1B_v2', 'wci_Latn'))
        pl.ecrire_cache(chemin, cache)
        self.assertFalse(os.path.exists(chemin + '.tmp'))
        # 2e passage : seules les 2 nouvelles prises sont à transcrire, les anciennes ne bougent pas
        cache2 = pl.lire_cache(chemin)
        self.assertEqual(cache2['A_1']['transcription'], 'ɖe nyo')
        self.assertEqual(cache2['A_1']['duree_s'], '2.00')
        a_faire2 = pl.prises_a_transcrire(prises, cache2)
        self.assertEqual([p['uid'] for p in a_faire2], ['A_3', 'A_4'])
        # une transcription manquante (échec) n'est pas mise en cache : elle sera refaite la fois suivante
        cache2.update(pl.lignes_cache(a_faire2, {'A_3': 'mɔlu'}, 'omniASR_LLM_1B_v2', 'wci_Latn'))
        pl.ecrire_cache(chemin, cache2)
        cache3 = pl.lire_cache(chemin)
        self.assertEqual(sorted(cache3), ['A_1', 'A_2', 'A_3'])
        self.assertEqual([p['uid'] for p in pl.prises_a_transcrire(prises, cache3)], ['A_4'])
        with open(chemin, encoding='utf-8-sig') as f:
            self.assertEqual(f.readline().strip(), ','.join(pl.COLONNES_CACHE))

    def test_reprise_du_notebook_01(self):
        chemin = os.path.join(self.d, 'test_omnilingual.csv')
        with open(chemin, 'w', encoding='utf-8-sig') as f:
            f.write('id_phrase,code_locuteur,variante,duree_s,transcription,modele,fichier_drive,uid\n'
                    '00002,A_iPho,1,2.1,xɔlɔ̃ nye,omniASR_LLM_1B_v2,MONIA_enregistrements/A_iPho/u1.wav,u1\n'
                    '00003,A_iPho,1,2.2,akpe,omniASR_LLM_300M_v2,MONIA_enregistrements/A_iPho/u2.wav,u2\n')
        r = pl.reprendre_test_omnilingual(chemin, 'omniASR_LLM_1B_v2')
        self.assertEqual(list(r), ['u1'])                       # le 300M n'est pas repris
        self.assertEqual(r['u1']['nom_fichier'], 'u1.wav')
        self.assertEqual(pl.reprendre_test_omnilingual(os.path.join(self.d, 'absent.csv'), 'x'), {})


class TestPrisesEtControle(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_prises_utilisables_et_rapport(self):
        src = os.path.join(self.d, 'MONIA_enregistrements')
        ecrire_wav(os.path.join(src, 'A_iPho', 'A_1.wav'))
        ecrire_wav(os.path.join(src, 'A_iPho', 'A_3.wav'))
        ecrire_wav(os.path.join(src, 'A_iPho', 'A_4.wav'), secondes=0.3)            # trop court
        ecrire_wav(os.path.join(src, 'A_iPho', 'A_5.wav'), amplitude=10)            # silence
        ecrire_wav(os.path.join(src, 'A_iPho', 'A_6.wav'), amplitude=1000)          # faible : gardé
        ecrire_wav(os.path.join(src, 'B_Win3', 'B_1.wav'))
        entete = ['uid', 'code', 'appareil', 'id_phrase', 'variante', 'piste', 'statut', 'nom_fichier', 'surnom']
        prises = [dict(zip(entete, l)) for l in [
            ['A_1', 'A', 'iPhone', '1', '1', 'waci', 'active', 'A_1.wav', 'x'],
            ['A_2', 'A', 'iPhone', '1', '1', 'waci', 'rejetee', 'A_2.wav', 'x'],      # rejetée
            ['A_3', 'A', 'iPhone', '2', '1', 'waci', 'active', 'A_3.wav', 'x'],
            ['A_4', 'A', 'iPhone', '3', '1', 'waci', 'active', 'A_4.wav', 'x'],
            ['A_5', 'A', 'iPhone', '4', '1', 'waci', 'active', 'A_5.wav', 'x'],
            ['A_6', 'A', 'iPhone', '5', '1', 'waci', 'active', 'A_6.wav', 'x'],
            ['A_7', 'A', 'iPhone', '6', '1', 'waci', 'active', 'A_7.wav', 'x'],       # fichier absent
            ['A_8', 'A', 'iPhone', '2', '1', 'fr', 'active', 'A_8.wav', 'x'],         # piste française
            ['B_1', 'B', 'Win32', '1', '1', 'waci', 'active', 'B_1.wav', 'y'],        # pas d'accord
        ]]
        locuteurs = [{'code': 'A', 'appareil': 'iPhone', 'consentement': 'oui', 'surnom': 'PRIVE'},
                     {'code': 'B', 'appareil': 'Win32', 'consentement': 'non', 'surnom': 'PRIVE2'}]
        trouvees, manquantes = pl.prises_utilisables(prises, locuteurs, src)
        self.assertEqual(sorted(p['uid'] for p in trouvees), ['A_1', 'A_3', 'A_4', 'A_5', 'A_6'])
        self.assertEqual([p['uid'] for p in manquantes], ['A_7'])
        gardees, ecartees = pl.trier_par_controle(trouvees)
        self.assertEqual(sorted(p['uid'] for p in gardees), ['A_1', 'A_3', 'A_6'])
        self.assertEqual(sorted(p['uid'] for p in ecartees), ['A_4', 'A_5'])
        texte = pl.rapport_controle_pilote(gardees, ecartees, manquantes, {'00001': 'a', '00002': 'b'})
        self.assertIn('| Prises utilisées | 3 |', texte)
        self.assertIn('trop court', texte)
        self.assertIn('silence', texte)
        self.assertIn('son très faible', texte)
        self.assertIn('A_7.wav', texte)
        self.assertIn('00005', texte)  # numéro absent de la liste des phrases
        self.assertNotIn('PRIVE', texte)


class TestArretPrecoce(unittest.TestCase):
    def test_regle(self):
        self.assertEqual(pl.arret_precoce([], 2), (None, False))
        self.assertEqual(pl.arret_precoce([10.0], 2), (0, False))
        self.assertEqual(pl.arret_precoce([10.0, 12.0, 11.0], 2), (1, False))
        self.assertEqual(pl.arret_precoce([10.0, 12.0, 11.0, 12.0], 2), (1, True))   # égalité : pas un progrès
        self.assertEqual(pl.arret_precoce([10.0, 9.0, 8.0], 2), (0, True))           # jamais mieux qu'avant


if __name__ == '__main__':
    unittest.main(verbosity=2)
