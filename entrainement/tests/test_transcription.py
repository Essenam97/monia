# -*- coding: utf-8 -*-
r"""Tests sur le PC de transcrire_omnilingual.py, avec un FAUX modèle (faux torch + faux omnilingual_asr).
On vérifie la partie « lancer le programme avec un autre Python et relire ses résultats ».
Lancer :  python -m unittest discover -s entrainement\tests
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
DOSSIER_ENTRAINEMENT = os.path.dirname(ICI)
sys.path.insert(0, DOSSIER_ENTRAINEMENT)
import transcrire_omnilingual as tro  # noqa: E402

FAUX_TORCH = r'''
bfloat16 = 'torch.bfloat16'
float32 = 'torch.float32'


class _Cuda:
    class OutOfMemoryError(RuntimeError):
        pass

    @staticmethod
    def is_available():
        return True

    @staticmethod
    def get_device_capability():
        return (7, 5)

    @staticmethod
    def get_device_name():
        return 'Faux GPU T4'

    @staticmethod
    def empty_cache():
        pass

    @staticmethod
    def memory_allocated():
        return 0


cuda = _Cuda()
'''

FAUX_PIPELINE = r'''
import os
import torch


class ASRInferencePipeline:
    def __init__(self, model_card, device, dtype):
        assert device == 'cuda'
        mode = os.environ.get('FAUX_MODE', '')
        if mode == 'oom_1b' and '_1B' in model_card:
            raise torch.cuda.OutOfMemoryError('CUDA out of memory (faux)')
        if mode == 'tuer_1b' and '_1B' in model_card:
            os._exit(137)   # comme un programme tué par manque de RAM
        if mode == 'erreur':
            raise ValueError('faux problème de chargement')
        self.carte, self.dtype = model_card, dtype

    def transcribe(self, chemins, lang=None, batch_size=1):
        if os.environ.get('FAUX_MODE') == 'oom_lot' and len(chemins) > 1:
            raise torch.cuda.OutOfMemoryError('CUDA out of memory (faux, lot)')
        return ['%s|%s|%s' % (self.carte, lang[i] if lang else '-', os.path.basename(c)) for i, c in enumerate(chemins)]
'''


class TestTranscriptionSeparee(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.mkdtemp(prefix='monia_tr_')
        faux = os.path.join(self.dossier, 'faux_paquets')
        fichiers = {
            'torch/__init__.py': FAUX_TORCH,
            'omnilingual_asr/__init__.py': '',
            'omnilingual_asr/models/__init__.py': '',
            'omnilingual_asr/models/inference/__init__.py': '',
            'omnilingual_asr/models/inference/pipeline.py': FAUX_PIPELINE,
            'omnilingual_asr/models/wav2vec2_llama/__init__.py': '',
            'omnilingual_asr/models/wav2vec2_llama/lang_ids.py': "supported_langs = ['wci_Latn', 'fra_Latn']\n",
        }
        for nom, texte in fichiers.items():
            chemin = os.path.join(faux, *nom.split('/'))
            os.makedirs(os.path.dirname(chemin), exist_ok=True)
            with open(chemin, 'w', encoding='utf-8') as f:
                f.write(texte)
        self.faux = faux
        audio = os.path.join(self.dossier, 'audio')
        os.makedirs(audio)
        self.chemins = [os.path.join(audio, 'LOC_ab12__%05d_é.wav' % i) for i in range(1, 8)]
        for c in self.chemins:
            open(c, 'wb').close()
        self.sortie = os.path.join(self.dossier, 'resultats.json')
        self.messages = []

    def tearDown(self):
        shutil.rmtree(self.dossier, ignore_errors=True)

    def lancer(self, mode='', modele='omniASR_LLM_1B_v2', langue='wci_Latn', taille_lot=3):
        return tro.lancer_transcription(sys.executable, self.chemins, self.sortie, modele, langue, taille_lot,
                                        env_supp={'PYTHONPATH': self.faux, 'FAUX_MODE': mode},
                                        afficher=self.messages.append)

    def test_normal(self):
        res = self.lancer()
        self.assertTrue(res['termine'])
        self.assertEqual(res['modele'], 'omniASR_LLM_1B_v2')
        self.assertEqual(res['precision'], 'float32')        # GPU de génération 7.5 (T4)
        self.assertEqual(res['gpu'], 'Faux GPU T4')
        self.assertEqual(list(res['transcriptions']), self.chemins)   # ordre et chemins conservés
        for c in self.chemins:
            self.assertEqual(res['transcriptions'][c], 'omniASR_LLM_1B_v2|wci_Latn|' + os.path.basename(c))
        texte = '\n'.join(self.messages)
        self.assertIn('7/7 transcrits', texte)
        self.assertIn('wci_Latn fait bien partie', texte)
        with open(self.sortie, encoding='utf-8') as f:       # le fichier relu est bien du JSON
            self.assertEqual(json.load(f)['nb_total'], 7)

    def test_ctc_sans_langue(self):
        res = self.lancer(modele='omniASR_CTC_1B_v2', langue=None, taille_lot=8)
        self.assertTrue(all(t.startswith('omniASR_CTC_1B_v2|-|') for t in res['transcriptions'].values()))

    def test_memoire_gpu_insuffisante_repli_300m(self):
        res = self.lancer(mode='oom_1b')
        self.assertEqual(res['modele'], 'omniASR_LLM_300M_v2')
        self.assertEqual(res['modele_demande'], 'omniASR_LLM_1B_v2')
        self.assertIn('Mémoire GPU insuffisante', '\n'.join(self.messages))

    def test_memoire_insuffisante_pour_un_lot(self):
        res = self.lancer(mode='oom_lot')
        self.assertEqual(len(res['transcriptions']), 7)

    def test_programme_tue_repli_300m(self):
        res = self.lancer(mode='tuer_1b')
        self.assertEqual(res['modele'], 'omniASR_LLM_300M_v2')
        texte = '\n'.join(self.messages)
        self.assertIn('ÉCHEC de la transcription (code de sortie 137)', texte)
        self.assertIn('Nouvel essai automatique', texte)

    def test_erreur_affiche_tout(self):
        with self.assertRaises(RuntimeError):
            self.lancer(mode='erreur')
        texte = '\n'.join(self.messages)
        self.assertIn('ÉCHEC de la transcription', texte)
        self.assertIn('Traceback', texte)                     # sortie d'erreur complète affichée
        self.assertIn('ValueError: faux problème de chargement', texte)

    def test_choix_du_mode(self):
        self.assertTrue(tro.besoin_python_separe((3, 13, 16)))
        self.assertTrue(tro.besoin_python_separe((3, 14)))
        self.assertFalse(tro.besoin_python_separe((3, 12, 11)))
        self.assertEqual(tro.nom_repli_petit('omniASR_LLM_1B_v2'), 'omniASR_LLM_300M_v2')
        self.assertIsNone(tro.nom_repli_petit('omniASR_LLM_300M_v2'))

    def test_env_propre(self):
        os.environ['PYTHONPATH'] = '/env/python'
        os.environ['UV_CONSTRAINT'] = 'x'
        try:
            env = tro.env_propre()
        finally:
            del os.environ['PYTHONPATH'], os.environ['UV_CONSTRAINT']
        self.assertNotIn('PYTHONPATH', env)
        self.assertNotIn('UV_CONSTRAINT', env)

    def test_notebook_contient_la_copie_exacte(self):
        with open(os.path.join(DOSSIER_ENTRAINEMENT, '01_test_omnilingual_waci.ipynb'), encoding='utf-8') as f:
            nb = json.load(f)
        with open(os.path.join(DOSSIER_ENTRAINEMENT, 'transcrire_omnilingual.py'), encoding='utf-8') as f:
            programme = f.read()
        cellules = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code'
                    and ''.join(c['source']).startswith('%%writefile /content/transcrire_omnilingual.py')]
        self.assertEqual(len(cellules), 1)
        self.assertTrue(cellules[0].endswith(programme.rstrip('\n')),
                        'Notebook pas à jour : relancez python entrainement\\construire_notebooks.py')
        self.assertNotIn('STOP', ''.join(''.join(c['source']) for c in nb['cells']))


if __name__ == '__main__':
    unittest.main()
