# Avancement du projet MONIA

Dernière mise à jour : 2026-12-08 (liste des personnes validées pour l'entraînement)

## Étape en cours

**Étape 3 – Pilote.** Collecte du porteur terminée (304 phrases) ; pilote n°2 Waci parlé → français mesuré.
Reste surtout : d'autres voix, et le sens français → Waci parlé.

## Terminé

- **Étape 1 – Recherche** (validée le 2026-12-05) : MMS ne connaît pas le Waci ; Omnilingual ASR (Meta, Apache 2.0)
  le transcrit (`wci_Latn`). Comptes rendus : `docs/recherche/`.
- **Étape 2 – Outil de collecte + 304 phrases** (validée le 2026-12-05) : application web PC/iPhone
  (dépôt `Essenam97/-monia-collecte`, version 1.8 : accord intégré (accord_v2, enregistrements privés, accord vocal avec le vrai nom), bouton « Retirer » une fiche), envoi automatique vers le Google Drive du porteur,
  surnom obligatoire et privé, variantes possibles.
- **Étape 3 (en partie)** :
  - Test n°1 d'Omnilingual ASR (2026-12-06) : transcriptions jugées très bonnes par le porteur, écriture stable
    d'un même mot (`evaluations/2026-12-06_test_omnilingual_1.md`).
  - Pilote n°1 Waci → français (2026-12-08, 84 phrases d'entraînement) : chaîne Omnilingual → NLLB-600M affiné
    fonctionnelle sur Colab gratuit ; BLEU 1,5 → 4,9, chrF 15,2 → 18,1 sur 10 phrases jamais vues
    (`evaluations/2026-12-08_pilote_1_waci_vers_francais.md`).
  - Licences : code MIT ; liste de phrases CC BY-NC 4.0 ; enregistrements privés, partage sur demande (décision du 2026-12-08) ;
    dépôt public `Essenam97/monia`.
  - Le porteur a enregistré les 304 phrases.
  - Pilote n°2 (2026-12-08, 244 phrases d'entraînement) : BLEU 1,1 → 12,0, chrF 17,9 → 27,2 sur 35 enregistrements
    jamais vus (`evaluations/2026-12-08_pilote_2_waci_vers_francais.md`).

## Reste à faire

- Étape 3 :
  - 2e locuteur (LRZ28) : 10 phrases au 2026-12-08, à poursuivre sur les phrases déjà dites par le porteur.
  - 3e locuteur : n'a pas commencé (on avance sans lui).
  - Relancer le notebook 01 (test d'écriture entre deux personnes) quand il y aura au moins 30 phrases en commun.
  - Préparer le sens français → Waci parlé (NLLB inverse + synthèse vocale avec la voix du porteur).
  - Accords des locuteurs : se font maintenant dans l'outil de collecte 1.5 (`docs/accord_locuteur.md`) ; les 4 personnes déjà enregistrées le feront au prochain lancement (version 1.5 en ligne sur l'ancienne adresse le 2026-12-08).
  - Demande d'autorisation pour le Nouveau Testament audio en Waci (Faith Comes By Hearing / Wycliffe Bénin) :
    lettres prêtes (brouillons privés), à envoyer par le porteur ; aucune utilisation sans accord écrit.
  - Nouvelle adresse sans nom de personne : https://monia-waci.github.io (organisation GitHub monia-waci, publiée par
    `outils/publier_outil_org.ps1`) ; en ligne et vérifiée le 2026-12-08 (version 1.5). Ancienne adresse gardée
    pour les 4 personnes actuelles.
  - Validation de l'étape 3 par le porteur.
- Étape 4 – Collecte élargie, nouvel entraînement à chaque palier.
- Étape 5 – Application gratuite sur téléphone.

- Audit de sécurité n°1 de l'outil de collecte (2026-12-08, `docs/securite/2026-12-08_audit_outil_collecte.md`) :
  corrections prêtes (outil 1.9 + `Code.gs`), non publiées. À faire : redéployer `Code.gs` en gardant la même adresse
  (marche à suivre dans le compte rendu), publier l'outil 1.9.
- Liste des personnes validées (2026-12-08) : faite dans le code (notebooks 00, 01, 02 régénérés,
  `importer_depuis_drive.py`, 40 tests OK), non envoyée sur GitHub. À faire par le porteur au prochain lancement
  du notebook 00 : il crée `MONIA_resultats/locuteurs_valides.txt` et s'arrête ; enlever le `#` devant les codes
  reconnus (marche à suivre : `entrainement/LISEZMOI.md`, partie 3 bis), puis relancer.

## Prochaine action

Le porteur lit le résumé de docs/recherche/donnees_et_cadre_legal.md (pistes de données + cadre légal béninois) et décide :
1. appeler l'APDP (numéro vert 150) pour savoir si une déclaration est nécessaire (collecte de voix, stockage chez Google hors du Bénin) ;
2. passer ou non à un texte d'accord accord_v3 (manques : contact du responsable, stockage hors du Bénin, durée de conservation, droits d'accès/correction/effacement, plainte à l'APDP, 18 ans et plus) ;
3. accepter ou non une exception à la règle « on ne supprime jamais » quand une personne demande l'effacement de ses enregistrements (exigé par la loi) ;
4. essai d'écoute de 20 extraits du corpus Waci de Meta (Omnilingual, CC-BY-4.0).
En parallèle : faire passer les 4 personnes sur https://monia-waci.github.io ; remplir la liste des personnes reconnues au prochain notebook 00.
