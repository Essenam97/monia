# Test n°1 – Omnilingual ASR sur le Waci (pilote, étape 3)

Date : 2026-12-06. Notebook : `entrainement/01_test_omnilingual_waci.ipynb`.
Modèle : `omniASR_LLM_1B_v2` (Meta, licence Apache 2.0), code langue `wci_Latn`, Google Colab gratuit (GPU T4).
Comparaison : `omniASR_CTC_1B_v2` (étape 14).

## Question posée

Le modèle de Meta écrit-il le Waci **de façon stable** (le même mot écrit pareil d'une phrase à l'autre) ?
C'est la condition pour s'en servir comme « texte intermédiaire » afin d'apprendre à l'ordinateur à parler Waci
(voir `docs/recherche/sans_ecriture_waci.md`, piste A).

## Données testées

- 50 enregistrements sur les 100 disponibles, **un seul locuteur** (le porteur du projet, voix principale).
- Les deux autres locuteurs n'avaient pas encore enregistré : la comparaison **entre personnes** n'a pas pu être faite.

## Résultats

**Avis du porteur (seul juge du Waci)** : transcription jugée « très excellente » sur l'exemple vérifié
(00002 « Bonsoir mon ami. » → `xɔlɔ̃ nye leke ye fɔ̃ ɖo`). Vérification sur une vingtaine de phrases (2026-12-07) : **toutes jugées très bonnes** par le porteur.

**Stabilité d'un même mot (même locuteur)** – sur 33 mots français présents dans au moins 2 phrases testées,
une même suite de lettres Waci revient dans **toutes** les phrases concernées, et presque jamais ailleurs, pour
la majorité d'entre eux. Exemples :

| Mot français | Écriture Waci récurrente | Phrases |
|---|---|---|
| riz | `mɔlu` | 00063, 00081 |
| poisson | `lãvi` | 00068, 00081 |
| maïs | `ebli` | 00074, 00082 |
| médicament | `atike` | 00045, 00046 |
| docteur | `doto` | 00044, 00056 |
| merci | `akpe` | 00004, 00010 |
| trois | `etɔ̃` | 00028, 00062 |
| sœur | `nɔvi` | 00022, 00024 |
| marché | `asi` | 00032, 00066 |
| demain | `tsɔ` | 4 phrases sur 4 |
| ami | `xɔlɔ̃` | 00002, 00068 |
| enfants | `evi` | 3 phrases sur 3 |

Mots sans écriture commune repérée : beaucoup, donne, faut, légumes, maison, prends (formulations différentes
en Waci, ou mot non transcrit pareil — à vérifier à l'écoute).

**Petites incohérences observées** : `ɖ` / `d` alternent parfois pour le même son (`ye ɖo la` / `ye do la`),
mots parfois collés ou séparés (`doto` / `do to`), un caractère étranger isolé (`ð` dans 00035), accents
de ton présents seulement par endroits.

## Conclusion provisoire

Résultat **encourageant** : chez un même locuteur, le modèle écrit les mots courants de façon largement stable.
La piste A (texte Waci automatique comme intermédiaire pour la voix) reste la piste principale.

Limites : un seul locuteur, 50 enregistrements, tons peu notés. Une petite normalisation automatique
(`ð`→`ɖ`, espaces) sera utile avant l'entraînement.

## À refaire

Quand au moins un autre locuteur aura enregistré les mêmes phrases : relancer le notebook pour mesurer la
stabilité **entre personnes**.
