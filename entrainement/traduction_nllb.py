# -*- coding: utf-8 -*-
r"""
Traduction « Waci écrit par la machine » -> français avec NLLB-200, et affinage (notebook 02, copié tel quel
dans Colab par la cellule %%writefile).

Tourne dans le Python PRINCIPAL de Colab (torch et transformers y sont déjà installés ; seul sacrebleu est ajouté).
Omnilingual ASR, lui, tourne dans le Python 3.12 séparé (transcrire_omnilingual.py) : les deux ne se mélangent pas.

torch, transformers et sacrebleu ne sont importés qu'à l'intérieur des fonctions : ce fichier peut être importé
partout (tests sur le PC).

Sources (vérifiées le 7 décembre 2026) :
- modèle, licence CC-BY-NC 4.0, ewe_Latn et fra_Latn dans la liste des langues, entrées <= 512 jetons :
  https://huggingface.co/facebook/nllb-200-distilled-600M
- emploi du tokenizer (src_lang, tgt_lang, text_target) et de forced_bos_token_id :
  https://huggingface.co/docs/transformers/model_doc/nllb
- sacrebleu (BLEU, chrF ; licence Apache-2.0) : https://github.com/mjpost/sacrebleu
"""
import math
import os
import random
import time

MODELE_BASE = 'facebook/nllb-200-distilled-600M'
LANGUE_SOURCE = 'ewe_Latn'   # le Waci n'existe pas dans NLLB : on part de l'éwé, langue gbe voisine
LANGUE_CIBLE = 'fra_Latn'
LONGUEUR_MAX = 128           # jetons ; les phrases du corpus sont courtes


def appareil():
    import torch
    return 'cuda' if torch.cuda.is_available() else 'cpu'


def charger_nllb(nom=MODELE_BASE, source=LANGUE_SOURCE, cible=LANGUE_CIBLE, device=None, afficher=print):
    """Télécharge (1re fois) et charge NLLB en float32 (sûr sur T4). Renvoie (modele, tokenizer, device)."""
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    device = device or appareil()
    debut = time.time()
    tok = AutoTokenizer.from_pretrained(nom, src_lang=source, tgt_lang=cible)
    for code in (source, cible):
        if tok.convert_tokens_to_ids(code) == tok.unk_token_id:
            raise RuntimeError('Le code langue %s est inconnu de ce modèle.' % code)
    modele = AutoModelForSeq2SeqLM.from_pretrained(nom)
    modele.to(device)
    modele.eval()
    n = sum(p.numel() for p in modele.parameters())
    afficher('Modèle %s chargé en %.0f s (%.0f millions de paramètres, sur %s).'
             % (nom, time.time() - debut, n / 1e6, device))
    return modele, tok, device


def part_inconnus(tok, textes):
    """Part des morceaux de mots que le tokenizer ne connaît pas (<unk>). Proche de 0 = les lettres Waci
    (ɖ ɛ ɔ ŋ ...) sont bien reconnues."""
    total = inconnus = 0
    for t in textes:
        ids = tok(t, add_special_tokens=False)['input_ids']
        total += len(ids)
        inconnus += sum(1 for i in ids if i == tok.unk_token_id)
    return inconnus / float(total) if total else 0.0


def traduire(modele, tok, textes, device, cible=LANGUE_CIBLE, taille_lot=16, faisceaux=4, afficher=None):
    """Traduit une liste de textes (langue source = celle du tokenizer). Renvoie la liste des traductions."""
    import torch
    modele.eval()
    id_cible = tok.convert_tokens_to_ids(cible)
    sortie = []
    for k in range(0, len(textes), taille_lot):
        lot = list(textes[k:k + taille_lot])
        enc = tok(lot, return_tensors='pt', padding=True, truncation=True, max_length=LONGUEUR_MAX).to(device)
        with torch.no_grad():
            gen = modele.generate(**enc, forced_bos_token_id=id_cible, num_beams=faisceaux,
                                  max_new_tokens=LONGUEUR_MAX)
        sortie += tok.batch_decode(gen, skip_special_tokens=True)
        if afficher:
            afficher('    %d/%d traduites' % (len(sortie), len(textes)))
    return [s.strip() for s in sortie]


def scores(hypotheses, references):
    """BLEU et chrF (sacrebleu, réglages par défaut), entre 0 et 100. Une référence par phrase."""
    from sacrebleu.metrics import BLEU, CHRF
    if not hypotheses:
        return {'bleu': None, 'chrf': None, 'n': 0}
    bleu = BLEU().corpus_score(list(hypotheses), [list(references)])
    chrf = CHRF().corpus_score(list(hypotheses), [list(references)])
    return {'bleu': round(bleu.score, 1), 'chrf': round(chrf.score, 1), 'n': len(hypotheses)}


def _copie_cpu(modele):
    """Copie des poids sur le processeur (pour garder la meilleure époque). Les poids partagés (le tableau des
    mots sert 4 fois dans NLLB) ne sont copiés qu'une fois : ~2,5 Go de RAM au lieu de ~5,5 Go."""
    deja, copie = {}, {}
    for k, v in modele.state_dict().items():
        cle = (v.data_ptr(), tuple(v.shape), str(v.dtype))
        if cle not in deja:
            deja[cle] = v.detach().to('cpu', copy=True)
        copie[k] = deja[cle]
    return copie


def _lots(paires, taille, graine):
    ordre = list(range(len(paires)))
    random.Random(graine).shuffle(ordre)
    for k in range(0, len(ordre), taille):
        yield [paires[i] for i in ordre[k:k + taille]]


