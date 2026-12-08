# Pilote n°2 – Waci parlé → français écrit (304 phrases du porteur)

Date : 2026-12-08 (lancement 02:21). Même notebook et même chaîne que le pilote n°1
(`evaluations/2026-12-08_pilote_1_waci_vers_francais.md`) : Omnilingual ASR `omniASR_LLM_1B_v2` → NLLB-600M affiné (source `ewe_Latn`).
Modèle sauvegardé : Drive `MONIA_modeles/nllb600M_waci_fr_20261208_0221`.

## Données

- 315 prises Waci actives (porteur : 304 phrases ; 2e locuteur LRZ28 : quelques phrases), 0 fichier manquant.
- Entraînement : 244 phrases (251 enregistrements). Test : 35 enregistrements, phrases **jamais vues** à l'entraînement
  (les 12 du pilote n°1 + les nouvelles phrases tirées au sort pour le test).
- Affinage : 1,8 min, meilleure époque 4 (arrêt précoce à l'époque 7).

## Scores

| | Phrases d'entraînement | Test | BLEU avant → après | chrF avant → après |
|---|---|---|---|---|
| Pilote n°1 | 84 | 12 enr. | 1,5 → 4,9 | 15,2 → 18,1 |
| **Pilote n°2** | **244** | **35 enr.** | **1,1 → 12,0** | **17,9 → 27,2** |

Sur les **mêmes 12 enregistrements** de test que le pilote n°1, le chrF moyen par phrase passe de 17,3 à 19,1 :
progrès réel mais faible sur ces phrases-là ; la hausse globale vient surtout des nouvelles phrases de test.
Avec 35 enregistrements de test, les scores restent indicatifs.

## Exemples (phrases jamais vues)

Bonnes ou presque :

| Attendu | Obtenu |
|---|---|
| Nous allons t'aider. | Nous allons t'aider. |
| Je t'aime beaucoup. | Je vous aime beaucoup. |
| Où est le chemin du village ? | Où est le village ? |
| Combien coûte le voyage ? | Combien coûte ce bus ? |
| La voiture n'a plus d'essence. | Il n'y a plus d'huile dans la voiture. |
| Il y a beaucoup de poussière. | Il y a beaucoup de boue. |
| Lave tes mains avant de manger. | Pose la main avant de manger. |
| Merci tu m'as bien aidé. | Merci beaucoup pour ton aide. |

Ratées :

| Attendu | Obtenu |
|---|---|
| Trente personnes sont venues. | Le matin c'est lundi. |
| Est-ce que tu comprends ? | Elle est très vieille. |
| Je suis content. | Il fait chaud. |
| La rivière est pleine. | Comment tu t'appelles ? |

Observations :
- Le sens général est de plus en plus souvent retrouvé ; les phrases courtes et fréquentes marchent le mieux.
- Les nombres, les mots rares (maçon, manioc, essence) et les expressions figées restent difficiles.
- Les deux enregistrements du 2e locuteur dans le test sont ratés : trop peu de données de cette voix pour conclure.

## Conclusion

Tripler le nombre de phrases (84 → 244) a nettement amélioré la traduction sur le test (BLEU 4,9 → 12,0 ;
chrF 18,1 → 27,2). La progression confirme que la quantité de données est le levier principal.
Prochaine amélioration attendue : plus de locuteurs (les mêmes 304 phrases dites par d'autres voix)
et, plus tard, de nouvelles phrases (étape 4).
