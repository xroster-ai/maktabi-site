# Captures d'écran du site

Les images de `assets/screens/` sont produites par ces scripts, à partir du vrai logiciel avec des données
**inventées**. Pour tout rafraîchir (par exemple après un changement d'apparence de l'application) :

```sh
tools/screenshots/refresh.sh                       # Maktabi Law, branche release-0.3.2 de /home/claude/maktabi
tools/screenshots/refresh.sh --ref main            # une autre branche ou étiquette
tools/screenshots/refresh.sh --src /chemin/clone   # un autre clone du dépôt xroster-ai/maktabi
tools/screenshots/refresh.sh --only law-editor,law-ai   # seulement certains écrans
```

Puis vérifier les images, et `git add assets/screens && git commit`. Durée : 2 à 4 minutes.

## Ce que fait `refresh.sh`

1. `git archive` de la branche demandée dans un dossier jetable sous `/tmp` (le clone n'est pas modifié).
2. Deux environnements Python sous `/tmp` (créés une fois, réutilisés) : celui du serveur (`requirements.txt`
   du logiciel, avec `uv`) et Playwright + Pillow pour la capture. Rien n'est installé dans ce dépôt.
   Chrome : `/usr/bin/google-chrome` s'il existe, sinon le Chromium de Playwright est téléchargé.
3. `law_prepare.py` : cabinet inventé « Cabinet Benali » (`maktabi.py setup`), premier client et premier dossier,
   puis le `tools/seed_demo.py` du logiciel (équipe, clients, dossiers, audiences, rédaction, honoraires,
   comptabilité, espace client), double authentification du responsable, et deux « Analyses IA du dossier »
   (français et arabe) produites par un **fournisseur simulé** (`ai_stub.py`) : aucune requête ne part, la clé
   enregistrée est factice.
4. Démarre le serveur sur un port libre de 127.0.0.1, lance `capture.py`, arrête le serveur et efface le dossier
   jetable (`--keep` pour le garder).

## `capture.py`

Se connecte par les vraies pages de connexion (mot de passe + code TOTP), en français puis en arabe
(cookie de langue), à 1280 × 800 (téléphone : 390 × 844), échelle 2. Écrans : `law-today`, `law-matter`,
`law-hearings`, `law-editor`, `law-fee-note`, `law-payments`, `law-ai`, `law-portal` (espace client sur
téléphone), `law-dark` (apparence sombre, en français seulement).

Avant chaque capture, les numéros de téléphone, de CIN/passeport et d'ICE visibles sont remplacés par des zéros,
même si les données sont inventées.

Sortie : `<écran>-<fr|ar>@2x.webp` (2560 px de large) et `@1x.webp` (1280 px), et `screens.json` (tailles, poids,
textes alternatifs FR/AR). Les textes alternatifs et légendes de la page sont dans `index.html` ; s'ils doivent
changer, modifier aussi `ALT` dans `capture.py`.

Si l'application change ses pages au point qu'un écran n'est plus trouvé (un lien renommé), `capture.py`
s'arrête avec l'erreur Playwright qui nomme l'élément cherché : c'est la fonction `law()` qu'il faut ajuster.

Maktabi Santé : pas encore de captures (voir le rapport de la branche `site-sales`).