def affiner(modele, tok, device, entrainement, validation, epoques_max=8, patience=2, taux=1e-4,
            taille_lot=8, lissage=0.1, geler_plongements=True, graine=2026, arret_precoce=None, afficher=print):
    """Affine NLLB sur des paires {'waci', 'francais'}.
    Après chaque époque : traduction de la validation et score chrF. On garde les poids de la MEILLEURE époque
    (l'époque 0 = le modèle avant affinage) et on s'arrête si rien ne s'améliore pendant `patience` époques.
    `arret_precoce(scores, patience) -> (meilleure, arreter)` vient de pilote.py.
    Renvoie l'historique [{epoque, perte_entrainement, chrf_validation, bleu_validation, duree_s}]."""
    import torch
    if arret_precoce is None:
        def arret_precoce(scores, patience):  # même règle que pilote.arret_precoce
            meilleur = max(range(len(scores)), key=lambda k: (scores[k], -k))
            return meilleur, (len(scores) - 1 - meilleur) >= patience
    torch.manual_seed(graine)
    random.seed(graine)
    if geler_plongements:
        # Le tableau des « mots » (256 000 x 1 024 nombres, ~40 % du modèle) est gelé : moins de mémoire et
        # moins de risque d'apprendre par cœur avec quelques centaines de phrases.
        modele.get_input_embeddings().weight.requires_grad_(False)
    params = [p for p in modele.parameters() if p.requires_grad]
    afficher('Paramètres réglés : %.0f millions sur %.0f.'
             % (sum(p.numel() for p in params) / 1e6, sum(p.numel() for p in modele.parameters()) / 1e6))
    opt = torch.optim.AdamW(params, lr=taux, weight_decay=0.01)
    pas_par_epoque = max(1, math.ceil(len(entrainement) / float(taille_lot)))
    total = pas_par_epoque * epoques_max
    echauffement = max(1, int(0.1 * total))

    def facteur(pas):  # montée douce sur 10 % des pas, puis descente linéaire
        if pas < echauffement:
            return (pas + 1) / float(echauffement)
        return max(0.0, (total - pas) / float(max(1, total - echauffement)))
    planif = torch.optim.lr_scheduler.LambdaLR(opt, facteur)
    perte_fn = torch.nn.CrossEntropyLoss(ignore_index=-100, label_smoothing=lissage)

    src_val = [p['waci'] for p in validation]
    ref_val = [p['francais'] for p in validation]

    def evaluer():
        s = scores(traduire(modele, tok, src_val, device), ref_val)
        return s['chrf'] or 0.0, s['bleu']

    historique = []
    chrf0, bleu0 = evaluer()
    historique.append({'epoque': 0, 'perte_entrainement': None, 'chrf_validation': chrf0,
                       'bleu_validation': bleu0, 'duree_s': 0})
    afficher('Époque 0 (avant affinage) : chrF validation = %.1f' % chrf0)
    meilleur_etat = _copie_cpu(modele)
    for epoque in range(1, epoques_max + 1):
        debut = time.time()
        modele.train()
        pertes = []
        for lot in _lots(entrainement, taille_lot, graine + epoque):
            enc = tok([p['waci'] for p in lot], text_target=[p['francais'] for p in lot], return_tensors='pt',
                      padding=True, truncation=True, max_length=LONGUEUR_MAX)
            etiquettes = enc['labels']
            etiquettes[etiquettes == tok.pad_token_id] = -100
            enc = {k: v.to(device) for k, v in enc.items()}
            enc['labels'] = etiquettes.to(device)
            logits = modele(**enc).logits
            perte = perte_fn(logits.reshape(-1, logits.size(-1)), enc['labels'].reshape(-1))
            perte.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step()
            planif.step()
            opt.zero_grad(set_to_none=True)
            pertes.append(float(perte.detach()))
        chrf, bleu = evaluer()
        historique.append({'epoque': epoque, 'perte_entrainement': round(sum(pertes) / max(1, len(pertes)), 3),
                           'chrf_validation': chrf, 'bleu_validation': bleu, 'duree_s': round(time.time() - debut)})
        meilleure, arreter = arret_precoce([h['chrf_validation'] for h in historique], patience)
        afficher('Époque %d/%d : perte %.3f | chrF validation %.1f | meilleure époque : %d | %.0f s'
                 % (epoque, epoques_max, historique[-1]['perte_entrainement'], chrf, meilleure,
                    time.time() - debut))
        if meilleure == epoque:
            meilleur_etat = _copie_cpu(modele)
        if arreter:
            afficher('Arrêt précoce : pas de progrès sur la validation depuis %d époque(s).' % patience)
            break
    meilleure, _ = arret_precoce([h['chrf_validation'] for h in historique], patience)
    modele.load_state_dict(meilleur_etat)
    modele.eval()
    del meilleur_etat
    if device == 'cuda':
        torch.cuda.empty_cache()
    afficher('On garde les poids de l\'époque %d.%s' % (
        meilleure, ' (Aucune époque n\'a fait mieux que le modèle de départ.)' if meilleure == 0 else ''))
    return historique


def sauvegarder(modele, tok, dossier, texte_info, demi_precision=True):
    """Écrit le modèle (format safetensors) + le tokenizer + INFO_MODELE.md dans `dossier` (doit être neuf).
    demi_precision=True : poids en float16 (~1,2 Go au lieu de ~2,5 Go). ATTENTION : convertit le modèle en mémoire."""
    import torch
    if os.path.exists(dossier):
        raise RuntimeError('Le dossier existe déjà (on n\'écrase jamais) : ' + dossier)
    os.makedirs(dossier)
    if demi_precision:
        modele.to(torch.float16)
    modele.save_pretrained(dossier)
    tok.save_pretrained(dossier)
    with open(os.path.join(dossier, 'INFO_MODELE.md'), 'w', encoding='utf-8') as f:
        f.write(texte_info)
    return dossier
