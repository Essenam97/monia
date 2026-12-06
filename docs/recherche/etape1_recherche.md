# MONIA – Étape 1 : ce qui existe déjà pour le Waci (`wci`)

Recherche faite le 5 décembre 2026. Chaque affirmation a un lien. « Non vérifié » = je n'ai pas pu le confirmer à la source.

---

## 0. En bref

| Question | Réponse | Statut |
|---|---|---|
| MMS reconnaissance vocale (mms-1b-all) connaît le Waci ? | **Non** | Confirmé |
| MMS synthèse vocale `facebook/mms-tts-wci` existe ? | **Non** | Confirmé |
| MMS identification de langue connaît le Waci ? | **Oui** (modèles LID 2048 et 4017) | Confirmé |
| Un autre modèle Meta reconnaît le Waci parlé ? | **Oui : Omnilingual ASR** (nov. 2025), licence Apache 2.0 | Confirmé (présence dans la liste) ; qualité **non vérifiée** |
| Des enregistrements Waci + transcription libres existent ? | **Oui : Omnilingual ASR Corpus, config `wci_Latn`**, 470 enregistrements, CC-BY-4.0 | Confirmé ; durée exacte **non vérifiée** |
| Données Waci ↔ français (paires) ? | **Non trouvé** | — |
| Synthèse vocale Waci existante ? | **Non trouvé** | — |

---

## 1. Les modèles MMS de Meta (2023)

