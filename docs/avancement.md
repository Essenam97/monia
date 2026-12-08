# Avancement du projet MONIA

Dernière mise à jour : 2026-12-08

## Étape en cours

**Étape 3 – Pilote.** Collecte du porteur terminée (304 phrases sur 304). Prochaine mesure du traducteur
Waci parlé → français sur l'ensemble du corpus.

## Terminé

- **Étape 1 – Recherche** (validée le 2026-12-05) : MMS ne connaît pas le Waci ; Omnilingual ASR (Meta, Apache 2.0)
  le transcrit (`wci_Latn`). Comptes rendus : `docs/recherche/`.
- **Étape 2 – Outil de collecte + 304 phrases** (validée le 2026-12-05) : application web PC/iPhone
  (dépôt `Essenam97/-monia-collecte`, version 1.4), envoi automatique vers le Google Drive du porteur,
  surnom obligatoire et privé, variantes possibles.
- **Étape 3 (en partie)** :
  - Test n°1 d'Omnilingual ASR (2026-12-06) : transcriptions jugées très bonnes par le porteur, écriture stable
    d'un même mot (`evaluations/2026-12-06_test_omnilingual_1.md`).
  - Pilote n°1 Waci → français (2026-12-08, 84 phrases d'entraînement) : chaîne Omnilingual → NLLB-600M affiné
    fonctionnelle sur Colab gratuit ; BLEU 1,5 → 4,9, chrF 15,2 → 18,1 sur 10 phrases jamais vues
    (`evaluations/2026-12-08_pilote_1_waci_vers_francais.md`).
  - Licences : code MIT, données CC BY-NC 4.0 ; dépôt public `Essenam97/monia`.
  - Le porteur a enregistré les 304 phrases.

## Reste à faire

- Étape 3 :
  - Relancer le notebook 02 avec les 304 phrases et comparer à la mesure du 2026-12-08.
  - 2e locuteur (LRZ28) : 10 phrases au 2026-12-08, à poursuivre sur les phrases déjà dites par le porteur.
  - 3e locuteur : n'a pas commencé (on avance sans lui).
  - Relancer le notebook 01 (test d'écriture entre deux personnes) quand il y aura au moins 30 phrases en commun.
  - Préparer le sens français → Waci parlé (NLLB inverse + synthèse vocale avec la voix du porteur).
  - Recueillir les accords écrits des locuteurs (`docs/accord_locuteur.md`).
  - Validation de l'étape 3 par le porteur.
- Étape 4 – Collecte élargie, nouvel entraînement à chaque palier.
- Étape 5 – Application gratuite sur téléphone.

## Prochaine action

Le porteur relance le notebook 02
(https://colab.research.google.com/github/Essenam97/monia/blob/main/entrainement/02_pilote_waci_vers_francais.ipynb),
puis envoie le .ipynb, `pilote_scores.csv` et le dernier `pilote_traductions_….csv` pour le compte rendu.
