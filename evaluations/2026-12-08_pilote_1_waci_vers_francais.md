# Pilote n°1 – Waci parlé → français écrit (répétition générale)

Date : 2026-12-08. Notebook : `entrainement/02_pilote_waci_vers_francais.ipynb` (Colab gratuit, GPU T4).
Chaîne : Omnilingual ASR `omniASR_LLM_1B_v2` (wci_Latn, Apache 2.0) → Waci écrit nettoyé →
`facebook/nllb-200-distilled-600M` (CC-BY-NC 4.0) affiné, source `ewe_Latn` → français.
Modèle sauvegardé : Drive `MONIA_modeles/nllb600M_waci_fr_20261208_0110`.

## Données

- 114 prises Waci actives, 2 locuteurs (porteur L3VFQ, 2e locuteur LRZ28), aucun fichier manquant.
- Entraînement : 84 phrases (90 enregistrements). Test : 10 phrases (12 enregistrements), **jamais vues** à l'entraînement.
- Trop peu de données pour des scores fiables (le notebook conseille au moins 150 phrases) : c'était une
  **répétition générale**, pour vérifier la chaîne sur le vrai Colab.

## Fonctionnement technique

Toute la chaîne a fonctionné du premier coup sur Colab : installation de Python 3.12 séparé (3 min),
transcription de 64 nouvelles prises (≈ 2 min, après 4 min de chargement du modèle), affinage de NLLB en
moins d'une minute (arrêt précoce, meilleure époque : 3), sauvegarde du modèle dans le Drive.

## Scores (test, 12 enregistrements)

| | BLEU | chrF |
|---|---|---|
| Avant affinage (NLLB tel quel, comme si c'était de l'éwé) | 1,5 | 15,2 |
| Après affinage sur 84 phrases | 4,9 | 18,1 |

BLEU et chrF mesurent la ressemblance avec la phrase française attendue (0 à 100). Sur 12 enregistrements,
ces chiffres sont très instables : la hausse va dans le bon sens mais ne prouve encore rien.

## Exemples (phrases jamais vues)

| Attendu | Waci écrit (automatique) | Après affinage |
|---|---|---|
| Les poules cherchent à manger. | koklowo le ɖuɖuɖu dzi | Les poulets mangent. |
| Lave tes mains avant de manger. | klo alɔ saƒe ne aɖu nu | Lève les mains pour manger. |
| Donne-moi un kilo de riz. | tsɔ mɔlu ɖɔɖɔ ɖeka nu | Prends un morceau de riz. |
| Viens manger avec nous. | va ɖu enu kudo mi | Venez manger et vous mourrez. |
| Le paysan sème le maïs. | agblédatoa elé éblidonu | L'agriculteur vend des légumes. |
| Ils vont tous bien. | okeke wo fɔ̃ nyuiɖe | Comment vas-tu ce matin ? |

Observations :
- Le sujet et le thème sont souvent retrouvés (poules/manger, mains/manger, riz, agriculteur), le détail non.
- Avant affinage, NLLB produisait des phrases de style biblique (son entraînement sur l'éwé vient en partie
  de la Bible) ; après affinage, le style devient celui du corpus MONIA.
- Avec si peu de phrases, le modèle a tendance à recopier des phrases d'entraînement entières
  (« Comment vas-tu ce matin ? », « J'ai mal aux dents. ») quand il ne comprend pas.

## Conclusion

La chaîne complète Waci parlé → français fonctionne sur Colab gratuit, sans dépense. Les premiers signes vont
dans le bon sens. La qualité dépendra maintenant surtout de la **quantité de phrases** : prochaine mesure à
200 puis 304 phrases (étape 4 : mesurer la progression à chaque palier).