Liste officielle des modèles et des langues : [README MMS (dépôt fairseq)](https://github.com/facebookresearch/fairseq/blob/main/examples/mms/README.md).
Licence (citation du README) : « The MMS code and model weights are released under the CC-BY-NC 4.0 license. » → usage **non commercial** autorisé, avec mention de la source. Compatible avec MONIA (produit gratuit, non commercial).

### 1.1 Reconnaissance vocale (MMS-1B-all, 1162 langues) — Waci : NON
- Liste officielle : [mms1b_all_langs.html](https://dl.fbaipublicfiles.com/mms/asr/mms1b_all_langs.html) → `wci` absent. Présents : `fon` (Fon), `ewe` (Éwé), `gej` (Gen/Mina).
- Page Hugging Face [facebook/mms-1b-all](https://huggingface.co/facebook/mms-1b-all) (API : [lien](https://huggingface.co/api/models/facebook/mms-1b-all)) : fichiers `adapter.fon.*`, `adapter.ewe.*`, `vocabs/gej.txt` trouvés ; **aucun fichier `wci`**. Licence : `cc-by-nc-4.0`.

### 1.2 Synthèse vocale (MMS-TTS, 1107 langues) — Waci : NON
- Liste officielle : [all-tts-languages.html](https://dl.fbaipublicfiles.com/mms/tts/all-tts-languages.html) → `wci` absent ; `fon`, `ewe`, `gej` présents.
- `facebook/mms-tts-wci` : la page renvoie une erreur (401, comportement habituel de Hugging Face pour un modèle qui n'existe pas) et la recherche [API « wci »](https://huggingface.co/api/models?search=wci) ne renvoie aucun modèle Meta. → **n'existe pas**.
- Existent (licence `cc-by-nc-4.0` vérifiée) : [facebook/mms-tts-fon](https://huggingface.co/facebook/mms-tts-fon), [facebook/mms-tts-ewe](https://huggingface.co/facebook/mms-tts-ewe), [facebook/mms-tts-gej](https://huggingface.co/facebook/mms-tts-gej).

### 1.3 Identification de langue (MMS-LID) — Waci : OUI
- [Liste LID 4017 langues](https://dl.fbaipublicfiles.com/mms/lid/mms1b_l4017_langs.html) : contient « wci Gbe, Waci ».
- [Liste LID 2048 langues](https://dl.fbaipublicfiles.com/mms/lid/mms1b_l2048_langs.html) : contient aussi `wci`.
- Tableau de couverture global : [language_coverage_mms.html](https://dl.fbaipublicfiles.com/mms/misc/language_coverage_mms.html) → ligne `wci | Gbe, Waci | ASR : non | TTS : non | LID : oui`.
- Modèle : [facebook/mms-lid-4017](https://huggingface.co/facebook/mms-lid-4017), licence `cc-by-nc-4.0`.
- Utilité pour MONIA : faible (sert seulement à dire « ceci est du Waci »).

### 1.4 MMS zero-shot
- [mms-meta/mms-zeroshot-300m](https://huggingface.co/mms-meta/mms-zeroshot-300m), licence `cc-by-nc-4.0` : reconnaissance « sans entraînement » pour langues non vues. Non testé sur le Waci (non vérifié). Rendu moins intéressant par Omnilingual ASR (ci-dessous).

---

## 2. Découverte importante : Omnilingual ASR de Meta (novembre 2025)

### 2.1 Le modèle
- Dépôt officiel : [facebookresearch/omnilingual-asr](https://github.com/facebookresearch/omnilingual-asr). Article : [arXiv 2511.09690](https://arxiv.org/abs/2511.09690).
- Licence : « Omnilingual ASR code and models are released under the Apache 2.0 » (README). Vérifié aussi sur [facebook/omniASR-LLM-7B](https://huggingface.co/facebook/omniASR-LLM-7B) : `apache-2.0`. Apache 2.0 autorise tout usage, y compris commercial, avec mention de la licence. Plus souple que MMS.
- **`wci_Latn` figure dans la liste officielle `supported_langs`** du fichier [lang_ids.py](https://raw.githubusercontent.com/facebookresearch/omnilingual-asr/main/src/omnilingual_asr/models/wav2vec2_llama/lang_ids.py) (entre `wbr_Deva` et `weo_Latn`). `fon_Latn`, `ewe_Latn`, `gej_Latn`, `ajg_Latn` y sont aussi.
- Tailles : 300M, 1B, 3B, 7B paramètres (versions CTC et LLM). Mémoire GPU indiquée pour l'utilisation : ~2 Go (CTC 300M) à ~17 Go (LLM 7B) ; audio < 40 secondes (README).
- Qualité globale annoncée par Meta : « our model meets the CER quality threshold for 78% of the 1570 languages we evaluate on » ([article, version HTML](https://arxiv.org/html/2511.09690v1)). **Score précis pour le Waci : non trouvé / non vérifié.**
- Ce que le modèle produit : du Waci **écrit** (transcription), pas du français. Il faudra ensuite traduire.

### 2.2 Le corpus Omnilingual ASR (données Waci !)
- [facebook/omnilingual-asr-corpus](https://huggingface.co/datasets/facebook/omnilingual-asr-corpus), licence **CC-BY-4.0** (tout usage autorisé, y compris commercial, avec mention de la source).
- Description (fiche) : « spontaneous speech recordings and their transcriptions for 348 under-served languages ».
- Config **`wci_Latn`** ([fichiers](https://huggingface.co/api/datasets/facebook/omnilingual-asr-corpus/tree/main/data/wci_Latn), [taille](https://datasets-server.huggingface.co/size?dataset=facebook/omnilingual-asr-corpus&config=wci_Latn)) : train 308, dev 95, test 67 = **470 enregistrements**, 1,66 Go.
- Exemples ([5 premières lignes](https://datasets-server.huggingface.co/rows?dataset=facebook/omnilingual-asr-corpus&config=wci_Latn&split=train&offset=0&length=5)) : paroles spontanées d'environ 57 à 89 secondes, en réponse à des questions (posées en anglais), par des locuteurs notés spk01 à spk12 au moins. Transcriptions en alphabet latin de type éwé, par ex. « Xevi ɖeo kpɔna glo le zã mea… ».
- Durée totale : **non vérifiée**. Estimation grossière : 470 × ~80 s ≈ 10 heures.
- Pays des locuteurs (Bénin ou Togo) : **non vérifié**.
- Limite : **pas de traduction française** dans ce corpus. Il sert à la reconnaissance du Waci, pas directement à la traduction.

### 2.3 Omnilingual MT (traduction, mars 2026)
- Article : [arXiv 2603.16309](https://arxiv.org/abs/2603.16309), page Meta : [lien](https://ai.meta.com/research/publications/omnilingual-mt-machine-translation-for-1600-languages/). Annonce plus de 1 600 langues.
- Présence du Waci, disponibilité des poids et licence : **non vérifiées** (je n'ai pas trouvé de page de modèle officielle).

---

## 3. Autres ressources sur le Waci

### 3.1 La langue
- [Wikipédia (anglais) : Waci language](https://en.wikipedia.org/wiki/Waci_language) : noms Waci, Ouatchi, Wacigbe ; Togo (région Maritime) et Bénin (département du Mono) ; environ 920 000 locuteurs (chiffre Ethnologue 2023, non vérifié directement : [Ethnologue](https://www.ethnologue.com/language/wci) bloque l'accès automatique) ; continuum de dialectes avec l'éwé et le mina (gen) ; écriture latine.
- [Glottolog waci1239](https://glottolog.org/resource/languoid/id/waci1239) : classification Gbe > Gbe de l'Ouest > Kpesi > Waci Gbe.
- Autres noms (ScriptureEarth) : Ouatchi, Waci, Waci-Gbe, Watyu, Wachi, Watyi.

### 3.2 Bible et audio religieux (droits réservés)
- [find.bible : Nouveau Testament Waci (WCIWYT)](https://find.bible/bibles/WCIWYT/) : Wycliffe Togo, 2023, audio via Faith Comes By Hearing, « © Wycliffe Togo ». La page signale une version parallèle pour le Bénin par Wycliffe Bénin.
- [ScriptureEarth wci](https://www.scriptureearth.org/00eng.php?iso=wci) : audio sur Bible.is (Wycliffe Bénin et Wycliffe Togo) + Global Recordings Network.
- Global Recordings Network : [page Ouatchi](https://globalrecordings.net/en/language/wci) (enregistrements d'évangélisation ; page non consultable directement, contenu non vérifié).
- Licence : contenus sous droit d'auteur. Les conditions de [Bible Brain](https://www.faithcomesbyhearing.com/bible-brain/license) n'autorisent pas clairement l'entraînement de modèles (**non vérifié**). Il faudrait demander une autorisation écrite avant de s'en servir.

### 3.3 Common Voice
- Pas de Waci trouvé sur Common Voice / [Mozilla Data Collective](https://mozilladatacollective.com) (**non trouvé**).

### 3.4 FLEURS
- Ni Waci, ni Fon, ni Éwé dans [google/fleurs](https://huggingface.co/datasets/google/fleurs) (vérifié dans la liste des configs).

### 3.5 Grammaires, dictionnaires, orthographe
Références citées par [Wikipédia](https://en.wikipedia.org/wiki/Waci_language) (je n'ai pas eu accès aux documents eux-mêmes) :
- Anson, G. M. (1972). *Description synchronique d'un parler Ewe : le Watyi*. Thèse, Université de Nice.
- Capo, H. B. C. (1977). *Étude phonologique comparée du wacígbe et du gengbe*. Mémoire, Université Nationale du Bénin.
- Lokossa, A. A. & Capo, H. B. C. (1978). *Précis grammatical du gengbe et du wacigbe*.
- Capo, H. B. C. (1991). *A comparative phonology of Gbe*. Foris.
- Faton, G. R. (2018). *Waci Speakers in Togo and Benin: A Sociolinguistic Survey*. SIL Electronic Survey Reports 2018-003 ([fiche Glottolog](https://glottolog.org/resource/reference/id/580020)).
- **Dictionnaire Waci–français : non trouvé.**
- **Orthographe officielle spécifique au Waci : non trouvée.** Le Bénin a un alphabet national commun des langues nationales (lettres ɖ, ɛ, ɔ, ŋ…) ([Wikipédia, Languages of Benin](https://en.wikipedia.org/wiki/Languages_of_Benin)), mais le document précis pour le Waci n'est pas vérifié. Les transcriptions du corpus Omnilingual suivent une écriture proche de l'éwé.

### 3.6 Travaux de TAL (traitement automatique) sur le Waci
- **Aucun article scientifique trouvé** (arXiv, ACL Anthology, Interspeech) consacré au Waci.
- [Vambo AI](https://vambo.ai/languages/gbe-waci) annonce des services Waci « bientôt disponibles » ; société commerciale, aucune donnée ni licence publiée. Non utilisable.

---

## 4. Ressources pour les langues gbe proches (transfert)

| Ressource | Langue(s) | Contenu | Licence | Lien |
|---|---|---|---|---|
| MMS-1B-all (adaptateurs) | fon, ewe, gej | reconnaissance vocale | CC-BY-NC 4.0 | [HF](https://huggingface.co/facebook/mms-1b-all) |
| MMS-TTS | fon, ewe, gej | synthèse vocale | CC-BY-NC 4.0 | [fon](https://huggingface.co/facebook/mms-tts-fon), [ewe](https://huggingface.co/facebook/mms-tts-ewe), [gej](https://huggingface.co/facebook/mms-tts-gej) |
| NLLB-200 distilled 600M | fon, ewe, fr | traduction texte | CC-BY-NC 4.0 | [HF](https://huggingface.co/facebook/nllb-200-distilled-600M) |
| Common Voice 27.0 – Mina (gej) | mina | 11,38 h, 16 773 clips, 20 locuteurs | **CC0** (interdiction de redistribuer le fichier) | [Data Collective](https://mozilladatacollective.com/datasets/cmu5s953o0045nq074il2j052) |
| Common Voice – Adja | aja | lecture | non vérifié | [Data Collective](https://mozilladatacollective.com/datasets/cmj8u3orn000hnxxbz6440x52) (page non lisible) |
| WAXAL (Google) | ewe (config `ewe_asr`, `ewe_tts`) | parole + transcription | CC-BY-4.0 pour l'éwé (Univ. du Ghana) | [HF](https://huggingface.co/datasets/google/WaxalNLP) |
| FFSTC / FFSTC 2 | fon → français | 31 h puis 61 h de parole fon traduite en français | article CC-BY-NC 4.0 ; licence du jeu de données **non vérifiée**, lien de téléchargement non trouvé | [LREC 2024](https://aclanthology.org/2024.lrec-main.638), [IWSLT 2025](https://aclanthology.org/2025.iwslt-1.13), [Interspeech 2025](https://www.isca-archive.org/interspeech_2025/kponou25_interspeech.html) |
| ALFFA Fongbe | fon | lecture, format Kaldi | dépôt indiqué « MIT » sur GitHub ; mention dans le README Fongbe absente → **à confirmer** | [GitHub](https://github.com/besacier/ALFFA_PUBLIC/blob/master/ASR/FONGBE/README.md) |
| godwinh/fongbe-asr | fon | reprise de pyFongbe | Apache-2.0 | [HF](https://huggingface.co/datasets/godwinh/fongbe-asr) |
| FFR | fon ↔ français texte | ~117 000 phrases (v1), ~54 000 (v2) | **non vérifiée** | [arXiv 2006.09217](https://arxiv.org/abs/2006.09217), [OPUS](https://opus.nlpl.eu/FFR/corpus/version/FFR) |
| MAFAND-MT (Masakhane) | fr-fon, fr-ewe | traduction d'actualités | CC-BY-4.0-NC | [GitHub](https://github.com/masakhane-io/lafand-mt), [HF](https://huggingface.co/datasets/masakhane/mafand) |
| aioxlabs/dvoice-fongbe | fon | modèle ASR | Apache-2.0 | [HF](https://huggingface.co/aioxlabs/dvoice-fongbe) |
| chrisjay/fonxlsr | fon | modèle ASR | Apache-2.0 | [HF](https://huggingface.co/chrisjay/fonxlsr) |
| Nufo | éwé | banc d'essai ASR 174 h | lien et licence non trouvés | [arXiv 2610.17278](https://arxiv.org/abs/2610.17278) |
| Eyaa-Tom 26 (Umbaji, Lomé) | mina, adja, éwé… (Togo) | parole, traduction, TTS | non indiquée | [AfricaNLP 2026](https://aclanthology.org/2026.africanlp-main.28) |

Remarque : le Waci forme un continuum avec l'**éwé** et le **mina** ([Wikipédia](https://en.wikipedia.org/wiki/Waci_language)). Ce sont donc les meilleures langues de départ pour le transfert, plus que le fon.

---

## 5. Ce que ça implique pour MONIA

1. **MMS ne suffit pas** : pas de reconnaissance ni de synthèse Waci. Il faudra entraîner nous-mêmes, ou partir d'autre chose.
2. **Sens Waci parlé → français (modèle n°1)** : point de départ sérieux = **Omnilingual ASR** (Apache 2.0), qui connaît déjà le Waci. À tester d'abord sur quelques enregistrements du porteur pour voir la qualité réelle. Mais il produit du Waci écrit : il faudra ensuite un traducteur Waci → français, qui n'existe pas. Il faudra donc probablement un modèle parole Waci → texte français entraîné sur nos données (paires phrase française + audio Waci), en partant d'Omnilingual ASR ou de MMS.
3. **Sens français → Waci parlé (modèle n°2)** : aucune synthèse vocale Waci n'existe. Partir de **MMS-TTS éwé ou gen** (CC-BY-NC, accepté par le projet) et l'adapter avec nos enregistrements est l'idée la plus simple à tester.
4. **Problème de l'écriture** : le porteur ne sait pas écrire le Waci. Pour la synthèse vocale classique, il faut du Waci écrit. Pistes : (a) une personne qui sait écrire le Waci/éwé, (b) utiliser Omnilingual ASR pour proposer une transcription automatique à corriger, (c) une synthèse « parole → parole » sans texte (plus difficile, plus tard).
5. **Données** : notre corpus français ↔ Waci parlé sera, d'après cette recherche, le premier du genre. Le corpus Omnilingual `wci_Latn` (CC-BY-4.0, environ 10 h estimées) peut compléter l'entraînement côté reconnaissance.
6. **À vérifier avant l'étape 3** : qualité d'Omnilingual ASR sur le Waci du Bénin ; pays d'origine des locuteurs du corpus Omnilingual ; licences de FFSTC et FFR ; disponibilité d'Omnilingual MT.
7. **À reporter dans `docs/decisions.md`** (par l'agent principal) : licences MMS (CC-BY-NC 4.0), Omnilingual ASR (Apache 2.0), Omnilingual ASR Corpus (CC-BY-4.0), NLLB (CC-BY-NC 4.0).
