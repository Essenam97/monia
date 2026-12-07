# -*- coding: utf-8 -*-
r"""Test de traduction_nllb.py avec un modèle M2M100 MINUSCULE à poids aléatoires (quelques secondes sur CPU).
Sauté automatiquement si torch / transformers / sacrebleu ne sont pas installés (cas normal sur le PC du porteur),
ou si le tokenizer NLLB (22 Mo) ne peut pas être téléchargé.
Lancer :  python -m unittest discover -s entrainement\tests
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ICI))
import pilote as pl  # noqa: E402
import traduction_nllb as tn  # noqa: E402

DISPONIBLE = all(importlib.util.find_spec(m) for m in ('torch', 'transformers', 'sacrebleu'))


@unittest.skipUnless(DISPONIBLE, 'torch / transformers / sacrebleu absents (normal sur le PC)')
class TestTraductionNllb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from transformers import AutoTokenizer, M2M100Config, M2M100ForConditionalGeneration
        try:
            cls.tok = AutoTokenizer.from_pretrained(tn.MODELE_BASE, src_lang=tn.LANGUE_SOURCE, tgt_lang=tn.LANGUE_CIBLE)
        except Exception as e:  # pas d'Internet
            raise unittest.SkipTest('tokenizer NLLB indisponible : %s' % e)
        cfg = M2M100Config(vocab_size=len(cls.tok), d_model=16, encoder_layers=1, decoder_layers=1,
                           encoder_attention_heads=2, decoder_attention_heads=2, encoder_ffn_dim=32, decoder_ffn_dim=32,
                           max_position_embeddings=256, pad_token_id=cls.tok.pad_token_id, bos_token_id=0,
                           eos_token_id=2, decoder_start_token_id=2)
        cls.cfg = cfg
        cls.Modele = M2M100ForConditionalGeneration

    def test_lettres_waci_connues(self):
        self.assertLess(tn.part_inconnus(self.tok, ['xɔlɔ̃ nye leke ye fɔ̃ ɖo', 'mɔlu kple lãvi', 'ŋkeke ƒe ɣe ʋu']), 0.05)

    def test_affiner_traduire_sauvegarder(self):
        import torch
        torch.manual_seed(0)
        modele = self.Modele(self.cfg)
        paires = [{'waci': pl.normaliser_waci('akpe ðe asi %d' % k), 'francais': 'Merci au marché.'} for k in range(12)]
        hist = tn.affiner(modele, self.tok, 'cpu', paires[:10], paires[10:], epoques_max=2, patience=1, taux=3e-3,
                          taille_lot=4, geler_plongements=False, arret_precoce=pl.arret_precoce, afficher=lambda *a: None)
        self.assertEqual(hist[0]['epoque'], 0)
        self.assertTrue(1 <= len(hist) - 1 <= 2)
        self.assertLess(hist[-1]['perte_entrainement'], 20)
        sortie = tn.traduire(modele, self.tok, ['akpe ɖe asi'], 'cpu', faisceaux=1)
        self.assertEqual(len(sortie), 1)
        s = tn.scores(['Merci au marché.'], ['Merci au marché.'])
        self.assertEqual((s['bleu'], s['chrf'], s['n']), (100.0, 100.0, 1))
        d = tempfile.mkdtemp()
        try:
            dossier = os.path.join(d, 'modele')
            tn.sauvegarder(modele, self.tok, dossier, '# info\nLicence : CC-BY-NC 4.0\n')
            self.assertTrue(os.path.exists(os.path.join(dossier, 'INFO_MODELE.md')))
            self.assertTrue(any(f.endswith('.safetensors') for f in os.listdir(dossier)))
            with self.assertRaises(RuntimeError):  # on n'écrase jamais
                tn.sauvegarder(modele, self.tok, dossier, 'x')
        finally:
            shutil.rmtree(d)


if __name__ == '__main__':
    unittest.main(verbosity=2)
